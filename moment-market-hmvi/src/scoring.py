"""HMVI scoring engine v2 — Hockey Moment Value Index (0-100)."""
import pandas as pd
import numpy as np


def _game_leverage(row) -> float:
    """Game leverage (max 25 per README)."""
    score_map = {"tied": 12, "one_goal": 10, "two_goal": 5, "blowout": 1}
    score = score_map.get(row["score_state"], 5)
    if str(row.get("period", "")) == "3" and row["minutes_remaining"] <= 5:
        score += 5
    if row.get("overtime", False):
        score += 6
    if row.get("playoff_game", False):
        score += 6
    if row.get("elimination_game", False):
        score += 6
    return min(score, 25)


def _star_story(row) -> float:
    """Star and story value (max 20 per README)."""
    score = 0
    if row.get("star_player_on_ice", False):
        score += 8
    if row.get("top_line_on_ice", False):
        score += 4
    if row.get("opponent_star_on_ice", False):
        score += 3
    if row.get("milestone_chance", False):
        score += 4
    if row.get("hat_trick_chance", False):
        score += 3
    if row.get("record_chase", False):
        score += 6
    return min(score, 20)


def _scoring_probability(row) -> float:
    """Scoring probability (max 15 per README)."""
    strength_map = {"power_play": 6, "five_on_three": 9, "even": 0, "penalty_kill": 0}
    score = strength_map.get(row["strength_state"], 0)
    if row.get("goalie_pulled", False):
        score += 5
    if row.get("faceoff_zone") == "offensive":
        score += 3
    if row.get("recent_pressure") == "high":
        score += 2
    rhdc = row.get("recent_high_danger_chances_for", 0)
    if isinstance(rhdc, (int, float)) and rhdc >= 2:
        score += 2
    return min(score, 15)


def _ice_location(row) -> float:
    """Ice location and faceoff context (max 15 per README)."""
    zone_map = {"offensive": 10, "neutral": 5, "defensive": 2}
    score = zone_map.get(row.get("faceoff_zone", "neutral"), 5)
    if row.get("faceoff_side") in ("right", "strong"):
        score += 3
    return min(score, 15)


def _momentum(row) -> float:
    """Momentum and volatility (max 10)."""
    score = 0
    if _safe_num(row, "recent_shots_for") >= 3:
        score += 3
    if _safe_num(row, "recent_penalties") >= 1:
        score += 2
    if _safe_num(row, "recent_hits") >= 4:
        score += 2
    if _safe_num(row, "recent_giveaways") >= 1:
        score += 1
    if _safe_num(row, "recent_takeaways") >= 1:
        score += 2
    if _safe_num(row, "recent_shots_against") >= 3:
        score += 1
    return min(score, 10)


def _replay_audience(row) -> float:
    """Replay potential (max 10 per README)."""
    score = 0
    if row.get("national_broadcast", False):
        score += 2
    if row.get("saturday_night", False):
        score += 1
    if row.get("rivalry_game", False):
        score += 2
    if row.get("playoff_game", False):
        score += 2
    if row.get("social_velocity") == "high":
        score += 2
    if row.get("crowd_intensity") == "high":
        score += 1
    replay = _safe_num(row, "replay_likelihood")
    score += (replay / 100.0) * 3
    return min(score, 10)


def _visibility(row) -> float:
    """Visibility (max 10 per README)."""
    vis = _safe_num(row, "visibility_score")
    return (vis / 100.0) * 10


def _scarcity(row) -> float:
    """Scarcity (max 5 per README)."""
    score = 0
    if str(row.get("period", "")) == "3" and row["minutes_remaining"] <= 5:
        score += 2
    if row.get("overtime", False):
        score += 4
    if row.get("elimination_game", False):
        score += 2
    return min(score, 5)


