"""Rule-based pricing engine. Kept alongside the model path as an alternate view.

Both paths tier the score identically (via src.config.assign_tier). This module
applies rule-based context / visibility / demand multipliers on top of the tier
multiplier and writes `final_price`. The model path writes `model_suggested_price`
in scoring.py. UI should show them as "Rule price" vs "Model price".
"""
import pandas as pd

from src.config import (
    TIER_THRESHOLDS,
    TIER_MULTIPLIERS,
    TIER_ORDER,
    DEFAULT_BASE_PRICE,
    assign_tier,
)


def _context_premium(row) -> float:
    """Context premium for flags NOT already priced into the model score.

    Playoff / elimination / OT / milestone already feed hockey_moment_score and
    demand_scarcity_score inside the model, so folding them in again here would
    double-count. Rule-path pricing intentionally uses a flat 1.0 for those
    flags and lets the tier multiplier carry the leverage signal.
    """
    return 1.0


def _visibility_adjustment(vis: float) -> float:
    if vis <= 30: return 0.5
    if vis <= 50: return 0.75
    if vis <= 70: return 1.0
    if vis <= 85: return 1.25
    return 1.5


def _demand_adjustment(level: str) -> float:
    return {"low": 1.0, "medium": 1.2, "high": 1.5}.get(level, 1.0)


# Inventory-scarcity bounds: applied per-tier, per-week to adjust pricing based
# on how rare this tier is relative to seasonal baseline. When actual weekly
# inventory drops below baseline (e.g., fewer Iconic windows than expected),
# price hardens (up to 1.6×). When inventory exceeds baseline (e.g., many
# Historic windows due to tight playoff series), price softens (down to 0.8×).
# Rationale: Captures supply/demand dynamics within dynamic pricing. A Historic
# window in April (playoff scarcity) commands premium vs. October (many games left).
SCARCITY_MULTIPLIER_BOUNDS = (0.8, 1.6)


def compute_scarcity_multiplier(df: pd.DataFrame) -> pd.Series:
    """Per-row scarcity multiplier based on how rare this tier is in this week.

    Rationale: a Historic window in October (many games left, plenty of
    Historic opportunities coming) is worth less than one in April (playoff
    push, thin remaining inventory). Multiplier is
    `clip(seasonal_baseline / observed_count, 0.8, 1.6)` per (tier, week).
    Returns 1.0 for all rows when game_date is missing or single-week data.
    """
    n = len(df)
    if n == 0 or "tier" not in df.columns:
        return pd.Series([1.0] * n, index=df.index)
    if "game_date" not in df.columns:
        return pd.Series([1.0] * n, index=df.index)
    dates = pd.to_datetime(df["game_date"], errors="coerce")
    if dates.isna().all():
        return pd.Series([1.0] * n, index=df.index)
    # Bucket by ISO week (year, week) so multi-season data doesn't collide.
    week_key = dates.dt.strftime("%Y-%W")
    per_tier_per_week = df.assign(_w=week_key).groupby(["tier", "_w"]).size()
    per_tier_baseline = per_tier_per_week.groupby(level="tier").median()
    lookup = df.set_index([df["tier"], week_key])
    counts = per_tier_per_week.reindex(lookup.index).fillna(1)
    baselines = per_tier_baseline.reindex(df["tier"]).fillna(1).values
    lo, hi = SCARCITY_MULTIPLIER_BOUNDS
    ratio = (baselines / counts.values).clip(lo, hi)
    return pd.Series(ratio, index=df.index)