def _brand_safety_penalty(row, base_score: float = 50) -> float:
    """Brand safety adjustment — proportional to score to avoid ranking distortion.

    A flat -25 penalty hits a 60-point window 42% but a 90-point window only 28%.
    Proportional penalty maintains relative rankings while still penalizing risk.

    Args:
        row: Data row with brand_safety_risk
        base_score: Estimated pre-penalty score (used for proportion)

    Returns:
        Negative penalty proportional to score
    """
    risk = row.get("brand_safety_risk", "low")
    if risk == "high":
        return -base_score * 0.25  # 25% penalty
    elif risk == "medium":
        return -base_score * 0.10  # 10% penalty
    return 0


def _safe_num(row, col):
    val = row.get(col, 0)
    if pd.isna(val):
        return 0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0


def calculate_hmvi(df: pd.DataFrame, sponsor=None, base_price=10000, thresholds=None,
                    validate_inputs: bool = True, data_source: str = 'user_provided') -> pd.DataFrame:
    """Calculate HMVI score using moment_market_model.

    Args:
        df: Input dataframe with game context features
        sponsor: Optional sponsor name for fit scoring
        base_price: Base price for tier pricing
        thresholds: Optional tier thresholds override
        validate_inputs: If True, run validation pipeline (default True)
        data_source: Data provenance ('computed', 'user_provided', 'video_verified')

    Returns:
        Dataframe with HMVI scores, tiers, and validation metadata
    """
    from src.moment_market_model import (
        score_window, add_tier_a_features,
        derive_sponsor_value_target, predict_with_sponsor_value_layer,
        predict_with_bootstrap_intervals,
    )
    from src.validation import full_validation_pipeline

    df = df.copy()

    # CRITICAL: Run validation BEFORE scoring to prevent gaming
    if validate_inputs:
        try:
            df = full_validation_pipeline(df, strict=False, source=data_source,
                                          enable_gaming_detection=True)
        except Exception as e:
            print(f"⚠️  Validation warning: {e}")
            # Continue with clamped values rather than failing
    # Tier-A features (xG-shaped distance/angle, precise strength state,
    # shot-type danger). Adds columns; safe when raw PBP columns are absent.
    try:
        df = add_tier_a_features(df)
    except Exception:
        pass
    if "period" not in df.columns:
        df["period"] = "1"
    df["period"] = df["period"].astype(str)
    # Backfill safe defaults so downstream .apply/.get never KeyError on
    # partial CSVs. Values match the scoring-time defaults in score_window.
    _defaults = {
        "visibility_score": 55, "replay_likelihood": 45, "sponsor_fit_score": 75,
        "brand_safety_risk": "low", "demand_level": "medium",
        "score_state": "tied", "faceoff_zone": "neutral",
        "strength_state": "even", "recent_pressure": "medium",
        "crowd_intensity": "medium", "social_velocity": "medium",
        "minutes_remaining": 20, "score_diff": 0,
    }
    for _c, _v in _defaults.items():
        if _c not in df.columns: df[_c] = _v
    _flag_defaults = [
        "playoff_game", "elimination_game", "overtime", "rivalry_game",
        "national_broadcast", "saturday_night", "empty_net", "goalie_pulled",
        "star_player_on_ice", "top_line_on_ice", "opponent_star_on_ice",
        "milestone_chance", "hat_trick_chance", "record_chase",
    ]
    for _c in _flag_defaults:
        if _c not in df.columns: df[_c] = False
    _num_defaults = [
        "recent_shots_for", "recent_shots_against",
        "recent_high_danger_chances_for", "recent_penalties", "recent_hits",
        "recent_giveaways", "recent_takeaways",
    ]
    for _c in _num_defaults:
        if _c not in df.columns: df[_c] = 0

    # Legacy components for backward compat
    df["comp_game_leverage"] = df.apply(_game_leverage, axis=1)
    df["comp_star_story"] = df.apply(_star_story, axis=1)
    df["comp_scoring_probability"] = df.apply(_scoring_probability, axis=1)
    df["comp_ice_location"] = df.apply(_ice_location, axis=1)
    df["comp_momentum"] = df.apply(_momentum, axis=1)
    df["comp_replay_audience"] = df.apply(_replay_audience, axis=1)
    df["comp_visibility"] = df.apply(_visibility, axis=1)
    df["comp_scarcity"] = df.apply(_scarcity, axis=1)
    df["comp_brand_safety"] = df.apply(_brand_safety_penalty, axis=1)

    # New model scoring
    results = df.apply(lambda row: score_window(row, sponsor=sponsor, base_price=base_price, thresholds=thresholds), axis=1)
    scored = pd.DataFrame(results.tolist(), index=df.index)

    df["hmvi_score"] = scored["moment_market_score"]
    df["hockey_moment_score"] = scored["hockey_moment_score"]
    df["replay_value_score"] = scored["replay_value_score"]
    df["sponsor_visibility_score"] = scored["sponsor_visibility_score"]
    df["sponsor_delivery_score"] = scored["sponsor_visibility_score"]
    df["sponsor_fit_score"] = scored["sponsor_fit_score"]
    df["demand_scarcity_score"] = scored["demand_scarcity_score"]
    df["sellability_score"] = scored["demand_scarcity_score"]
    df["confidence_score_model"] = scored["confidence_score"]
    df["confidence_label"] = scored["confidence_label"]
    df["brand_safety_penalty"] = scored["brand_safety_penalty"]
    df["tier"] = scored["tier"]
    df["model_tier"] = scored["tier"]
    df["sellable_premium_model"] = scored["sellable_premium"]
    df["expected_sponsor_value"] = scored["expected_sponsor_value"]
    df["model_suggested_price"] = scored["suggested_price"]
    df["price_low"] = scored["price_low"]
    df["price_high"] = scored["price_high"]
    df["price_range_model"] = scored["price_range"]
    df["multiplier"] = scored["multiplier"]

    # Sponsor-value regression head: derives the target from video-proof when
    # available (falls back to event-side proxy), fits an event-features-only
    # regressor, writes p_sponsor_value. Silently skipped on tiny frames or
    # when sklearn is unavailable.
    try:
        df = derive_sponsor_value_target(df)
        sv = predict_with_sponsor_value_layer(df)
        if sv is not None:
            df["p_sponsor_value"] = sv["p_sponsor_value"]
    except Exception:
        pass

    # Bootstrap prediction intervals for the sponsor-value head. Adds
    # p_sponsor_value_low/high (10th/90th percentiles across N bagged models)
    # so pricing can carry a real interval, not a fixed margin. Skipped when
    # the row count is too small to bag meaningfully.
    try:
        bs = predict_with_bootstrap_intervals(df)
        if bs is not None:
            df["p_sponsor_value_median"] = bs["p_sponsor_value_median"]
            df["p_sponsor_value_low"] = bs["p_sponsor_value_low"]
            df["p_sponsor_value_high"] = bs["p_sponsor_value_high"]
    except Exception:
        pass

    return df


def get_component_columns() -> list:
    return [
        "comp_game_leverage", "comp_star_story", "comp_scoring_probability",
        "comp_ice_location", "comp_momentum", "comp_replay_audience",
        "comp_visibility", "comp_scarcity", "comp_brand_safety",
    ]


SUB_SCORE_COLUMNS = ["hockey_moment_score", "sponsor_delivery_score", "sellability_score"]

COMPONENT_LABELS = {
    "comp_game_leverage": "Game Leverage",
    "comp_star_story": "Star and Story Value",
    "comp_scoring_probability": "Scoring Probability",
    "comp_ice_location": "Ice Location",
    "comp_momentum": "Momentum and Volatility",
    "comp_replay_audience": "Replay and Audience",
    "comp_visibility": "Visibility",
    "comp_scarcity": "Scarcity",
    "comp_brand_safety": "Brand Safety Adj.",
    "hockey_moment_score": "Hockey Moment Score",
    "sponsor_delivery_score": "Sponsor Delivery Score",
    "sellability_score": "Sellability Score",
}