# Sponsor-category elasticity: per-category tier weight vector. Same HMVI score,
# different price by sponsor vertical. Reflects willingness-to-pay by category.
# Rationale: Beer/sportsbook sponsors value high-energy moments (Iconic, Clutch)
# more than baseline; banking/insurance sponsors value premium professional
# contexts but avoid fight-adjacent inventory. Neutral (unknown category) = 1.0.
# Values are starting priors calibrated to 2023-24 deal mix; should be refined
# with A/B pricing tests or sponsor preference surveys once pilot data available.
SPONSOR_CATEGORY_ELASTICITY = {
    "beer":         {"Iconic": 1.30, "Historic": 1.35, "Clutch": 1.10, "Premium": 1.00, "Elevated": 0.95, "Standard": 0.90},
    "banking":      {"Iconic": 0.95, "Historic": 1.00, "Clutch": 1.05, "Premium": 1.20, "Elevated": 1.15, "Standard": 1.05},
    "telecom":      {"Iconic": 1.15, "Historic": 1.20, "Clutch": 1.15, "Premium": 1.10, "Elevated": 1.05, "Standard": 1.00},
    "automotive":   {"Iconic": 1.20, "Historic": 1.25, "Clutch": 1.15, "Premium": 1.05, "Elevated": 0.95, "Standard": 0.90},
    "insurance":    {"Iconic": 0.90, "Historic": 0.95, "Clutch": 1.05, "Premium": 1.15, "Elevated": 1.10, "Standard": 1.05},
    "quickservice": {"Iconic": 1.05, "Historic": 1.05, "Clutch": 1.10, "Premium": 1.15, "Elevated": 1.15, "Standard": 1.10},
    "sportsbook":   {"Iconic": 1.25, "Historic": 1.30, "Clutch": 1.30, "Premium": 1.15, "Elevated": 1.00, "Standard": 0.95},
    "retail":       {"Iconic": 1.05, "Historic": 1.10, "Clutch": 1.05, "Premium": 1.10, "Elevated": 1.10, "Standard": 1.05},
}


def category_elasticity_multiplier(tier: str, category) -> float:
    """Return the sponsor-category × tier multiplier, or 1.0 when unknown.

    Category is normalized to lowercase alphabetic — 'Beer'/'beer'/'BEER'
    and 'Quick Service' → 'quickservice' all map correctly.
    """
    if not category:
        return 1.0
    cat = "".join(str(category).lower().split())
    return SPONSOR_CATEGORY_ELASTICITY.get(cat, {}).get(tier, 1.0)


def calculate_pricing(df: pd.DataFrame, base_price: float = DEFAULT_BASE_PRICE,
                      sponsor_category: str = None) -> pd.DataFrame:
    """Apply rule-based pricing.

    ``sponsor_category`` — when passed, applies the per-category tier
    elasticity vector. When absent, uses 1.0 across the board. Also applies
    a season-aware inventory-scarcity multiplier automatically when the
    frame carries game_date.
    """
    df = df.copy()
    if "hmvi_score" not in df.columns:
        raise ValueError("Run calculate_hmvi first.")
    df["tier"] = df["hmvi_score"].apply(assign_tier)
    df["tier_multiplier"] = df["tier"].map(TIER_MULTIPLIERS)
    df["context_premium"] = df.apply(_context_premium, axis=1)
    if "visibility_score" not in df.columns: df["visibility_score"] = 55
    if "demand_level" not in df.columns: df["demand_level"] = "medium"
    df["visibility_adjustment"] = pd.to_numeric(df["visibility_score"], errors="coerce").fillna(55).apply(_visibility_adjustment)
    df["demand_adjustment"] = df["demand_level"].astype(str).str.lower().apply(_demand_adjustment)
    df["scarcity_multiplier"] = compute_scarcity_multiplier(df)
    df["category_multiplier"] = df["tier"].apply(
        lambda t: category_elasticity_multiplier(t, sponsor_category)
    )
    df["final_price"] = (
        base_price * df["tier_multiplier"] * df["context_premium"]
        * df["visibility_adjustment"] * df["demand_adjustment"]
        * df["scarcity_multiplier"] * df["category_multiplier"]
    ).round(2)
    return df


def get_tier_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("tier").agg(
            count=("hmvi_score", "count"), avg_hmvi=("hmvi_score", "mean"),
            avg_price=("final_price", "mean"), min_price=("final_price", "min"),
            max_price=("final_price", "max"),
        ).reindex(TIER_ORDER).dropna(subset=["count"]).reset_index()
    )
    summary["count"] = summary["count"].astype(int)
    return summary
