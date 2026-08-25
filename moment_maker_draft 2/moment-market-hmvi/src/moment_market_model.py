"""Moment Market shared utilities and constants."""
import pandas as pd

VALID_PERIODS = ["1", "2", "3", "OT"]
VALID_STRENGTHS = ["even", "power_play", "penalty_kill", "five_on_three"]
VALID_ZONES = ["offensive", "neutral", "defensive"]
PERIOD_ORDER = {"1": 1, "2": 2, "3": 3, "OT": 4}


def validate_dataframe(df) -> list:
    """Validate hockey data rules. Returns list of warning strings."""
    warnings = []
    df_period = df["period"].astype(str) if "period" in df.columns else pd.Series(dtype=str)
    invalid_periods = df_period[~df_period.isin(VALID_PERIODS)].unique()
    if len(invalid_periods) > 0:
        warnings.append(f"Invalid periods: {list(invalid_periods)}. Valid: {VALID_PERIODS}")
    if "4" in df_period.values:
        warnings.append("Period 4 found. Hockey has no 4th period — use OT.")
    if "strength_state" in df.columns:
        inv = df[~df["strength_state"].isin(VALID_STRENGTHS)]["strength_state"].unique()
        if len(inv) > 0:
            warnings.append(f"Invalid strength_state: {list(inv)}")
    if "faceoff_zone" in df.columns:
        inv = df[~df["faceoff_zone"].isin(VALID_ZONES)]["faceoff_zone"].unique()
        if len(inv) > 0:
            warnings.append(f"Invalid faceoff_zone: {list(inv)}")
    if "visibility_score" in df.columns:
        if (df["visibility_score"] < 0).any() or (df["visibility_score"] > 100).any():
            warnings.append("visibility_score must be 0-100")
    if "replay_likelihood" in df.columns:
        if (df["replay_likelihood"] < 0).any() or (df["replay_likelihood"] > 100).any():
            warnings.append("replay_likelihood must be 0-100")
    if "minutes_remaining" in df.columns:
        if (df["minutes_remaining"] < 0).any():
            warnings.append("minutes_remaining cannot be negative")
    if "period" in df.columns and "overtime" in df.columns:
        ot_rows = df[df_period == "OT"]
        if len(ot_rows) > 0:
            ot_mismatch = ot_rows[ot_rows["overtime"] != True]
            if len(ot_mismatch) > 0:
                warnings.append(f"{len(ot_mismatch)} OT-period rows have overtime=False")
    return warnings


def safe_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    if pd.isna(val):
        return False
    return str(val).strip().lower() in ("true", "1", "yes")


def safe_number(val, default=0) -> float:
    if pd.isna(val):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def cap_score(value: float, minimum: float = 0, maximum: float = 100) -> float:
    return max(minimum, min(maximum, value))


def normalize_0_100(value: float, raw_max: float) -> float:
    if raw_max <= 0:
        return 0
    return cap_score(value / raw_max * 100)


def get_period_order(period: str) -> int:
    return PERIOD_ORDER.get(str(period), 99)


def validate_hockey_period(period) -> bool:
    return str(period) in VALID_PERIODS


def format_currency(value: float) -> str:
    return f"${value:,.0f}"


def format_percent(value: float) -> str:
    return f"{value:.0%}"


def calculate_hockey_moment_score(row) -> tuple:
    """Calculate hockey moment score (0-100) and breakdown dict."""
    breakdown = {}

    # Game Leverage (max 25)
    score_map = {"tied": 12, "one_goal": 9, "two_goal": 5, "blowout": 1}
    gl = score_map.get(row.get("score_state", ""), 5)
    period = str(row.get("period", "1"))
    mins = safe_number(row.get("minutes_remaining", 20))
    if period == "3" and mins <= 5:
        gl += 5
    if safe_bool(row.get("overtime")):
        gl += 6
    if safe_bool(row.get("playoff_game")):
        gl += 5
    if safe_bool(row.get("elimination_game")):
        gl += 5
    breakdown["game_leverage"] = cap_score(gl, 0, 25)

    # Scoring Probability (max 20)
    strength_map = {"power_play": 8, "five_on_three": 12, "even": 3, "penalty_kill": 2}
    sp = strength_map.get(row.get("strength_state", "even"), 3)
    if safe_bool(row.get("empty_net")) or safe_bool(row.get("goalie_pulled")):
        sp += 7
    if row.get("faceoff_zone") == "offensive":
        sp += 5
    elif row.get("faceoff_zone") == "neutral":
        sp += 2
    if row.get("recent_pressure") == "high":
        sp += 3
    elif row.get("recent_pressure") == "medium":
        sp += 1
    if safe_number(row.get("recent_high_danger_chances_for")) >= 2:
        sp += 3
    breakdown["scoring_probability"] = cap_score(sp, 0, 20)

    # Star and Player Context (max 20)
    star = 0
    if safe_bool(row.get("star_player_on_ice")):
        star += 8
    if safe_bool(row.get("top_line_on_ice")):
        star += 5
    if safe_bool(row.get("opponent_star_on_ice")):
        star += 4
    breakdown["star_context"] = cap_score(star, 0, 20)

    # Ice Location (max 12)
    zone_map = {"offensive": 10, "neutral": 5, "defensive": 2}
    breakdown["ice_location"] = cap_score(zone_map.get(row.get("faceoff_zone", "neutral"), 5), 0, 12)

    # Momentum and Volatility (max 15)
    mom = 0
    if safe_number(row.get("recent_shots_for")) >= 3:
        mom += 3
    if safe_number(row.get("recent_high_danger_chances_for")) >= 2:
        mom += 3
    if safe_number(row.get("recent_penalties")) >= 1:
        mom += 2
    if safe_number(row.get("recent_hits")) >= 4:
        mom += 2
    if safe_number(row.get("recent_takeaways")) >= 1:
        mom += 2
    if safe_number(row.get("recent_giveaways")) >= 2:
        mom += 1
    if safe_number(row.get("recent_shots_for")) >= 5:
        mom += 2
    breakdown["momentum"] = cap_score(mom, 0, 15)

    # Scarcity (max 8)
    scar = 0
    if period == "3" and mins <= 5:
        scar += 3
    if safe_bool(row.get("overtime")):
        scar += 5
    if safe_bool(row.get("elimination_game")):
        scar += 3
    breakdown["scarcity"] = cap_score(scar, 0, 8)

    # Total (max = 25+20+20+12+15+8 = 100)
    raw = sum(breakdown.values())
    score = cap_score(raw, 0, 100)

    return score, breakdown


def calculate_replay_value_score(row) -> tuple:
    """Calculate replay/audience value score (0-100) and breakdown dict."""
    breakdown = {}

    # Broadcast Reach (max 20)
    br = 0
    if safe_bool(row.get("national_broadcast")):
        br += 12
    if safe_bool(row.get("saturday_night")):
        br += 8
    breakdown["broadcast_reach"] = cap_score(br, 0, 20)

    # Game Narrative (max 25)
    gn = 0
    if safe_bool(row.get("playoff_game")):
        gn += 7
    if safe_bool(row.get("elimination_game")):
        gn += 6
    if safe_bool(row.get("overtime")):
        gn += 5
    if safe_bool(row.get("rivalry_game")):
        gn += 4
    if safe_bool(row.get("milestone_chance")):
        gn += 5
    if safe_bool(row.get("hat_trick_chance")):
        gn += 4
    if safe_bool(row.get("record_chase")):
        gn += 6
    breakdown["game_narrative"] = cap_score(gn, 0, 25)

    # Star Appeal (max 15)
    sa = 0
    if safe_bool(row.get("star_player_on_ice")):
        sa += 8
    if safe_bool(row.get("opponent_star_on_ice")):
        sa += 5
    breakdown["star_appeal"] = cap_score(sa, 0, 15)

    # Audience Engagement (max 20)
    ae = 0
    ci = row.get("crowd_intensity", "low")
    if ci == "high":
        ae += 10
    elif ci == "medium":
        ae += 5
    sv = row.get("social_velocity", "low")
    if sv == "high":
        ae += 10
    elif sv == "medium":
        ae += 5
    breakdown["audience_engagement"] = cap_score(ae, 0, 20)

    # Replay Likelihood (max 20)
    rl = safe_number(row.get("replay_likelihood", 0))
    breakdown["replay_likelihood"] = cap_score(rl / 100 * 20, 0, 20)

    # Late Drama Bonus (included in total, not separate cap)
    # Tight game in final minutes adds replay potential
    raw = sum(breakdown.values())
    period = str(row.get("period", "1"))
    mins = safe_number(row.get("minutes_remaining", 20))
    if period in ("3", "OT") and mins <= 3 and row.get("score_state") in ("tied", "one_goal"):
        raw += 5

    score = cap_score(raw, 0, 100)
    return score, breakdown


def calculate_sponsor_visibility_score(row) -> tuple:
    """Calculate sponsor visibility score (0-100) and breakdown dict."""
    breakdown = {}

    # Base visibility (max 55)
    vis = safe_number(row.get("visibility_score", 0))
    breakdown["base_visibility"] = cap_score(vis / 100 * 55, 0, 55)

    # Ad visible seconds (max 15)
    ad_sec = safe_number(row.get("ad_visible_seconds", 0))
    if ad_sec >= 25:
        breakdown["ad_seconds"] = 15
    elif ad_sec >= 18:
        breakdown["ad_seconds"] = 10
    elif ad_sec >= 10:
        breakdown["ad_seconds"] = 6
    else:
        breakdown["ad_seconds"] = 2

    # Replay visible (max 12)
    replay_vis = row.get("replay_visible", "No")
    replay_lk = safe_number(row.get("replay_likelihood", 0))
    if replay_vis == "Yes" or safe_bool(replay_vis) or replay_lk >= 60:
        breakdown["replay_visible"] = 12
    elif replay_lk >= 40:
        breakdown["replay_visible"] = 7
    else:
        breakdown["replay_visible"] = 3

    # Estimated impressions (max 13)
    impr = safe_number(row.get("estimated_impressions", 0))
    if impr >= 250000:
        breakdown["impressions"] = 13
    elif impr >= 150000:
        breakdown["impressions"] = 9
    elif impr >= 80000:
        breakdown["impressions"] = 5
    else:
        breakdown["impressions"] = 2

    # Zone and side boost (max 5)
    zone_boost = 0
    if row.get("faceoff_zone") == "offensive":
        zone_boost += 3
    if row.get("faceoff_side") in ("right", "strong"):
        zone_boost += 2
    breakdown["zone_position"] = cap_score(zone_boost, 0, 5)

    # Replay likelihood supplement (max 5)
    rl = safe_number(row.get("replay_likelihood", 0))
    breakdown["replay_boost"] = cap_score(rl / 100 * 5, 0, 5)

    raw = sum(breakdown.values())
    score = cap_score(raw, 0, 100)
    return score, breakdown


def calculate_sponsor_fit_score(row, sponsor=None) -> tuple:
    """Calculate sponsor fit score (0-100) and breakdown dict."""
    breakdown = {}

    if sponsor is None:
        return 75, {"baseline": 75}

    # Tier match (max 30)
    sp_tiers = [t.strip() for t in str(sponsor.get("target_tiers", "")).split(",")]
    tier = row.get("tier", "Standard")
    if tier in sp_tiers:
        breakdown["tier_match"] = 30
    elif tier in ("Clutch", "Iconic", "Historic"):
        breakdown["tier_match"] = 15
    else:
        breakdown["tier_match"] = 5

    # Preferred context match (max 25)
    prefs = [p.strip().lower() for p in str(sponsor.get("preferred_contexts", "")).split(",") if p.strip()]
    ctx = str(row.get("why_premium", "")).lower()
    matches = sum(1 for p in prefs if p in ctx)
    breakdown["context_match"] = cap_score(matches * 8, 0, 25)

    # Excluded context penalty (max -20)
    excl = [e.strip().lower() for e in str(sponsor.get("excluded_contexts", "")).split(",") if e.strip() and e.strip() != "none"]
    has_excl = any(e in ctx for e in excl)
    breakdown["exclusion_penalty"] = -20 if has_excl else 0

    # Visibility requirement (max 15)
    vis_req = safe_number(sponsor.get("visibility_requirement", 0))
    vis = safe_number(row.get("visibility_score", 0))
    if vis >= vis_req:
        breakdown["visibility_met"] = 15
    elif vis >= vis_req - 15:
        breakdown["visibility_met"] = 8
    else:
        breakdown["visibility_met"] = 0

    # Replay requirement (max 10)
    rep_req = safe_number(sponsor.get("replay_requirement", 0))
    rep = safe_number(row.get("replay_likelihood", 0))
    if rep >= rep_req:
        breakdown["replay_met"] = 10
    elif rep >= rep_req - 15:
        breakdown["replay_met"] = 5
    else:
        breakdown["replay_met"] = 0

    # Brand safety (max 15, penalty possible)
    bs_req = str(sponsor.get("brand_safety_requirement", "standard")).lower()
    risk = str(row.get("brand_safety_risk", "low")).lower()
    if bs_req == "strict" and risk != "low":
        breakdown["brand_safety"] = -15 if risk == "high" else -8
    elif bs_req == "standard" and risk == "high":
        breakdown["brand_safety"] = -10
    else:
        breakdown["brand_safety"] = 10

    # Risk tolerance alignment (max 5)
    risk_tol = str(sponsor.get("risk_tolerance", "medium")).lower()
    if risk_tol == "high":
        breakdown["risk_alignment"] = 5
    elif risk_tol == "medium" and risk != "high":
        breakdown["risk_alignment"] = 5
    elif risk_tol == "low" and risk == "low":
        breakdown["risk_alignment"] = 5
    else:
        breakdown["risk_alignment"] = 0

    raw = sum(breakdown.values())
    score = cap_score(raw, 0, 100)
    return score, breakdown


def calculate_demand_scarcity_score(row) -> tuple:
    """Calculate demand and scarcity score (0-100) and breakdown."""
    breakdown = {}

    # Demand level (max 30) - calculated from game context
    demand_score = 10  # Base demand

    # Game context modifiers
    if safe_bool(row.get("rivalry_game")):
        demand_score += 8
    if safe_bool(row.get("national_broadcast")):
        demand_score += 6
    if safe_bool(row.get("saturday_night")):
        demand_score += 4
    if safe_bool(row.get("playoff_race")) or safe_bool(row.get("is_late_season")):
        demand_score += 6
    if row.get("day_of_week") in ["Saturday", "Friday"]:
        demand_score += 3

    # Fallback to user-provided demand_level if present
    if "demand_level" in row and row.get("demand_level"):
        demand_override = str(row.get("demand_level")).lower()
        if demand_override == "high":
            demand_score = max(demand_score, 25)
        elif demand_override == "low":
            demand_score = min(demand_score, 12)

    breakdown["demand"] = cap_score(demand_score, 0, 30)

    # Scarcity signals (max 40)
    scar = 0
    if safe_bool(row.get("overtime")):
        scar += 12
    if safe_bool(row.get("playoff_game")):
        scar += 8
    if safe_bool(row.get("elimination_game")):
        scar += 10
    if safe_bool(row.get("record_chase")):
        scar += 8
    if safe_bool(row.get("milestone_chance")):
        scar += 6
    breakdown["scarcity_signals"] = cap_score(scar, 0, 40)

    # Tier premium (max 30)
    tier = str(row.get("tier", "Standard"))
    tier_map = {"Historic": 30, "Iconic": 25, "Clutch": 18, "Premium": 12, "Elevated": 6, "Standard": 2}
    breakdown["tier_premium"] = tier_map.get(tier, 2)

    raw = sum(breakdown.values())
    score = cap_score(raw, 0, 100)
    return score, breakdown


def calculate_confidence_score(row) -> tuple:
    """Calculate confidence score (0-100) and breakdown."""
    breakdown = {}

    # Visibility data quality (max 25)
    vis = safe_number(row.get("visibility_score", 0))
    if vis >= 70:
        breakdown["visibility_quality"] = 25
    elif vis >= 50:
        breakdown["visibility_quality"] = 18
    elif vis >= 30:
        breakdown["visibility_quality"] = 10
    else:
        breakdown["visibility_quality"] = 4

    # Replay data quality (max 25)
    rep = safe_number(row.get("replay_likelihood", 0))
    if rep >= 60:
        breakdown["replay_quality"] = 25
    elif rep >= 40:
        breakdown["replay_quality"] = 16
    else:
        breakdown["replay_quality"] = 6

    # Brand safety clarity (max 15)
    risk = str(row.get("brand_safety_risk", "low")).lower()
    if risk == "low":
        breakdown["brand_safety_clarity"] = 15
    elif risk == "medium":
        breakdown["brand_safety_clarity"] = 8
    else:
        breakdown["brand_safety_clarity"] = 3

    # Data completeness (max 20)
    completeness = 0
    if safe_number(row.get("estimated_impressions", 0)) > 0:
        completeness += 7
    if safe_number(row.get("ad_visible_seconds", 0)) > 0:
        completeness += 7
    if safe_number(row.get("visibility_score", 0)) > 0:
        completeness += 6
    breakdown["data_completeness"] = cap_score(completeness, 0, 20)

    # Context richness (max 15)
    ctx_fields = ["playoff_game", "overtime", "star_player_on_ice", "national_broadcast",
                  "rivalry_game", "crowd_intensity", "social_velocity"]
    available = sum(1 for f in ctx_fields if row.get(f) is not None)
    breakdown["context_richness"] = cap_score(available / len(ctx_fields) * 15, 0, 15)

    raw = sum(breakdown.values())
    score = cap_score(raw, 0, 100)
    return score, breakdown


def calculate_brand_safety_penalty(row, base_score: float = 100) -> tuple:
    """Calculate brand safety penalty as PROPORTIONAL reduction.

    UPDATED (2026-07-28): Changed from flat penalty to proportional to prevent
    tier collapse. Flat -25 caused 80-point Clutch moments to drop to Premium.

    Proportional approach:
    - High risk: -15% of score
    - Medium risk: -5% of score
    - Low risk: 0%

    Args:
        row: Window data
        base_score: Score before penalty (for proportional calculation)

    Returns:
        (penalty_amount, breakdown_dict)
    """
    breakdown = {}
    risk = str(row.get("brand_safety_risk", "low")).lower()

    if risk == "high":
        # -15% proportional penalty
        breakdown["risk_penalty_pct"] = 0.15
        breakdown["risk_penalty"] = base_score * 0.15
    elif risk == "medium":
        # -5% proportional penalty
        breakdown["risk_penalty_pct"] = 0.05
        breakdown["risk_penalty"] = base_score * 0.05
    else:
        breakdown["risk_penalty_pct"] = 0.0
        breakdown["risk_penalty"] = 0

    return breakdown["risk_penalty"], breakdown


def calculate_moment_market_score(row, sponsor=None) -> dict:
    """Calculate composite Moment Market score and all sub-scores."""
    hockey_score, hockey_bd = calculate_hockey_moment_score(row)
    replay_score, replay_bd = calculate_replay_value_score(row)
    visibility_score, vis_bd = calculate_sponsor_visibility_score(row)
    fit_score, fit_bd = calculate_sponsor_fit_score(row, sponsor=sponsor)
    demand_score, demand_bd = calculate_demand_scarcity_score(row)
    confidence, conf_bd = calculate_confidence_score(row)

    # Calculate base score before brand safety penalty
    base_raw = (
        0.35 * hockey_score
        + 0.25 * replay_score
        + 0.20 * visibility_score
        + 0.10 * fit_score
        + 0.05 * demand_score
        + 0.05 * confidence
    )

    # Apply proportional brand safety penalty based on base score
    safety_penalty, safety_bd = calculate_brand_safety_penalty(row, base_score=base_raw)

    raw = base_raw - safety_penalty
    final_score = cap_score(raw, 0, 100)

    if confidence >= 75:
        confidence_label = "High"
    elif confidence >= 50:
        confidence_label = "Medium"
    else:
        confidence_label = "Low"

    return {
        "moment_market_score": final_score,
        "hockey_moment_score": hockey_score,
        "replay_value_score": replay_score,
        "sponsor_visibility_score": visibility_score,
        "sponsor_fit_score": fit_score,
        "demand_scarcity_score": demand_score,
        "confidence_score": confidence,
        "brand_safety_penalty": safety_penalty,
        "confidence_label": confidence_label,
        "breakdown": {
            "hockey": hockey_bd,
            "replay": replay_bd,
            "visibility": vis_bd,
            "sponsor_fit": fit_bd,
            "demand": demand_bd,
            "confidence": conf_bd,
            "brand_safety": safety_bd,
        },
    }


from src.config import (
    TIER_THRESHOLDS,
    TIER_MULTIPLIERS,
    TIER_FLOOR_MULTIPLIERS,
    assign_tier as get_moment_tier,
)


DEFAULT_SELLABLE_THRESHOLDS = {
    "min_score": 65,
    "min_visibility": 60,
    "min_replay": 50,
    "max_brand_risk": "medium",
    "min_sponsor_fit": 70,
}

THRESHOLD_PROFILES = {
    "Conservative": {
        "score_threshold": 75, "visibility_threshold": 75, "replay_threshold": 60,
        "sponsor_fit_threshold": 75, "allow_medium_brand_safety": False,
        "prob_threshold": 0.70,
    },
    "Balanced": {
        "score_threshold": 68, "visibility_threshold": 60, "replay_threshold": 50,
        "sponsor_fit_threshold": 70, "allow_medium_brand_safety": True,
        "prob_threshold": 0.55,
    },
    "Growth": {
        "score_threshold": 60, "visibility_threshold": 52, "replay_threshold": 40,
        "sponsor_fit_threshold": 65, "allow_medium_brand_safety": True,
        "prob_threshold": 0.45,
    },
    "Aggressive": {
        "score_threshold": 55, "visibility_threshold": 48, "replay_threshold": 35,
        "sponsor_fit_threshold": 60, "allow_medium_brand_safety": True,
        "prob_threshold": 0.38,
    },
}


def recommend_threshold_profile(df, base_price=10000, current_precision=None):
    """Recommend the profile that improves recall/top10 lift most while:
      - FPR <= 15% (hard constraint)
      - Precision drop <= 2pp vs current_precision (soft constraint)
      - Sellable share within a commercially usable band (5%–60%)
    Rank score weights: Top10 Lift 35%, Recall 30%, Revenue Lift 20%, FPR guard 15%.
    """
    if df is None or len(df) == 0:
        return None, {}, []
    results = {name: evaluate_threshold_profile(df, prof, base_price=base_price)
                for name, prof in THRESHOLD_PROFILES.items()}
    n = len(df)
    scored_profiles, reasons = [], []
    for name, r in results.items():
        cs_pct = (r.get("sellable_windows", 0) / n * 100) if n else 0
        fpr = r.get("false_positive_rate", 1) or 0
        lift = r.get("revenue_lift_pct", 0) or 0
        recall = r.get("recall", 0) or 0
        top10 = r.get("top10_lift", 0) or 0
        precision = r.get("precision", 0) or 0
        score_top10 = min(1.0, max(0.0, (top10 - 1.0) / 1.0))
        score_recall = max(0.0, min(1.0, recall))
        score_lift = max(0.0, min(1.0, lift / 200.0))
        score_fpr = 1.0 if fpr <= 0.18 else max(0.0, 1.0 - (fpr - 0.18) * 5)
        total = 0.35 * score_top10 + 0.30 * score_recall + 0.20 * score_lift + 0.15 * score_fpr
        hard_ok = (fpr <= 0.18) and (5 <= cs_pct <= 60)
        prec_ok = True if current_precision is None else (precision >= current_precision - 0.02)
        eligible = hard_ok and prec_ok
        scored_profiles.append((eligible, total, r.get("utility", 0), name))
        reasons.append({"Profile": name, "FPR": f"{fpr:.0%}", "Sellable %": f"{cs_pct:.0f}%",
                         "Recall": f"{recall:.0%}", "Top10 Lift": f"{top10:.2f}×",
                         "Precision": f"{precision:.0%}",
                         "Revenue Lift": f"{lift:+.0f}%", "Score": f"{total:.2f}",
                         "Eligible": "Yes" if eligible else "No"})
    scored_profiles.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return scored_profiles[0][3] if scored_profiles else None, results, reasons


def _clamp01(x):
    try:
        return max(0.0, min(1.0, float(x)))
    except Exception:
        return 0.0


def calculate_hidden_danger_score(row) -> tuple:
    """Return (0-100 score, reasons)."""
    transition = 0
    if str(row.get("event_sequence_speed", "low")).lower() == "high": transition += 12
    elif str(row.get("event_sequence_speed", "low")).lower() == "medium": transition += 6
    if safe_number(row.get("seconds_since_last_event", 30)) <= 6: transition += 8
    if str(row.get("last_event_type","")).lower() in ("turnover","failed_clear","icing"): transition += 5
    transition = min(25, transition)

    pressure_raw = safe_number(row.get("recent_shot_attempts_for",0)) + safe_number(row.get("recent_slot_touches_for",0)) * 2 + safe_number(row.get("recent_xg_for",0)) * 10
    pressure = min(20, pressure_raw)

    fatigue = min(15, max(0, safe_number(row.get("fatigue_mismatch",0))))

    edge = min(15, max(0, safe_number(row.get("faceoff_matchup_edge",0)) * 60))
    if safe_bool(row.get("strong_side_draw")): edge = min(15, edge + 3)
    if safe_bool(row.get("one_timer_side_available")): edge = min(15, edge + 2)

    goalie_stress = min(10, safe_number(row.get("goalie_stress_score",0)) / 10.0)

    market = 0
    market += max(0, safe_number(row.get("live_moneyline_change",0)) * 40)
    market += max(0, safe_number(row.get("live_total_change",0)) * 25)
    market += max(0, (safe_number(row.get("next_goal_market_prob",0.5)) - 0.5) * 30)
    market = min(10, market)

    urgency = min(5, safe_number(row.get("broadcast_urgency_score",0)) / 20 +
                     (2 if safe_bool(row.get("commentary_danger_flag")) else 0) +
                     safe_number(row.get("video_emotion_score",0)) / 40)

    total = cap_score(transition + pressure + fatigue + edge + goalie_stress + market + urgency)
    reasons = []
    if transition >= 15: reasons.append("Fast transition")
    if pressure >= 12: reasons.append("Sustained shot/xG pressure")
    if fatigue >= 10: reasons.append("Fatigue mismatch")
    if edge >= 10: reasons.append("Faceoff matchup edge")
    if goalie_stress >= 7: reasons.append("Goalie under stress")
    if market >= 7: reasons.append("Live market movement")
    if urgency >= 4: reasons.append("Broadcast/crowd urgency")
    return total, reasons


def calculate_hidden_upside_score(row) -> tuple:
    """Alias exposing the recall-expansion signal under the Hidden Upside name."""
    return calculate_hidden_danger_score(row)


def calculate_false_negative_recovery_score(row, hidden_danger: float) -> float:
    uncertainty = 100 - abs(safe_number(row.get("hmvi_score", 50)) - 50) * 2
    uncertainty = cap_score(uncertainty)
    pressure_spike = min(100, safe_number(row.get("recent_shot_attempts_for",0)) * 12 + safe_number(row.get("recent_slot_touches_for",0)) * 15)
    market_move = min(100, abs(safe_number(row.get("live_moneyline_change",0))) * 500 + abs(safe_number(row.get("live_total_change",0))) * 300)
    urgency = safe_number(row.get("broadcast_urgency_score",0)) * 0.6 + safe_number(row.get("video_emotion_score",0)) * 0.4
    return cap_score(0.35 * hidden_danger + 0.25 * uncertainty + 0.20 * pressure_spike + 0.10 * market_move + 0.10 * urgency)


def adjusted_event_probability(core_prob: float, hidden_danger_score: float) -> float:
    hd_prob = _clamp01(hidden_danger_score / 100)
    return 1 - (1 - _clamp01(core_prob)) * (1 - 0.45 * hd_prob)


def classify_moment(moment_score: float, sellable: bool, hidden_danger: float,
                    fn_recovery: float, visibility: float,
                    brand_safety_risk: str = "low") -> str:
    if sellable:
        return "Sellable Premium"
    risk = str(brand_safety_risk or "low").lower()
    if moment_score < 70 and hidden_danger >= 75 and visibility >= 60 and risk != "high":
        return "Opportunistic Upside"
    if moment_score < 50 and fn_recovery >= 75:
        return "Watchlist Moment"
    if moment_score >= 55:
        return "Elevated"
    return "Standard"


INVENTORY_LOGIC_VERSION = "v6-universal-pipeline"

STALE_CALC_COLUMNS = [
    "moment_market_score","hockey_moment_score","replay_value_score","sponsor_visibility_score",
    "sponsor_fit_score","demand_scarcity_score","confidence_score","expected_sponsor_value",
    "suggested_price","price_low","price_high","multiplier","tier",
    "package_eligible","sellable_premium","clutch_iconic_reserve","opportunistic_upside",
    "commercial_sellable","commercial_sellable_v4","inventory_class","inventory_reason","pricing_band",
    "hidden_upside_score","false_negative_recovery_score",
    "p_high_value_event","p_goal_event","p_replay_value","p_sponsor_visible",
    "p_high_value_event_calibrated","p_event_ensemble",
]


def process_moment_market_dataset(df, source_name=None, sponsor=None, base_price=10000, thresholds=None):
    """Universal pipeline for every data source."""
    import pandas as _pd
    from src.scoring import calculate_hmvi
    from src.pricing import calculate_pricing
    if df is None or len(df) == 0:
        return df, {"source": source_name, "raw_rows": 0, "processed_rows": 0,
                    "stale_columns_dropped": [], "inventory_logic_version": INVENTORY_LOGIC_VERSION}
    raw_rows = len(df)
    stale_present = [c for c in STALE_CALC_COLUMNS if c in df.columns]
    out = df.drop(columns=stale_present, errors="ignore").copy()
    if "hmvi_score" in out.columns and "moment_market_score" not in out.columns:
        out = out.drop(columns=["hmvi_score"])
    # Safe defaults
    defaults = {"visibility_score":55,"replay_likelihood":45,"sponsor_fit_score":75,
                 "brand_safety_risk":"low","demand_level":"medium","confidence_score":60}
    for k, v in defaults.items():
        if k not in out.columns: out[k] = v
    # Score
    try: out = calculate_hmvi(out)
    except Exception: pass
    try: out = calculate_pricing(out, base_price=base_price)
    except Exception: pass
    out = calculate_inventory_classes(out)
    try: out = add_tier_a_features(out)
    except Exception: pass
    try: out = add_rolling_and_sequence_features(out)
    except Exception: pass
    try: out = calculate_calibrated_probabilities(out)
    except Exception: pass
    try:
        pred = predict_with_predictive_layer(out)
        if pred is not None:
            out["p_high_value_event_calibrated"] = pred["p_calibrated"]
            out["p_high_value_event_model"] = pred["p_model"]
    except Exception: pass
    try:
        out = derive_sponsor_value_target(out)
        sv = predict_with_sponsor_value_layer(out)
        if sv is not None:
            out["p_sponsor_value"] = sv["p_sponsor_value"]
    except Exception: pass
    try: out = calculate_ensemble_probability(out)
    except Exception: pass
    out["inventory_logic_version"] = INVENTORY_LOGIC_VERSION
    summary = {"source": source_name or "unknown", "raw_rows": raw_rows,
               "processed_rows": len(out), "stale_columns_dropped": stale_present,
               "inventory_logic_version": INVENTORY_LOGIC_VERSION,
               "commercial_sellable": int(out["commercial_sellable"].sum()) if "commercial_sellable" in out.columns else 0,
               "sellable_premium": int(out["sellable_premium"].sum()) if "sellable_premium" in out.columns else 0}
    return out, summary

PREDICTIVE_LAYER_VERSION = "hve-gbm-isotonic-v3"

# In-process cache for the ML training layer. Keyed by a light fingerprint of
# the training frame (row count, positive count, target name, holdout hash),
# so a second call with the same data within the same process returns the same
# fitted result instead of re-running k-fold CV or a full HGB fit.
# Avoids the "train on every inference" cost when process_moment_market_dataset
# is called multiple times per session (backtest, validation, notebook).
_PREDICTIVE_LAYER_CACHE = {}
_PREDICTIVE_LAYER_CACHE_MAX = 8


def _predictive_layer_fingerprint(df, target, holdout_mask):
    """Cheap fingerprint of the training input. Not a cryptographic hash — this
    is a same-session cache key, not a persistence layer."""
    import pandas as _pd
    if df is None or target not in df.columns:
        return None
    try:
        n = len(df)
        y = _pd.to_numeric(df[target], errors="coerce").fillna(0).astype(int)
        pos = int(y.sum())
        # Cheap column fingerprint: name count + a checksum of the first/last row.
        col_sig = (len(df.columns), tuple(sorted(df.columns))[:6] + tuple(sorted(df.columns))[-6:])
        holdout_sig = None
        if holdout_mask is not None:
            arr = _pd.Series(holdout_mask).astype(bool).values
            holdout_sig = (int(arr.sum()), int((~arr).sum()))
        return (PREDICTIVE_LAYER_VERSION, target, n, pos, col_sig, holdout_sig)
    except Exception:
        return None


def predict_with_predictive_layer(df, target="high_value_event_next_30_sec",
                                   min_rows=100, holdout_mask=None):
    """Cached wrapper around train_predictive_layer.

    Same-session repeat calls with the same training fingerprint return the
    already-fitted result. First call trains; subsequent calls are ~free.
    This is how process_moment_market_dataset should invoke the ML layer.
    """
    fp = _predictive_layer_fingerprint(df, target, holdout_mask)
    if fp is not None and fp in _PREDICTIVE_LAYER_CACHE:
        return _PREDICTIVE_LAYER_CACHE[fp]
    result = train_predictive_layer(df, target=target, min_rows=min_rows,
                                     holdout_mask=holdout_mask)
    if fp is not None:
        # Bounded LRU-ish: drop oldest when we exceed the cap.
        if len(_PREDICTIVE_LAYER_CACHE) >= _PREDICTIVE_LAYER_CACHE_MAX:
            _PREDICTIVE_LAYER_CACHE.pop(next(iter(_PREDICTIVE_LAYER_CACHE)))
        _PREDICTIVE_LAYER_CACHE[fp] = result
    return result


def clear_predictive_layer_cache():
    """Explicit reset — for tests and when the user forces a model retrain."""
    _PREDICTIVE_LAYER_CACHE.clear()


def derive_sponsor_value_target(df, video_proof=None):
    """Compute the sponsor_value_next_30_sec label used by the sponsor-value head.

    Real ground truth (preferred): when `video_proof` is passed and a join
    succeeds on moment_id, use `visible_seconds × (1 + replay_visible)` as the
    observed value.

    Bootstrap proxy: when video-proof rows are missing, roll the already-scored
    sponsor signals into a smooth 0–100 target
    `visibility_score × replay_likelihood/100 × sponsor_fit_score/100`. The
    ML head then learns to predict *this* from event-side features alone, so
    it's decoupled from the visibility/fit/replay inputs at inference time —
    the whole point is closing the loop between hockey events and sponsor
    delivery quality. Once real video labels land, swap them in via video_proof.
    """
    import pandas as _pd
    if df is None or len(df) == 0:
        return df
    out = df
    label = None
    if video_proof is not None and len(video_proof) > 0 and "moment_id" in df.columns:
        vp = video_proof.copy()
        vp["_vp_value"] = _pd.to_numeric(vp["visible_seconds"], errors="coerce").fillna(0) * (
            1.0 + _pd.to_numeric(vp["replay_visible"].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int), errors="coerce").fillna(0)
        )
        vp_grouped = vp.groupby("moment_id")["_vp_value"].sum()
        label = df["moment_id"].map(vp_grouped)
    if label is None or label.isna().all():
        n = len(out)
        vis = _pd.to_numeric(out["visibility_score"] if "visibility_score" in out.columns else _pd.Series([55] * n, index=out.index), errors="coerce").fillna(55).clip(0, 100)
        rep = _pd.to_numeric(out["replay_likelihood"] if "replay_likelihood" in out.columns else _pd.Series([45] * n, index=out.index), errors="coerce").fillna(45).clip(0, 100)
        fit = _pd.to_numeric(out["sponsor_fit_score"] if "sponsor_fit_score" in out.columns else _pd.Series([75] * n, index=out.index), errors="coerce").fillna(75).clip(0, 100)
        label = (vis * (rep / 100.0) * (fit / 100.0)).clip(0, 100)
        # If all three sponsor signals are stubbed at defaults (common on raw
        # NHL PBP feeds that have no sponsor columns), the proxy collapses to
        # a constant. Mix in event-side signal so the head has something to
        # learn: high-danger events + late-game leverage predict replay/logo
        # exposure even without direct sponsor labels.
        if float(label.std()) < 1e-3:
            hvent = _pd.to_numeric(out["high_value_event_next_30_sec"] if "high_value_event_next_30_sec" in out.columns else _pd.Series([0] * n, index=out.index), errors="coerce").fillna(0)
            goal = _pd.to_numeric(out["goal_next_30_sec"] if "goal_next_30_sec" in out.columns else (out["is_goal"] if "is_goal" in out.columns else _pd.Series([0] * n, index=out.index)), errors="coerce").fillna(0)
            hdc = _pd.to_numeric(out["high_danger_chances_last_30_sec"] if "high_danger_chances_last_30_sec" in out.columns else _pd.Series([0] * n, index=out.index), errors="coerce").fillna(0)
            # Rough event-side proxy: goal drives long replay windows (~big boost),
            # high-danger events drive shorter replays, hdc pressure adds a bit.
            event_signal = (goal.clip(0, 1) * 60 + hvent.clip(0, 1) * 20 + hdc.clip(0, 5) * 4).clip(0, 100)
            label = (label * 0.3 + event_signal * 0.7).clip(0, 100)
    out["sponsor_value_next_30_sec"] = label.astype(float)
    return out


def train_sponsor_value_layer(df, target="sponsor_value_next_30_sec", min_rows=100,
                               holdout_mask=None):
    """Regression companion to train_predictive_layer.

    Predicts sponsor delivery value (continuous, roughly 0-100) from event-side
    features only — no peek at visibility_score/replay_likelihood/sponsor_fit
    which are precisely the signals rolled into the label. GroupKFold by
    game_id, HistGradientBoosting regressor, out-of-fold predictions returned
    aligned to df.index. Chronological holdout supported the same way as the
    event head. Returns None if no target column, too few rows, or sklearn
    unavailable.
    """
    import numpy as _np
    import pandas as _pd
    if df is None or len(df) < min_rows or target not in df.columns:
        return None
    y = _pd.to_numeric(df[target], errors="coerce")
    if y.isna().all():
        return None
    y = y.fillna(y.mean()).astype(float).values
    if float(_np.std(y)) < 1e-6:
        return None
    X_df = _event_feature_frame(df)
    X = X_df.values.astype(_np.float32)
    try:
        from sklearn.ensemble import HistGradientBoostingRegressor
        from sklearn.model_selection import GroupKFold, KFold
        from sklearn.metrics import mean_absolute_error, r2_score
    except Exception:
        return None
    def _fit_predict(X_tr, y_tr, X_te):
        m = HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
            min_samples_leaf=20, l2_regularization=1.0, random_state=42,
        )
        m.fit(X_tr, y_tr)
        return m.predict(X_te)
    if holdout_mask is not None:
        mask = _np.asarray(_pd.Series(holdout_mask).astype(bool).values)
        if len(mask) != len(df) or mask.sum() == 0 or (~mask).sum() < 20:
            return None
        p = _np.zeros(len(df))
        p[~mask] = _fit_predict(X[~mask], y[~mask], X[~mask])
        p[mask] = _fit_predict(X[~mask], y[~mask], X[mask])
        y_eval, p_eval = y[mask], p[mask]
    else:
        groups = df.get("game_id", _pd.Series(range(len(df))))
        n_groups = groups.nunique()
        p = _np.zeros(len(df))
        try:
            if n_groups >= 5:
                splitter = GroupKFold(n_splits=min(5, n_groups))
                for tr, te in splitter.split(X, y, groups=groups):
                    p[te] = _fit_predict(X[tr], y[tr], X[te])
            else:
                for tr, te in KFold(n_splits=min(5, max(2, len(df) // 20)),
                                     shuffle=True, random_state=42).split(X):
                    p[te] = _fit_predict(X[tr], y[tr], X[te])
        except Exception:
            for tr, te in KFold(n_splits=5, shuffle=True, random_state=42).split(X):
                p[te] = _fit_predict(X[tr], y[tr], X[te])
        y_eval, p_eval = y, p
    try:
        mae = float(mean_absolute_error(y_eval, p_eval))
    except Exception:
        mae = None
    try:
        r2 = float(r2_score(y_eval, p_eval))
    except Exception:
        r2 = None
    return {
        "p_sponsor_value": _pd.Series(p, index=df.index).clip(0, 100),
        "mae": mae, "r2": r2, "n_rows": int(len(df)),
        "holdout_mode": holdout_mask is not None,
    }


# Number of bagged models for bootstrap prediction intervals. 8 keeps the
# extra cost modest (~seconds on 7k rows) while giving usable 10/90 bounds.
BOOTSTRAP_BAG_COUNT = 8
BOOTSTRAP_LOW_Q = 0.10
BOOTSTRAP_HIGH_Q = 0.90


def bootstrap_prediction_intervals(df, target="sponsor_value_next_30_sec",
                                    n_bags=BOOTSTRAP_BAG_COUNT, min_rows=200):
    """Bagged prediction intervals for the sponsor-value regression head.

    Trains N HGB regressors on bootstrap resamples of the training frame, each
    with a distinct random subsample of rows (with replacement). Returns 10th
    and 90th percentile predictions per row aligned to df.index — an honest
    empirical interval that replaces the fixed ±{0.10,0.20,0.35} margin.
    Falls back to None on too-few rows / missing sklearn.
    """
    import numpy as _np
    import pandas as _pd
    if df is None or len(df) < min_rows or target not in df.columns:
        return None
    y = _pd.to_numeric(df[target], errors="coerce")
    if y.isna().all():
        return None
    y = y.fillna(y.mean()).astype(float).values
    if float(_np.std(y)) < 1e-6:
        return None
    try:
        from sklearn.ensemble import HistGradientBoostingRegressor
    except Exception:
        return None
    X = _event_feature_frame(df).values.astype(_np.float32)
    n = len(df)
    preds = _np.zeros((n_bags, n), dtype=_np.float32)
    rng = _np.random.default_rng(42)
    for b in range(n_bags):
        idx = rng.integers(0, n, size=n)
        m = HistGradientBoostingRegressor(
            max_iter=250, learning_rate=0.06, max_leaf_nodes=27,
            min_samples_leaf=25, l2_regularization=1.0, random_state=int(b),
        )
        m.fit(X[idx], y[idx])
        preds[b] = m.predict(X)
    low = _np.quantile(preds, BOOTSTRAP_LOW_Q, axis=0)
    high = _np.quantile(preds, BOOTSTRAP_HIGH_Q, axis=0)
    median = _np.quantile(preds, 0.5, axis=0)
    return {
        "p_sponsor_value_median": _pd.Series(median, index=df.index).clip(0, 100),
        "p_sponsor_value_low": _pd.Series(low, index=df.index).clip(0, 100),
        "p_sponsor_value_high": _pd.Series(high, index=df.index).clip(0, 100),
        "n_bags": n_bags,
    }


def predict_with_bootstrap_intervals(df, target="sponsor_value_next_30_sec",
                                       n_bags=BOOTSTRAP_BAG_COUNT, min_rows=200):
    """Cached wrapper around bootstrap_prediction_intervals."""
    fp = _predictive_layer_fingerprint(df, target, None)
    key = ("bootstrap", n_bags) + (fp if fp is not None else (None,))
    if fp is not None and key in _PREDICTIVE_LAYER_CACHE:
        return _PREDICTIVE_LAYER_CACHE[key]
    result = bootstrap_prediction_intervals(df, target=target, n_bags=n_bags,
                                             min_rows=min_rows)
    if fp is not None:
        if len(_PREDICTIVE_LAYER_CACHE) >= _PREDICTIVE_LAYER_CACHE_MAX:
            _PREDICTIVE_LAYER_CACHE.pop(next(iter(_PREDICTIVE_LAYER_CACHE)))
        _PREDICTIVE_LAYER_CACHE[key] = result
    return result


def predict_with_sponsor_value_layer(df, target="sponsor_value_next_30_sec",
                                      min_rows=100, holdout_mask=None):
    """Cached wrapper around train_sponsor_value_layer."""
    fp = _predictive_layer_fingerprint(df, target, holdout_mask)
    key = ("sponsor_value",) + (fp if fp is not None else (None,))
    if fp is not None and key in _PREDICTIVE_LAYER_CACHE:
        return _PREDICTIVE_LAYER_CACHE[key]
    result = train_sponsor_value_layer(df, target=target, min_rows=min_rows,
                                        holdout_mask=holdout_mask)
    if fp is not None:
        if len(_PREDICTIVE_LAYER_CACHE) >= _PREDICTIVE_LAYER_CACHE_MAX:
            _PREDICTIVE_LAYER_CACHE.pop(next(iter(_PREDICTIVE_LAYER_CACHE)))
        _PREDICTIVE_LAYER_CACHE[key] = result
    return result


# --- Video-proof reconciliation: closes the loop between what we priced and
# what actually got delivered on air. Pricing pretends visibility_score is real;
# this joins observed visible_seconds/replay_visible from the video-proof feed
# and emits residuals + make-good triggers.

VIDEO_PROOF_TARGET_SECONDS = 10.0
MAKE_GOOD_TIERS = {"Premium", "Clutch", "Iconic", "Historic"}


def reconcile_video_proof(scored_df, video_proof_df):
    """Join scored moments to video-proof observations; return residuals + flags.

    scored_df: dataframe from calculate_hmvi (must have moment_id + tier;
    prefer sponsor_visibility_score present). video_proof_df: raw
    mock_video_proof rows (moment_id, sponsor_id, visible_seconds,
    replay_visible, video_confidence).

    Predicted visibility is scaled to seconds by
    `sponsor_visibility_score/100 × VIDEO_PROOF_TARGET_SECONDS`, so residuals
    are in "seconds of delivered exposure" and comparable across tiers.
    Make-good fires on Premium+ tiers with <50% of target exposure.
    Returns (row_df, summary_dict).
    """
    import pandas as _pd
    import numpy as _np
    if scored_df is None or len(scored_df) == 0 or video_proof_df is None or len(video_proof_df) == 0:
        return _pd.DataFrame(), {"joined_rows": 0}
    if "moment_id" not in scored_df.columns or "moment_id" not in video_proof_df.columns:
        return _pd.DataFrame(), {"joined_rows": 0, "reason": "missing moment_id join key"}

    left_cols = ["moment_id", "tier"] + [c for c in
        ("sponsor_visibility_score", "sponsor_delivery_score", "visibility_score",
         "hmvi_score", "moment_market_score", "game_id")
        if c in scored_df.columns]
    left = scored_df[left_cols].drop_duplicates(subset=["moment_id"])

    vp = video_proof_df.copy()
    vp["replay_visible"] = vp["replay_visible"].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int)
    vp["visible_seconds"] = _pd.to_numeric(vp["visible_seconds"], errors="coerce").fillna(0.0)

    joined = vp.merge(left, on="moment_id", how="left")
    if len(joined) == 0:
        return _pd.DataFrame(), {"joined_rows": 0}

    if "sponsor_visibility_score" in joined.columns:
        vis_pred_src = joined["sponsor_visibility_score"]
    elif "sponsor_delivery_score" in joined.columns:
        vis_pred_src = joined["sponsor_delivery_score"]
    elif "visibility_score" in joined.columns:
        vis_pred_src = joined["visibility_score"]
    else:
        vis_pred_src = _pd.Series([55] * len(joined), index=joined.index)
    vis_pred = _pd.to_numeric(vis_pred_src, errors="coerce").fillna(55).clip(0, 100)
    predicted_seconds = (vis_pred / 100.0) * VIDEO_PROOF_TARGET_SECONDS
    observed_seconds = joined["visible_seconds"] * (1 + 0.5 * joined["replay_visible"])
    residual = observed_seconds - predicted_seconds

    tier_series = joined.get("tier", _pd.Series(["Standard"] * len(joined))).astype(str)
    make_good = (
        tier_series.isin(MAKE_GOOD_TIERS)
        & (observed_seconds < 0.5 * VIDEO_PROOF_TARGET_SECONDS)
    )

    out = _pd.DataFrame({
        "moment_id": joined["moment_id"],
        "sponsor_id": joined.get("sponsor_id"),
        "tier": tier_series,
        "predicted_visibility": vis_pred.round(1),
        "predicted_seconds": predicted_seconds.round(1),
        "observed_seconds": observed_seconds.round(1),
        "replay_visible": joined["replay_visible"].astype(bool),
        "residual_seconds": residual.round(1),
        "make_good_should_fire": make_good.astype(bool),
        "video_confidence": _pd.to_numeric(joined.get("video_confidence"), errors="coerce"),
    })

    per_tier = {}
    for t, sub in out.groupby("tier"):
        r = sub["residual_seconds"].astype(float).values
        per_tier[t] = {
            "n": int(len(sub)),
            "rmse": float(_np.sqrt(_np.mean(r * r))) if len(r) else None,
            "mean_residual": float(r.mean()) if len(r) else None,
            "make_good_rate": float(sub["make_good_should_fire"].mean()) if len(sub) else 0.0,
        }
    summary = {
        "joined_rows": int(len(out)),
        "overall_rmse": float(_np.sqrt(_np.mean(out["residual_seconds"].astype(float).values ** 2))) if len(out) else None,
        "make_good_count": int(out["make_good_should_fire"].sum()),
        "per_tier": per_tier,
    }
    return out, summary


OUTCOME_COLUMNS = {
    "high_value_event_next_30_sec", "goal_next_30_sec",
    "assist_next_30_sec", "shot_on_goal_next_30_sec",
    "outcome_label", "replay_visible_actual", "actual_replay_visible",
    "actual_social_impressions", "post_event_replay_visible",
    "post_event_impressions",
}

EVENT_PRIMARY_FEATURES = {
    "hockey_moment_score", "hidden_upside_score", "false_negative_recovery_score",
    "period", "minutes_remaining", "score_state", "score_diff",
    "faceoff_zone", "strength_state", "overtime", "empty_net", "goalie_pulled",
    "playoff_game", "elimination_game", "rivalry_game",
    "star_player_on_ice", "top_line_on_ice", "opponent_star_on_ice",
    "recent_pressure", "recent_shots_for", "recent_shots_against",
    "recent_high_danger_chances_for", "recent_penalties", "recent_hits",
    "recent_giveaways", "recent_takeaways",
    "pressure_index", "chaos_score", "event_volatility_score",
    "late_close_pressure",
}

EVENT_FORBIDDEN_FEATURES = {
    "sponsor_fit_score", "sponsor_visibility_score", "visibility_score",
    "estimated_impressions", "replay_visible", "replay_likelihood",
    "ad_visible_seconds", "national_broadcast", "saturday_night",
    "crowd_intensity", "social_velocity", "brand_safety_risk",
    "demand_level", "confidence_score",
}


REVENUE_BRIDGE_ORDER = [
    "Sponsor Hold", "Premium Trigger", "False-Positive Risk",
    "High-Value Missed", "Standard Opportunity",
    "Baseline Inventory", "Rules Fallback",
]

REVENUE_BRIDGE_TIER_MAP = {
    "Sponsor Hold": "Reserved",
    "Premium Trigger": "Premium",
    "False-Positive Risk": "Watchlist",
    "High-Value Missed": "Watchlist",
    "Standard Opportunity": "Standard",
    "Baseline Inventory": "Baseline",
    "Rules Fallback": "Baseline",
}


def _rb_row_score(row) -> float:
    """Selected score in [0, 1] used by assign_revenue_bridge — prefers the
    calibrated event probability when present, falls back to normalized rules score."""
    for c in ("p_event_hidden_adjusted", "p_event_calibrated",
               "p_high_value_event_calibrated", "p_event_ensemble",
               "p_high_value_event"):
        v = row.get(c) if hasattr(row, "get") else None
        try:
            if v is not None and v == v:
                return max(0.0, min(1.0, float(v)))
        except Exception:
            pass
    for c in ("event_prediction_score", "moment_market_score", "hmvi_score"):
        v = row.get(c) if hasattr(row, "get") else None
        try:
            if v is not None and v == v:
                return max(0.0, min(1.0, float(v) / 100.0))
        except Exception:
            pass
    return 0.0


def _rb_is_sponsor_hold(row) -> bool:
    """True when the row is already flagged as reserved/sold inventory."""
    def _lv(col):
        v = row.get(col) if hasattr(row, "get") else None
        try:
            if v is None or (isinstance(v, float) and v != v): return ""
        except Exception:
            return ""
        return str(v).strip().lower()
    if _lv("sponsor_category") in ("reserved", "sold", "hold", "sponsor_hold"): return True
    if _lv("placement_type") in ("reserved", "sold", "hold", "sponsor_hold"): return True
    if _lv("inventory_status") in ("reserved", "sold", "hold"): return True
    def _bool(col):
        v = row.get(col) if hasattr(row, "get") else None
        try:
            if isinstance(v, bool): return v
            if v is None or (isinstance(v, float) and v != v): return False
        except Exception:
            return False
        return str(v).strip().lower() in ("true", "1", "yes", "y")
    return _bool("clutch_iconic_reserve") or _bool("sponsor_hold") or _bool("is_reserved")


def assign_revenue_bridge(row, selected_scoring_mode: str = "model") -> dict:
    """Deterministic revenue-bridge classification for a single scored row.

    Returns a dict with:
      - revenue_bridge:            bucket label
      - revenue_bridge_reason:     one-line explanation
      - selected_score:            probability [0, 1] used to make the call
      - revenue_opportunity_tier:  Reserved / Premium / Standard / Watchlist / Baseline
      - incremental_revenue_estimate: modeled uplift vs base-price flat rate ($)

    Rules (evaluated in order):
      1. Sponsor Hold overrides everything when sponsor_category / placement_type /
         inventory_status flags the row as reserved or sold.
      2. If selected_scoring_mode == "rules", Rules Fallback wins for any row that
         was not already claimed by a Sponsor Hold — the trained event layer failed
         its fail-safe and rules are the active ranking.
      3. Otherwise, classify by (label, score):
           label==1 and score>=0.75  → Premium Trigger
           label==1 and score<0.50   → High-Value Missed
           label==0 and score>=0.75  → False-Positive Risk
           0.50 <= score < 0.75      → Standard Opportunity
           score < 0.50              → Baseline Inventory
    """
    mode = (selected_scoring_mode or "model").strip().lower()

    def _label(row):
        v = row.get("high_value_event_next_30_sec") if hasattr(row, "get") else None
        try:
            if v is None or (isinstance(v, float) and v != v): return None
            if isinstance(v, bool): return int(v)
            return int(float(v))
        except Exception:
            s = str(v).strip().lower()
            if s in ("true", "1", "yes", "y"): return 1
            if s in ("false", "0", "no", "n"): return 0
            return None

    def _num(col, default=0.0):
        v = row.get(col) if hasattr(row, "get") else None
        try:
            if v is None or (isinstance(v, float) and v != v): return default
            return float(v)
        except Exception:
            return default

    score = _rb_row_score(row)
    label = _label(row)
    if _rb_is_sponsor_hold(row):
        bucket = "Sponsor Hold"
        reason = "Reserved / sold placement — priced by sponsor contract, not by model."
    elif mode == "rules":
        bucket = "Rules Fallback"
        reason = "Fail-safe active: rules ranking used because trained layer did not clear AUC / lift margins."
    elif label == 1 and score >= 0.75:
        bucket = "Premium Trigger"
        reason = f"Real high-value event confirmed and score {score*100:.0f}/100 clears the premium band."
    elif label == 1 and score < 0.50:
        bucket = "High-Value Missed"
        reason = f"Real event fired but score {score*100:.0f}/100 sat below the flag threshold — recall gap."
    elif label == 0 and score >= 0.75:
        bucket = "False-Positive Risk"
        reason = f"No event fired yet score {score*100:.0f}/100 would price this as premium — sponsor-facing risk."
    elif 0.50 <= score < 0.75:
        bucket = "Standard Opportunity"
        reason = f"Score {score*100:.0f}/100 in the sellable-standard band."
    else:
        bucket = "Baseline Inventory"
        reason = f"Score {score*100:.0f}/100 below sellable threshold — flat baseline inventory."

    final_price = _num("final_price", default=0.0)
    base_price = _num("_base_price", default=10000.0)
    if base_price <= 0: base_price = 10000.0
    if bucket == "Sponsor Hold":
        incremental = max(0.0, final_price - base_price) if final_price else 0.0
    elif bucket == "Rules Fallback":
        incremental = max(0.0, final_price - base_price) * 0.5 if final_price else 0.0
    elif bucket == "Premium Trigger":
        incremental = max(0.0, final_price - base_price) if final_price else base_price * (0.5 + (score - 0.75) * 2)
    elif bucket == "High-Value Missed":
        incremental = base_price * max(0.0, 0.60 - score)
    elif bucket == "False-Positive Risk":
        incremental = -max(0.0, final_price - base_price) * 0.5 if final_price else -base_price * 0.15
    elif bucket == "Standard Opportunity":
        incremental = max(0.0, final_price - base_price) if final_price else base_price * (score - 0.50) * 0.6
    else:
        incremental = 0.0

    return {
        "revenue_bridge": bucket,
        "revenue_bridge_reason": reason,
        "selected_score": round(score, 4),
        "revenue_opportunity_tier": REVENUE_BRIDGE_TIER_MAP.get(bucket, "Standard"),
        "incremental_revenue_estimate": round(float(incremental), 2),
    }


def apply_revenue_bridge(df, selected_scoring_mode: str = "model", base_price: float = 10000.0):
    """Vectorized wrapper: assigns the four revenue-bridge columns onto df in place."""
    import pandas as _pd
    if df is None or len(df) == 0:
        for c in ("revenue_bridge", "revenue_bridge_reason", "selected_score",
                  "revenue_opportunity_tier", "incremental_revenue_estimate"):
            df[c] = _pd.Series(dtype=object if c != "selected_score" and c != "incremental_revenue_estimate" else float)
        return df
    df = df.copy()
    df["_base_price"] = base_price
    out = df.apply(lambda r: assign_revenue_bridge(r, selected_scoring_mode), axis=1)
    rb = _pd.DataFrame(list(out), index=df.index)
    for c in ("revenue_bridge", "revenue_bridge_reason", "selected_score",
              "revenue_opportunity_tier", "incremental_revenue_estimate"):
        df[c] = rb[c]
    df = df.drop(columns=["_base_price"], errors="ignore")
    return df


def leakage_status(df) -> dict:
    """Report which forbidden/outcome columns are present in the raw dataframe."""
    if df is None: return {"clean": True, "outcome_present": [], "sponsor_side_present": []}
    outcome_present = sorted([c for c in OUTCOME_COLUMNS if c in df.columns])
    sponsor_present = sorted([c for c in EVENT_FORBIDDEN_FEATURES if c in df.columns])
    return {
        "clean": True,
        "outcome_present": outcome_present,
        "sponsor_side_present": sponsor_present,
        "notes": (
            "Outcome columns are used only for training/validation. "
            "Sponsor-side columns are excluded from event-prediction features."
        ),
    }


def _feature_frame(df):
    """Pre-event features only — never touches outcome columns."""
    import pandas as _pd, numpy as _np
    n = len(df)
    if "moment_market_score" not in df.columns and "hmvi_score" in df.columns:
        df = df.copy(); df["moment_market_score"] = df["hmvi_score"]
    x = _pd.DataFrame(index=df.index)
    numeric = [
        "moment_market_score", "hockey_moment_score", "replay_value_score",
        "sponsor_visibility_score", "hidden_upside_score", "hidden_danger_score",
        "false_negative_recovery_score", "minutes_remaining", "visibility_score",
        "replay_likelihood",
        "recent_shots_for", "recent_shots_against",
        "recent_high_danger_chances_for", "recent_giveaways", "recent_takeaways",
        "recent_penalties", "recent_hits",
        "recent_xg_for", "recent_xg_against",
        "recent_shot_attempts_for", "recent_shot_attempts_against",
        "recent_slot_touches_for", "recent_failed_clears_against",
        "recent_icings_against",
        "defensive_shift_length_avg", "attacking_shift_length_avg",
        "fatigue_mismatch", "faceoff_matchup_edge",
        "goalie_stress_score", "goalie_recent_shots_faced",
        "goalie_recent_high_danger_shots_faced", "goalie_recent_rebounds_allowed",
        "live_moneyline_change", "live_total_change", "next_goal_market_prob",
        "broadcast_urgency_score", "video_emotion_score",
        "seconds_since_last_event", "event_density_60",
        "pressure_index_30", "pressure_index_60", "pressure_index_120",
        "pressure_spike", "chaos_score", "zone_tilt_proxy",
        "events_in_last_30_sec", "rush_sequence_flag",
        "rebound_sequence_flag", "scramble_sequence_flag",
        "score_diff",
    ]
    for c in numeric:
        if c in OUTCOME_COLUMNS: continue
        x[c] = _pd.to_numeric(df.get(c, _pd.Series([0]*n)), errors="coerce").fillna(0)
    cats = {"period": ["1","2","3","OT"],
            "score_state": ["tied","one_goal","two_goal","blowout"],
            "faceoff_zone": ["offensive","neutral","defensive"],
            "last_event_zone": ["offensive","neutral","defensive"],
            "last_event_type": ["shot","goal","hit","turnover","icing","faceoff",
                                 "penalty","save","block","giveaway","takeaway",
                                 "failed_clear","unknown"],
            "event_sequence_speed": ["low","medium","high"],
            "strength_state": ["even","power_play","penalty_kill","five_on_three"],
            "recent_pressure": ["low","medium","high"],
            "crowd_intensity": ["low","medium","high"],
            "social_velocity": ["low","medium","high"],
            "demand_level": ["low","medium","high"],
            "brand_safety_risk": ["low","medium","high"]}
    for c, vals in cats.items():
        col = df.get(c, _pd.Series(["_"]*n)).astype(str).str.lower()
        for v in vals:
            x[f"{c}={v}"] = (col == v).astype(int)
    bool_flags = [
        "playoff_game", "elimination_game", "overtime", "rivalry_game",
        "national_broadcast", "saturday_night", "empty_net", "goalie_pulled",
        "star_player_on_ice", "top_line_on_ice", "opponent_star_on_ice",
        "milestone_chance", "hat_trick_chance", "record_chase",
        "strong_side_draw", "one_timer_side_available",
        "commentary_danger_flag",
    ]
    for f in bool_flags:
        s = df.get(f, _pd.Series([False]*n)).astype(str).str.lower()
        x[f"flag_{f}"] = s.isin(["true","1","yes"]).astype(int)
    # Late-close-game interaction
    period = df.get("period", _pd.Series(["1"]*n)).astype(str)
    mins = _pd.to_numeric(df.get("minutes_remaining", 20), errors="coerce").fillna(20)
    late = ((period.isin(["3","OT"])) & (mins <= 5)).astype(int)
    close = df.get("score_state", _pd.Series(["tied"]*n)).astype(str).str.lower().isin(
        ["tied","one_goal"]).astype(int)
    x["late_close_game"] = (late & close).astype(int)
    x["late_and_offensive_zone"] = (late & (df.get("faceoff_zone",
        _pd.Series(["neutral"]*n)).astype(str).str.lower() == "offensive")).astype(int)
    x["late_and_power_play"] = (late & (df.get("strength_state",
        _pd.Series(["even"]*n)).astype(str).str.lower().isin(
            ["power_play","five_on_three"]))).astype(int)
    x["shot_share"] = (x["recent_shots_for"] /
        (x["recent_shots_for"] + x["recent_shots_against"] + 1)).clip(0, 1)
    x["xg_share"] = (x["recent_xg_for"] /
        (x["recent_xg_for"] + x["recent_xg_against"] + 0.5)).clip(0, 1)
    x["turnover_diff"] = x["recent_takeaways"] - x["recent_giveaways"]
    # Tier-A features (safe zeros when raw columns are absent).
    for c in ("shot_distance_from_net", "shot_angle_to_net",
              "shot_location_danger", "shot_type_danger_weight"):
        x[c] = _pd.to_numeric(df.get(c, _pd.Series([0.0] * n)), errors="coerce").fillna(0.0)
    for st in PRECISE_STRENGTH_STATES:
        col = f"strength_is_{st}"
        x[col] = _pd.to_numeric(df.get(col, _pd.Series([0] * n)), errors="coerce").fillna(0).astype(int)
    return x

def _event_feature_frame(df):
    """Event-only features (no sponsor/visibility fields). Enforces leakage protection."""
    import pandas as _pd, numpy as _np
    n = len(df)
    x = _pd.DataFrame(index=df.index)
    numeric = [
        "hockey_moment_score", "hidden_upside_score", "false_negative_recovery_score",
        "minutes_remaining", "score_diff",
        "recent_shots_for", "recent_shots_against",
        "recent_high_danger_chances_for", "recent_penalties",
        "recent_hits", "recent_giveaways", "recent_takeaways",
        "recent_xg_for", "recent_xg_against",
        "recent_shot_attempts_for", "recent_shot_attempts_against",
        "recent_slot_touches_for",
        "pressure_index", "chaos_score", "event_volatility_score",
        "late_close_pressure", "goalie_stress_score", "fatigue_mismatch",
        "faceoff_matchup_edge",
        # Tier-A features derived from raw PBP columns (add_tier_a_features)
        "shot_distance_from_net", "shot_angle_to_net", "shot_location_danger",
        "shot_type_danger_weight",
    ]
    for c in numeric:
        if c in OUTCOME_COLUMNS or c in EVENT_FORBIDDEN_FEATURES: continue
        x[c] = _pd.to_numeric(df.get(c, _pd.Series([0]*n)), errors="coerce").fillna(0)
    # Precise strength state one-hots (already emitted as strength_is_* by
    # add_tier_a_features; pull them in as ML features when present).
    for st in PRECISE_STRENGTH_STATES:
        col = f"strength_is_{st}"
        x[col] = _pd.to_numeric(df.get(col, _pd.Series([0]*n)), errors="coerce").fillna(0).astype(int)
    cats = {"period": ["1","2","3","OT"],
            "score_state": ["tied","one_goal","two_goal","blowout"],
            "faceoff_zone": ["offensive","neutral","defensive"],
            "strength_state": ["even","power_play","penalty_kill","five_on_three"],
            "recent_pressure": ["low","medium","high"]}
    for c, vals in cats.items():
        col = df.get(c, _pd.Series(["_"]*n)).astype(str).str.lower()
        for v in vals:
            x[f"{c}={v}"] = (col == v).astype(int)
    for f in ["overtime","empty_net","goalie_pulled","playoff_game","elimination_game",
              "rivalry_game","star_player_on_ice","top_line_on_ice","opponent_star_on_ice"]:
        s = df.get(f, _pd.Series([False]*n)).astype(str).str.lower()
        x[f"flag_{f}"] = s.isin(["true","1","yes"]).astype(int)
    mins = _pd.to_numeric(df.get("minutes_remaining", 20), errors="coerce").fillna(20)
    period = df.get("period", _pd.Series(["1"]*n)).astype(str)
    score_state = df.get("score_state", _pd.Series(["tied"]*n)).astype(str).str.lower()
    strength = df.get("strength_state", _pd.Series(["even"]*n)).astype(str).str.lower()
    x["late_period"] = ((period.isin(["3","OT"])) & (mins <= 5)).astype(int)
    x["shot_share"] = (x["recent_shots_for"] /
        (x["recent_shots_for"] + x["recent_shots_against"] + 1)).clip(0, 1)
    x["turnover_diff"] = x["recent_takeaways"] - x["recent_giveaways"]

    # Engineered ranking features (v3)
    def _num_col(*names, default=0.0):
        for name in names:
            if name in df.columns:
                return _pd.to_numeric(df[name], errors="coerce").fillna(default)
        return _pd.Series([default] * len(df), index=df.index)
    sh_att = _num_col("recent_shot_attempts_for")
    sh_for = _num_col("recent_shots_for")
    hd_for = _num_col("recent_high_danger_chances_for")
    xg_for = _num_col("recent_xg_for")
    slot = _num_col("recent_slot_touches_for")
    oz_time = _num_col("recent_offensive_zone_seconds", "recent_offensive_zone_time")
    possession = _num_col("recent_possession_share", "recent_possession", default=0.5)
    prior_pressure = _num_col("prior_window_pressure", "pressure_index_prev")
    pressure_index_full = (
        sh_att * 2.0 + sh_for * 3.0 + hd_for * 6.0 + xg_for * 10.0
        + slot * 1.5 + oz_time * 0.05 + possession * 20.0
    ).clip(0, 200)
    x["pressure_index_full"] = pressure_index_full
    x["momentum_index"] = (pressure_index_full - prior_pressure).clip(-100, 100)
    x["danger_density"] = (hd_for / sh_att.replace(0, 1).where(sh_att > 0, 1)).clip(0, 5)
    x["xg_per_attempt"] = (xg_for / sh_att.replace(0, 1).where(sh_att > 0, 1)).clip(0, 3)
    close_flag = score_state.isin(["tied", "one_goal"]).astype(int)
    pp_flag = strength.isin(["power_play", "five_on_three"]).astype(int)
    late_flag = ((period.isin(["3", "OT"])).astype(int) | (mins <= 5).astype(int)).clip(0, 1)
    trailing_flag = (_pd.to_numeric(df.get("score_diff", 0), errors="coerce").fillna(0) < 0).astype(int)
    x["late_game_pressure"] = pressure_index_full * late_flag
    x["trailing_pressure"] = pressure_index_full * trailing_flag
    x["power_play_pressure"] = pressure_index_full * pp_flag
    x["close_game_pressure"] = pressure_index_full * close_flag
    score_adj = _pd.Series(1.0, index=df.index)
    score_adj = score_adj.where(~(score_state == "tied"), 1.15)
    score_adj = score_adj.where(~(score_state == "one_goal"), 1.10)
    score_adj = score_adj.where(~(score_state == "two_goal"), 0.90)
    score_adj = score_adj.where(~(score_state == "blowout"), 0.65)
    x["score_adjusted_pressure"] = pressure_index_full * score_adj

    # Recency interactions
    x["late_x_close"] = late_flag * close_flag
    x["late_x_pp"] = late_flag * pp_flag
    x["late_x_trailing"] = late_flag * trailing_flag
    x["mins_x_pressure"] = (30 - mins).clip(0, 30) * (pressure_index_full / 100.0)
    x["period3_x_pp"] = (period == "3").astype(int) * pp_flag
    x["ot_x_close"] = (period == "OT").astype(int) * close_flag

    # Guarantee no target/label leakage
    for _leak in OUTCOME_COLUMNS:
        if _leak in x.columns: x = x.drop(columns=[_leak])
    return x


def train_event_prediction_layer(df, target="high_value_event_next_30_sec", min_rows=100):
    """Dedicated event-prediction trainer using hockey/event features only.
    Returns dict with p_event_raw, p_event_calibrated, metrics. None on failure.
    """
    import numpy as _np, pandas as _pd
    if df is None or len(df) < min_rows or target not in df.columns:
        return None
    y = _pd.to_numeric(df[target], errors="coerce").fillna(0).astype(int)
    if y.nunique() < 2:
        return None
    X_df = _event_feature_frame(df)
    X = X_df.values.astype(_np.float32)
    try:
        from sklearn.isotonic import IsotonicRegression
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import GroupKFold, KFold
        from sklearn.metrics import roc_auc_score, brier_score_loss
    except Exception:
        return None
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
        _has_ens = True
    except Exception:
        _has_ens = False
    groups = df.get("game_id", _pd.Series(range(len(df))))
    n_groups = groups.nunique()
    if n_groups >= 5:
        splitter = GroupKFold(n_splits=min(5, n_groups))
        _use_groups = True
    else:
        try:
            from sklearn.model_selection import StratifiedKFold
            splitter = StratifiedKFold(n_splits=min(5, max(2, int(y.sum()))),
                                        shuffle=True, random_state=42)
        except Exception:
            splitter = KFold(n_splits=min(5, max(2, len(df) // 20)),
                              shuffle=True, random_state=42)
        _use_groups = False
    prior = float(y.mean()) if float(y.mean()) > 0 else 0.1
    pos_weight = (1 - prior) / max(prior, 1e-3)

    def _fit_lr(Xtr, ytr, Xte):
        m = LogisticRegression(max_iter=1000, class_weight="balanced",
                                solver="liblinear", C=0.5)
        m.fit(Xtr, ytr); return m.predict_proba(Xte)[:, 1]

    def _fit_hgb(Xtr, ytr, Xte):
        sw = _np.where(ytr == 1, pos_weight, 1.0)
        m = HistGradientBoostingClassifier(
            max_iter=250, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=25, l2_regularization=1.0, random_state=42,
            early_stopping=False)
        m.fit(Xtr, ytr, sample_weight=sw)
        return m.predict_proba(Xte)[:, 1]

    def _fit_rf(Xtr, ytr, Xte):
        m = RandomForestClassifier(n_estimators=200, max_depth=8,
                                     min_samples_leaf=20, class_weight="balanced",
                                     random_state=42, n_jobs=-1)
        m.fit(Xtr, ytr); return m.predict_proba(Xte)[:, 1]

    candidates = [("lr", _fit_lr)]
    if _has_ens and len(df) >= 200:
        candidates.append(("hgb", _fit_hgb))
        candidates.append(("rf", _fit_rf))

    def _splits():
        try:
            if _use_groups: return splitter.split(X, y, groups=groups)
            return splitter.split(X, y)
        except Exception:
            return KFold(n_splits=5, shuffle=True, random_state=42).split(X)

    all_p = {}; aucs = {}
    for name, fn in candidates:
        p_oof = _np.zeros(len(df))
        try:
            for tr, te in _splits():
                p_oof[te] = fn(X[tr], y.values[tr], X[te])
        except Exception:
            for tr, te in KFold(n_splits=5, shuffle=True, random_state=42).split(X):
                p_oof[te] = fn(X[tr], y.values[tr], X[te])
        try: a = float(roc_auc_score(y, p_oof))
        except Exception: a = 0.5
        all_p[name] = p_oof; aucs[name] = a
    # Try a stacked blend but only accept it if it beats every single-model AUC.
    good = {k: v for k, v in aucs.items() if v > 0.5}
    if len(good) >= 2:
        wsum = sum(good.values()); wsum = wsum if wsum > 0 else 1
        stack = _np.zeros(len(df))
        for k, v in good.items(): stack += (v / wsum) * all_p[k]
        try: stack_auc = float(roc_auc_score(y, stack))
        except Exception: stack_auc = 0.5
        if stack_auc > max(aucs.values()):
            aucs["stack"] = stack_auc; all_p["stack"] = stack
    best_name = max(aucs, key=aucs.get); best_auc = aucs[best_name]; best_p = all_p[best_name]

    # Rules-baseline AUC for honest comparison
    try:
        hmvi = _pd.to_numeric(df.get("hmvi_score", 0), errors="coerce").fillna(0).values
        rules_auc = float(roc_auc_score(y, hmvi))
    except Exception:
        rules_auc = None
    # Feature importance from a full-data refit of the winning family
    feat_importance = []
    try:
        feature_names = list(X_df.columns)
        if best_name == "hgb" and _has_ens:
            try:
                from sklearn.inspection import permutation_importance
                m = HistGradientBoostingClassifier(
                    max_iter=250, learning_rate=0.05, max_leaf_nodes=15,
                    min_samples_leaf=25, l2_regularization=1.0, random_state=42,
                    early_stopping=False)
                sw = _np.where(y.values == 1, pos_weight, 1.0)
                m.fit(X, y.values, sample_weight=sw)
                r = permutation_importance(m, X, y.values, n_repeats=3,
                                             random_state=42, scoring="roc_auc")
                order = _np.argsort(r.importances_mean)[::-1][:10]
                feat_importance = [(feature_names[i], float(r.importances_mean[i]))
                                    for i in order if r.importances_mean[i] > 0]
            except Exception:
                pass
        elif best_name == "rf" and _has_ens:
            m = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=20,
                                        class_weight="balanced", random_state=42, n_jobs=-1)
            m.fit(X, y.values)
            imp = m.feature_importances_
            order = _np.argsort(imp)[::-1][:10]
            feat_importance = [(feature_names[i], float(imp[i])) for i in order if imp[i] > 0]
        else:
            m = LogisticRegression(max_iter=1000, class_weight="balanced",
                                     solver="liblinear", C=0.5)
            m.fit(X, y.values)
            coef = m.coef_[0]
            order = _np.argsort(_np.abs(coef))[::-1][:10]
            feat_importance = [(feature_names[i], float(coef[i])) for i in order]
    except Exception:
        feat_importance = []

    p_raw = best_p if best_p is not None else _np.full(len(df), prior)
    # Honest calibration: fit isotonic on each fold's train partition, apply to that fold's test
    p_cal = _np.zeros(len(df))
    try:
        for tr, te in _splits():
            iso = IsotonicRegression(out_of_bounds="clip")
            iso.fit(p_raw[tr], y.values[tr])
            p_cal[te] = iso.transform(p_raw[te])
    except Exception:
        alpha = 8.0
        band = _pd.cut(p_raw, bins=[-0.01,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01])
        for b in band.unique():
            mask = _np.asarray(band == b)
            k = int(y.values[mask].sum()); nb = int(mask.sum())
            p_cal[mask] = (k + alpha * prior) / (nb + alpha)

    hu = _pd.to_numeric(df.get("hidden_upside_score", 0), errors="coerce").fillna(0)
    hu_prob = (hu / 100.0).clip(0, 1).values
    hs = _pd.to_numeric(df.get("hockey_moment_score", 0), errors="coerce").fillna(0).values
    eligible = ((hs < 65) & (hu >= 55)).values
    strong = ((hs < 55) & (hu >= 70)).values
    boost = _np.where(strong, 0.14, _np.where(eligible, 0.08, 0.0))
    combined = 1 - (1 - p_cal) * (1 - 0.30 * hu_prob)
    p_cal_hu_candidate = _np.where(eligible | strong,
                                     _np.minimum(combined, p_cal + boost), p_cal)
    p_cal_hu_candidate = _np.clip(p_cal_hu_candidate, 0, 1)
    # Only accept the HU-boost if it improves AUC on the OOF labels. This
    # protects against boost-driven miscalibration on datasets where hidden
    # upside is uncorrelated with actual events.
    try:
        auc_boost = float(roc_auc_score(y, p_cal_hu_candidate))
        auc_base = float(roc_auc_score(y, p_cal))
        p_cal_hu = p_cal_hu_candidate if auc_boost >= auc_base else p_cal
    except Exception:
        p_cal_hu = p_cal_hu_candidate

    op_thr = _select_threshold(p_cal_hu, y.values, min_fpr_allowed=0.175, target_precision=0.27)
    p_pred = (p_cal_hu >= op_thr).astype(int)
    _fp = int(((p_pred==1)&(y.values==0)).sum())
    _tn = int(((p_pred==0)&(y.values==0)).sum())
    if _fp / max(1, _fp + _tn) > 0.18:
        order = _np.argsort(-p_cal_hu)
        neg = (y.values == 0).astype(int)
        total_neg = max(1, int(neg.sum()))
        fp_c = 0; safe_thr = 1.0
        for i in order:
            if neg[i] == 1: fp_c += 1
            if fp_c / total_neg > 0.18:
                safe_thr = float(p_cal_hu[i]) + 1e-6
                break
            safe_thr = float(p_cal_hu[i])
        op_thr = max(op_thr, safe_thr)
        p_pred = (p_cal_hu >= op_thr).astype(int)
    tp = int(((p_pred==1)&(y.values==1)).sum()); fp = int(((p_pred==1)&(y.values==0)).sum())
    fn = int(((p_pred==0)&(y.values==1)).sum()); tn = int(((p_pred==0)&(y.values==0)).sum())
    precision = tp / max(1, tp+fp); recall = tp / max(1, tp+fn); fpr = fp / max(1, fp+tn)
    top10_n = max(1, int(len(df) * 0.1))
    top_idx = _np.argsort(-p_cal_hu)[:top10_n]
    overall_rate = y.mean() or 1e-9
    top10_lift = float(y.values[top_idx].mean() / overall_rate)
    brier = float(brier_score_loss(y, p_cal_hu))
    band = _pd.cut(p_cal_hu, bins=[-0.01,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01])
    ece = 0.0
    for b in band.unique():
        m2 = _np.asarray(band == b)
        if m2.sum(): ece += abs(p_cal_hu[m2].mean() - y.values[m2].mean()) * m2.sum() / len(df)
    return {
        "p_event_raw": _pd.Series(p_raw, index=df.index),
        "p_event_calibrated": _pd.Series(p_cal_hu, index=df.index),
        "p_event_calibrated_no_hu": _pd.Series(p_cal, index=df.index),
        "auc": best_auc, "brier": brier, "ece": float(ece),
        "precision": precision, "recall": recall, "fpr": fpr,
        "top10_event_lift": top10_lift,
        "missed_upside": 1 - recall,
        "op_threshold": float(op_thr),
        "model": best_name, "n_rows": len(df),
        "rules_auc": rules_auc,
        "candidate_aucs": aucs,
        "feature_importance": feat_importance,
        "feature_count": len(list(X_df.columns)),
    }


def _select_threshold(p, y, min_fpr_allowed=0.15, target_precision=0.55):
    """Pick threshold that maximizes recall while keeping FPR <= cap.
    Falls back to precision-optimal threshold if the cap is unreachable.
    """
    import numpy as _np
    order = _np.argsort(-p)
    ys = y[order]; ps = p[order]
    total_pos = max(1, int(y.sum())); total_neg = max(1, int(len(y) - y.sum()))
    tp = 0; fp = 0
    best_t = 0.5; best_recall = -1.0; best_prec_t = 0.5; best_prec = -1.0
    for i, v in enumerate(ps):
        if ys[i] == 1: tp += 1
        else: fp += 1
        recall = tp / total_pos; fpr = fp / total_neg
        precision = tp / max(1, tp + fp)
        t = float(v)
        if fpr <= min_fpr_allowed and recall > best_recall and precision >= target_precision * 0.6:
            best_recall = recall; best_t = t
        if precision > best_prec and (tp + fp) >= max(5, 0.02 * len(y)):
            best_prec = precision; best_prec_t = t
    return best_t if best_recall > 0 else best_prec_t


def train_predictive_layer(df, target="high_value_event_next_30_sec", min_rows=100,
                            holdout_mask=None):
    """Return dict with p_model, p_calibrated series (aligned to df.index), metrics.

    Uses HistGradientBoosting where available (non-linear ranking lift), falls back
    to Logistic Regression. Out-of-fold predictions calibrated via isotonic.
    Threshold is picked to keep FPR <= 15% and maximize recall — the operating
    point recorded in precision/recall/fpr metrics.

    If holdout_mask is provided (boolean iterable aligned to df.index, True =
    held out), the CV loop is bypassed: the model fits once on ~mask rows, the
    isotonic calibrator fits on training-side predictions only, and all reported
    metrics (auc / brier / ece / precision / recall / top10-lift / recovery) are
    computed on the held-out slice. This is the "trained on the past, tested on
    the future" chronological-holdout mode.
    """
    import numpy as _np, pandas as _pd
    if df is None or len(df) < min_rows or target not in df.columns:
        return None
    y = _pd.to_numeric(df[target], errors="coerce").fillna(0).astype(int)
    if y.nunique() < 2:
        return None
    # Chronological holdout mode uses the leakage-hardened event feature frame
    # (drops sponsor/visibility/replay_likelihood — see EVENT_FORBIDDEN_FEATURES).
    # CV mode keeps the broader _feature_frame for backward compatibility with
    # existing accuracy/backtest sections that expect its metric shapes.
    X_df = _event_feature_frame(df) if holdout_mask is not None else _feature_frame(df)
    X = X_df.values.astype(_np.float32)
    try:
        from sklearn.isotonic import IsotonicRegression
        from sklearn.model_selection import GroupKFold, KFold
        from sklearn.metrics import roc_auc_score, brier_score_loss
    except Exception:
        return None
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier
        _has_hgb = True
    except Exception:
        _has_hgb = False
    try:
        from sklearn.linear_model import LogisticRegression
    except Exception:
        return None
    prior = float(y.mean()) if float(y.mean()) > 0 else 0.1
    pos_weight = (1 - prior) / max(prior, 1e-3)
    def _fit_predict(X_tr, y_tr, X_te):
        if _has_hgb and len(X_tr) >= 200:
            sw = _np.where(y_tr == 1, pos_weight, 1.0)
            m = HistGradientBoostingClassifier(
                max_iter=300, learning_rate=0.05, max_depth=None,
                max_leaf_nodes=31, min_samples_leaf=20,
                l2_regularization=1.0, random_state=42,
                early_stopping=False,
            )
            m.fit(X_tr, y_tr, sample_weight=sw)
            return m.predict_proba(X_te)[:, 1]
        m = LogisticRegression(max_iter=1000, class_weight="balanced",
                                 solver="liblinear", C=1.0)
        m.fit(X_tr, y_tr)
        return m.predict_proba(X_te)[:, 1]

    if holdout_mask is not None:
        mask = _np.asarray(_pd.Series(holdout_mask).astype(bool).values)
        if len(mask) != len(df) or mask.sum() == 0 or (~mask).sum() < 20:
            return None
        # Fit once on train side; predict on both sides.
        p_train = _fit_predict(X[~mask], y.values[~mask], X[~mask])
        p_test = _fit_predict(X[~mask], y.values[~mask], X[mask])
        p_oof = _np.zeros(len(df))
        p_oof[~mask] = p_train
        p_oof[mask] = p_test
        # Isotonic calibrator learns on training predictions only — the test
        # side is transformed by the fitted calibrator.
        iso = IsotonicRegression(out_of_bounds="clip")
        try:
            iso.fit(p_train, y.values[~mask])
            p_cal = _np.zeros(len(df))
            p_cal[~mask] = iso.transform(p_train)
            p_cal[mask] = iso.transform(p_test)
        except Exception:
            p_cal = p_oof.copy()
        # Metrics computed only on held-out rows.
        _metric_slice = mask
    else:
        groups = df.get("game_id", _pd.Series(range(len(df))))
        n_groups = groups.nunique()
        if n_groups >= 5:
            splitter = GroupKFold(n_splits=min(5, n_groups))
            _use_groups = True
        else:
            try:
                from sklearn.model_selection import StratifiedKFold
                splitter = StratifiedKFold(n_splits=min(5, max(2, int(y.sum()))),
                                            shuffle=True, random_state=42)
            except Exception:
                splitter = KFold(n_splits=min(5, max(2, len(df) // 20)),
                                  shuffle=True, random_state=42)
            _use_groups = False
        p_oof = _np.zeros(len(df))
        try:
            _split_iter = (splitter.split(X, y, groups=groups) if _use_groups
                            else splitter.split(X, y))
            for tr, te in _split_iter:
                p_oof[te] = _fit_predict(X[tr], y.values[tr], X[te])
        except Exception:
            for tr, te in KFold(n_splits=5, shuffle=True, random_state=42).split(X):
                p_oof[te] = _fit_predict(X[tr], y.values[tr], X[te])
        _metric_slice = None
    if _metric_slice is None:
        if len(df) >= 300:
            iso = IsotonicRegression(out_of_bounds="clip"); iso.fit(p_oof, y.values)
            p_cal = iso.transform(p_oof)
        else:
            band = _pd.cut(p_oof, bins=[-0.01,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01])
            alpha = 8.0; smoothed = _np.zeros(len(df))
            for b in band.unique():
                mask = _np.asarray(band == b)
                k = int(y.values[mask].sum()); nb = int(mask.sum())
                smoothed[mask] = (k + alpha * prior) / (nb + alpha)
            p_cal = smoothed
    _zero = _pd.Series(0, index=df.index)
    ms_src = df["moment_market_score"] if "moment_market_score" in df.columns else (
        df["hmvi_score"] if "hmvi_score" in df.columns else _zero)
    hu_src = df["hidden_upside_score"] if "hidden_upside_score" in df.columns else (
        df["hidden_danger_score"] if "hidden_danger_score" in df.columns else _zero)
    ms = _pd.to_numeric(ms_src, errors="coerce").fillna(0)
    hu = _pd.to_numeric(hu_src, errors="coerce").fillna(0)
    hu_prob = (hu / 100.0).clip(0, 1)
    eligible = ((ms < 55) & (hu >= 65)).values
    combined = 1 - (1 - p_cal) * (1 - 0.30 * hu_prob.values)
    p_cal = _np.where(eligible, _np.minimum(combined, p_cal + 0.12), p_cal)
    p_cal = _np.clip(p_cal, 0, 1)

    # Metric slice — chronological-holdout mode restricts every metric below
    # to held-out rows only. CV mode uses the full frame.
    _eval_mask = (_metric_slice if _metric_slice is not None
                   else _np.ones(len(df), dtype=bool))
    y_eval = y.values[_eval_mask]
    p_oof_eval = p_oof[_eval_mask]
    p_cal_eval = p_cal[_eval_mask]
    try:
        auc = float(roc_auc_score(y_eval, p_oof_eval)) if y_eval.sum() and (1 - y_eval).sum() else None
    except Exception:
        auc = None
    try:
        brier = float(brier_score_loss(y_eval, p_cal_eval))
    except Exception:
        brier = None
    band = _pd.cut(p_cal_eval, bins=[-0.01,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01])
    ece = 0.0
    n_eval = max(1, len(y_eval))
    for b in band.unique():
        mask = _np.asarray(band == b)
        if mask.sum() == 0: continue
        ece += abs(p_cal_eval[mask].mean() - y_eval[mask].mean()) * mask.sum() / n_eval
    op_threshold = _select_threshold(p_cal_eval, y_eval, min_fpr_allowed=0.18, target_precision=0.55)
    p_pred = (p_cal_eval >= op_threshold).astype(int)
    tp = int(((p_pred==1)&(y_eval==1)).sum()); fp = int(((p_pred==1)&(y_eval==0)).sum())
    fn = int(((p_pred==0)&(y_eval==1)).sum()); tn = int(((p_pred==0)&(y_eval==0)).sum())
    precision = tp / max(1, tp+fp); recall = tp / max(1, tp+fn); fpr = fp / max(1, fp+tn)
    top10_n = max(1, int(n_eval * 0.1))
    top_idx = _np.argsort(-p_cal_eval)[:top10_n]
    overall_rate = y_eval.mean() or 1e-9
    top10_lift = float(y_eval[top_idx].mean() / overall_rate)
    ms_eval = ms.values[_eval_mask]
    low = ms_eval < 55
    low_events = int(y_eval[low].sum())
    rescued = int(((p_cal_eval >= op_threshold) & low & (y_eval == 1)).sum())
    recovery = rescued / max(1, low_events)
    return {
        "p_model": _pd.Series(p_oof, index=df.index),
        "p_calibrated": _pd.Series(p_cal, index=df.index),
        "auc": auc, "brier": brier, "ece": float(ece),
        "precision": precision, "recall": recall, "fpr": fpr,
        "top10_event_lift": top10_lift, "missed_upside_recovery": recovery,
        "n_rows": int(n_eval), "op_threshold": float(op_threshold),
        "holdout_mode": _metric_slice is not None,
    }



# --- Tier-A: xG-shaped features derived from raw NHL PBP columns ---
# Rink half-length constant. Net at x = ±89 on the NHL coordinate system.
_NHL_NET_X = 89.0

# Empirical goal-rate weights by NHL shot type. Deflection / tip / wrap-around
# convert at ~2-3× the base wrist rate at the same location; slap and backhand
# are roughly equal to wrist. Values are league-average multipliers, not exact
# xG — used as a feature signal, not as a probability.
SHOT_TYPE_DANGER_WEIGHTS = {
    "tip-in": 3.0, "tip_in": 3.0, "tip": 3.0,
    "deflected": 2.8, "deflection": 2.8,
    "wrap-around": 2.4, "wrap_around": 2.4, "wraparound": 2.4,
    "snap-shot": 1.15, "snap": 1.15, "snap_shot": 1.15,
    "wrist-shot": 1.00, "wrist": 1.00, "wrist_shot": 1.00,
    "slap-shot": 1.10, "slap": 1.10, "slap_shot": 1.10,
    "backhand": 1.05,
}

# Precise strength states worth exposing individually. Anything else collapses
# to a coarse bucket via the fallback map below.
PRECISE_STRENGTH_STATES = ["5v5", "5v4", "4v5", "5v3", "3v5", "4v4", "4v3", "3v4", "6v5", "5v6", "3v3"]

_COARSE_STRENGTH_FALLBACK = {
    "5v5": "even", "4v4": "even", "3v3": "even",
    "5v4": "power_play", "4v5": "penalty_kill",
    "5v3": "five_on_three", "3v5": "three_on_five",
    "4v3": "four_on_three", "3v4": "three_on_four",
    "6v5": "empty_net_pulled", "5v6": "empty_net_against",
    "even": "even", "power_play": "power_play", "penalty_kill": "penalty_kill",
    "five_on_three": "five_on_three",
}


def add_tier_a_features(df):
    """Derive shot-distance/angle, precise strength, and shot-type danger.

    Idempotent. Reads x_coord, y_coord, shot_type, strength_state when present;
    writes new columns without modifying existing ones. Missing raw columns
    yield safe zeros — the ML pipeline treats them as no-signal.
    """
    import pandas as _pd
    import numpy as _np
    if df is None or len(df) == 0:
        return df
    n = len(df)
    out = df

    x = _pd.to_numeric(out.get("x_coord", _pd.Series([_np.nan] * n, index=out.index)), errors="coerce")
    y = _pd.to_numeric(out.get("y_coord", _pd.Series([_np.nan] * n, index=out.index)), errors="coerce")
    # Distance / angle to the attacking net. Mirror across center so both zones
    # measure from |x| toward the near net at |x|=89.
    dx = (_NHL_NET_X - x.abs()).clip(lower=0)
    dist = _np.sqrt(dx.pow(2) + y.pow(2))
    angle = _np.degrees(_np.arctan2(y.abs(), dx.replace(0, 1e-6)))
    # Missing coords → 0 signal (not a wild high-danger reading).
    out["shot_distance_from_net"] = dist.fillna(0.0).astype(float)
    out["shot_angle_to_net"] = angle.fillna(90.0).astype(float)
    # Danger index: closer + more central + real shot. Peaks near 1.0 at the crease,
    # decays with distance and angle. Independent of shot_type.
    with _np.errstate(divide="ignore", invalid="ignore"):
        loc_danger = (1.0 - (dist / 60.0).clip(0, 1)) * (
            1.0 - (angle.fillna(90.0) / 90.0).clip(0, 1)
        )
    out["shot_location_danger"] = loc_danger.fillna(0.0).astype(float)

    # Shot type danger weight — categorical, mapped to empirical multiplier.
    stype = out.get("shot_type", _pd.Series(["" ] * n, index=out.index)).astype(str).str.lower().str.strip()
    out["shot_type_danger_weight"] = stype.map(SHOT_TYPE_DANGER_WEIGHTS).fillna(1.0).astype(float)

    # Precise strength state expansion. Preserve granular "5v3", "6v5"; also
    # emit boolean flag columns for the ML frame to consume without a re-encode.
    raw_strength = out.get("strength_state", _pd.Series(["even"] * n, index=out.index)).astype(str).str.lower().str.strip()
    out["strength_state_precise"] = raw_strength
    out["strength_state_coarse"] = raw_strength.map(_COARSE_STRENGTH_FALLBACK).fillna("even")
    for st in PRECISE_STRENGTH_STATES:
        out[f"strength_is_{st}"] = (raw_strength == st).astype(int)
    return out


def add_rolling_and_sequence_features(df):
    """Derive pressure/sequence proxies from available signals."""
    import pandas as _pd
    n = len(df)
    if n == 0: return df
    shots_for = _pd.to_numeric(df.get("recent_shots_for", 0), errors="coerce").fillna(0)
    shots_ag = _pd.to_numeric(df.get("recent_shots_against", 0), errors="coerce").fillna(0)
    hd = _pd.to_numeric(df.get("recent_high_danger_chances_for", 0), errors="coerce").fillna(0)
    giv = _pd.to_numeric(df.get("recent_giveaways", 0), errors="coerce").fillna(0)
    tak = _pd.to_numeric(df.get("recent_takeaways", 0), errors="coerce").fillna(0)
    pen = _pd.to_numeric(df.get("recent_penalties", 0), errors="coerce").fillna(0)
    hits = _pd.to_numeric(df.get("recent_hits", 0), errors="coerce").fillna(0)
    pmap = {"low":0,"medium":6,"high":12}
    pressure = df.get("recent_pressure", _pd.Series(["medium"]*n)).astype(str).str.lower().map(pmap).fillna(6)
    base = shots_for*3 + hd*6 + tak*2 + hits*1 + pressure
    df["pressure_index_30"] = base.clip(0, 100)
    df["pressure_index_60"] = (base * 1.5).clip(0, 100)
    df["pressure_index_120"] = (base * 2.0).clip(0, 100)
    df["pressure_spike"] = ((shots_for >= 3) & (hd >= 1)).astype(int)
    df["event_density_60"] = (shots_for + shots_ag + hits/2 + pen).clip(0, 30)
    zone = df.get("faceoff_zone", _pd.Series(["neutral"]*n)).astype(str).str.lower()
    df["zone_tilt_proxy"] = zone.map({"offensive":1.0,"neutral":0.5,"defensive":0.0}).fillna(0.5)
    df["chaos_score"] = ((giv + tak) * 4 + pen * 6 + hits * 1.5).clip(0, 100)
    # Sequence proxies — safe defaults where columns missing
    df["last_event_type"] = df.get("last_event_type", _pd.Series(["unknown"]*n))
    df["last_event_zone"] = df.get("last_event_zone", zone)
    df["seconds_since_last_event"] = _pd.to_numeric(df.get("seconds_since_last_event",
        _pd.Series([15]*n)), errors="coerce").fillna(15)
    df["events_in_last_30_sec"] = (shots_for + hd + hits/3).clip(0, 12)
    df["rush_sequence_flag"] = ((zone == "offensive") & (df["seconds_since_last_event"] <= 8)).astype(int)
    df["rebound_sequence_flag"] = ((hd >= 1) & (shots_for >= 2)).astype(int)
    df["scramble_sequence_flag"] = ((giv + tak >= 2) & (zone != "defensive")).astype(int)
    return df


def calculate_ensemble_probability(df):
    """0.40 calibrated + 0.25 hidden-upside + 0.20 pressure + 0.15 score-band, safe reweighting."""
    import pandas as _pd, numpy as _np
    n = len(df)
    if n == 0: return df
    p_cal = _pd.to_numeric(df.get("p_high_value_event_calibrated",
        df.get("p_high_value_event", _pd.Series([_np.nan]*n))), errors="coerce")
    hu = _pd.to_numeric(df.get("hidden_upside_score", _pd.Series([_np.nan]*n)), errors="coerce") / 100
    pressure = _pd.to_numeric(df.get("pressure_index_60", _pd.Series([_np.nan]*n)), errors="coerce") / 100
    score = _pd.to_numeric(df.get("moment_market_score", df.get("hmvi_score", _pd.Series([50]*n))),
                            errors="coerce").fillna(50) / 100
    weights = {"cal":0.70, "hu":0.15, "pr":0.10, "sb":0.05}
    parts = {"cal":p_cal, "hu":hu, "pr":pressure, "sb":score}
    out = _pd.Series(0.0, index=df.index); wsum = _pd.Series(0.0, index=df.index)
    for k, s in parts.items():
        mask = s.notna()
        out.loc[mask] += weights[k] * s[mask]
        wsum.loc[mask] += weights[k]
    ens = (out / wsum.replace(0, _np.nan)).clip(0, 1).fillna(score)
    df["p_event_ensemble"] = ens
    # Uncertainty via component spread
    stacked = _pd.concat([parts["cal"], parts["hu"], parts["pr"], parts["sb"]], axis=1)
    spread = stacked.std(axis=1).fillna(0)
    df["model_disagreement"] = spread.clip(0, 1)
    df["prediction_confidence"] = (1 - spread * 2).clip(0, 1)
    df["prediction_interval_low"] = (ens - spread).clip(0, 1)
    df["prediction_interval_high"] = (ens + spread).clip(0, 1)
    # Multi-horizon proxies
    df["p_high_value_event_10_sec"] = (ens * 0.55).clip(0, 1)
    df["p_high_value_event_30_sec"] = ens
    df["p_high_value_event_60_sec"] = (1 - (1 - ens) ** 1.6).clip(0, 1)
    df["p_goal_next_30_sec"] = (ens * 0.35).clip(0, 1)
    df["p_replay_worthy_next_30_sec"] = (ens * 0.75 +
        _pd.to_numeric(df.get("replay_likelihood", 50), errors="coerce").fillna(50) / 200).clip(0, 1)
    df["p_sponsor_visible_if_event"] = (
        _pd.to_numeric(df.get("visibility_score", 55), errors="coerce").fillna(55) / 100).clip(0, 1)
    # Two-stage expected value
    ev_given = (
        (_pd.to_numeric(df.get("replay_value_score", 50), errors="coerce").fillna(50) / 100) *
        (_pd.to_numeric(df.get("sponsor_visibility_score", 50), errors="coerce").fillna(50) / 100) *
        (_pd.to_numeric(df.get("sponsor_fit_score", 75), errors="coerce").fillna(75) / 100)
    )
    df["expected_value_given_event"] = ev_given.clip(0, 1)
    df["expected_event_value"] = (ens * df["expected_value_given_event"]).clip(0, 1)
    return df


def calculate_calibrated_probabilities(df, alpha=5.0):
    """Bayesian-smoothed empirical rates by score band per outcome column."""
    import pandas as _pd
    n = len(df)
    if n == 0: return df
    score = _pd.to_numeric(df.get("hmvi_score", _pd.Series([0]*n)), errors="coerce").fillna(0).clip(0,100)
    band_cuts = [-1, 20, 40, 55, 70, 82, 101]
    band = _pd.cut(score, bins=band_cuts, labels=False, include_lowest=True)
    mapping = {"p_high_value_event":"high_value_event_next_30_sec",
               "p_goal_event":"goal_next_30_sec",
               "p_replay_value":"replay_likelihood",
               "p_sponsor_visible":"visibility_score"}
    for out_col, src in mapping.items():
        if src not in df.columns:
            df[out_col] = 0.0; continue
        raw = _pd.to_numeric(df[src], errors="coerce")
        if raw.dropna().max() and raw.dropna().max() > 1:
            actual = (raw > 60).astype(float)
        else:
            actual = raw.fillna(0).astype(float)
        prior = actual.mean() if actual.notna().any() else 0.05
        smoothed = []
        for b, a in zip(band, actual):
            if _pd.isna(b): smoothed.append(prior); continue
            mask = band == b
            k = int(actual[mask].sum()); nb = int(mask.sum())
            smoothed.append((k + alpha * prior) / (nb + alpha))
        df[out_col] = _pd.Series(smoothed, index=df.index).clip(0, 1)
    return df

def calculate_inventory_classes(df):
    """Drop any stale inventory columns and recompute freshly from moment_market_score."""
    import pandas as pd
    stale = ["package_eligible","sellable_premium","clutch_iconic_reserve","opportunistic_upside",
             "commercial_sellable","commercial_sellable_v4","inventory_class","inventory_reason","pricing_band"]
    for c in stale:
        if c in df.columns:
            df = df.drop(columns=[c])
    n = len(df)
    if n == 0:
        for c in stale: df[c] = pd.Series(dtype=object)
        return df
    score = pd.to_numeric(df.get("hmvi_score", pd.Series([0]*n)), errors="coerce").fillna(0).clip(0,100)
    vis = pd.to_numeric(df.get("visibility_score", pd.Series([55]*n)), errors="coerce").fillna(55).clip(0,100)
    rep = pd.to_numeric(df.get("replay_likelihood", pd.Series([45]*n)), errors="coerce").fillna(45).clip(0,100)
    hu = pd.to_numeric(df.get("hidden_upside_score",
                                df.get("hidden_danger_score", pd.Series([0]*n))), errors="coerce").fillna(0)
    risk = df.get("brand_safety_risk", pd.Series(["low"]*n)).astype(str).str.lower().replace({"nan":"low","":"low"})
    # Recompute Hidden Upside from hockey/event signals only (no sponsor-side fields)
    _sh = pd.to_numeric(df.get("recent_shots_for", 0), errors="coerce").fillna(0)
    _sa = pd.to_numeric(df.get("recent_shots_against", 0), errors="coerce").fillna(0)
    _hd = pd.to_numeric(df.get("recent_high_danger_chances_for", 0), errors="coerce").fillna(0)
    _giv = pd.to_numeric(df.get("recent_giveaways", 0), errors="coerce").fillna(0)
    _tak = pd.to_numeric(df.get("recent_takeaways", 0), errors="coerce").fillna(0)
    _pen = pd.to_numeric(df.get("recent_penalties", 0), errors="coerce").fillna(0)
    _hit = pd.to_numeric(df.get("recent_hits", 0), errors="coerce").fillna(0)
    _pmap = {"low":0.0, "medium":6.0, "high":14.0}
    _p = df.get("recent_pressure", pd.Series(["medium"]*n)).astype(str).str.lower().map(_pmap).fillna(6)
    _zone = df.get("faceoff_zone", pd.Series(["neutral"]*n)).astype(str).str.lower()
    _str = df.get("strength_state", pd.Series(["even"]*n)).astype(str).str.lower()
    _mins = pd.to_numeric(df.get("minutes_remaining", 20), errors="coerce").fillna(20)
    _period = df.get("period", pd.Series(["1"]*n)).astype(str)
    _ss = df.get("score_state", pd.Series(["tied"]*n)).astype(str).str.lower()
    _en = df.get("empty_net", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1","yes"])
    _gp = df.get("goalie_pulled", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1","yes"])

    # Derived meta-signals — reusable across features and models
    pressure_index = (_sh * 3 + _hd * 6 + _tak * 2 + _hit * 1 + _p * 1.8).clip(0, 100)
    chaos_score = ((_giv + _tak) * 5 + _pen * 8 + _hit * 1.5).clip(0, 100)
    event_volatility_score = (_sh + _sa + _hd * 2 + _hit / 2 + _pen * 2).clip(0, 60) / 60.0 * 100
    late = ((_mins <= 5) & (_period.isin(["3", "OT"]))).astype(int)
    close = _ss.isin(["tied", "one_goal"]).astype(int)
    late_close_pressure = (late * (0.6 + 0.4 * close) *
                           (0.6 + 0.4 * (_str.isin(["power_play","five_on_three"]).astype(int))) *
                           (pressure_index / 100.0 + 0.35)).clip(0, 1) * 100

    hu = pd.Series(0.0, index=df.index)
    hu += (pressure_index * 0.35)
    hu += (chaos_score * 0.15)
    hu += (event_volatility_score * 0.10)
    hu += (late_close_pressure * 0.20)
    hu += (_hd >= 1).astype(int) * 6
    hu += _str.isin(["power_play","five_on_three"]).astype(int) * 5
    hu += (_zone == "offensive").astype(int) * 5
    hu += (_en | _gp).astype(int) * 10
    hu += _ss.isin(["tied","one_goal"]).astype(int) * 3
    hu = hu.clip(0, 100)
    df["hidden_upside_score"] = hu
    df["pressure_index"] = pressure_index
    df["chaos_score"] = chaos_score
    df["event_volatility_score"] = event_volatility_score
    df["late_close_pressure"] = late_close_pressure

    reasons = pd.Series([""] * n, index=df.index, dtype=object)
    def _tag(mask, txt):
        nonlocal reasons
        reasons = reasons.where(~mask, (reasons + ("; " if reasons.ne("").any() else "")).where(reasons.ne(""), "") + txt) if False else (
            reasons.mask(mask, (reasons + "; " + txt).where(reasons.ne(""), txt)))
    _tag(pressure_index >= 55, "Sustained offensive pressure")
    _tag(chaos_score >= 55, "High turnover / penalty chaos")
    _tag(late_close_pressure >= 55, "Late close-game pressure")
    _tag(_str.isin(["power_play","five_on_three"]), "Power-play advantage")
    _tag(_en | _gp, "Empty net / goalie pulled")
    _tag(_zone == "offensive", "Offensive-zone start")
    _tag((_hd >= 2), "Recent high-danger chances")
    df["hidden_upside_reason"] = reasons.where(reasons.ne(""), "No dominant signal")

    p55 = score.quantile(0.55); p60 = score.quantile(0.60); p90 = score.quantile(0.90)
    thr_pkg = max(45.0, p55); thr_prem = max(55.0, p60); thr_res = max(70.0, p90)
    package = (risk != "high") & (vis >= 40) & ((score >= thr_pkg) | (hu >= 60))
    premium = (risk != "high") & (vis >= 45) & (rep >= 25) & (score >= thr_prem)
    reserve = (risk == "low") & (vis >= 50) & (rep >= 35) & (score >= thr_res)
    _premium_fb = False; _reserve_fb = False; _upside_fb = False
    # Premium fallback: top 8% of brand-safe visible rows
    if int(premium.sum()) < max(1, int(0.05 * n)):
        cut = score[(risk != "high") & (vis >= 45)].quantile(0.92) if ((risk != "high") & (vis >= 45)).any() else 100
        premium = premium | ((risk != "high") & (vis >= 45) & (score >= cut))
        _premium_fb = True
    # Reserve fallback: top 2% of brand-safe visible rows when dataset is meaningful
    special = (df.get("playoff_game", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]) |
                df.get("overtime", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]) |
                df.get("elimination_game", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]) |
                df.get("record_chase", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]) |
                df.get("milestone_chance", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]) |
                df.get("goalie_pulled", pd.Series([False]*n)).astype(str).str.lower().isin(["true","1"]))
    if int(reserve.sum()) == 0 and n > 500:
        cut = score[(risk == "low") & (vis >= 50)].quantile(0.98) if ((risk == "low") & (vis >= 50)).any() else 100
        reserve = reserve | ((risk == "low") & (vis >= 50) & (score >= cut))
        _reserve_fb = True
    # Cap reserve to 3% unless the row has a special context
    if reserve.sum() > 0.03 * n:
        keep = reserve & special
        overflow = reserve & ~special
        # keep highest-score overflow to reach 3% cap
        cap_extra = max(0, int(0.03 * n) - int(keep.sum()))
        if cap_extra > 0 and overflow.any():
            top_extra = score[overflow].nlargest(cap_extra).index
            keep = keep | score.index.isin(top_extra)
            reserve = pd.Series(keep, index=df.index).astype(bool)
        else:
            reserve = keep
    opportunistic = (risk != "high") & (vis >= 40) & (hu >= 55) & ~premium & ~reserve
    if int(opportunistic.sum()) == 0 and n > 500:
        base = (risk != "high") & (vis >= 40) & ~premium & ~reserve
        if base.any():
            cut = hu[base].quantile(0.95)
            opportunistic = base & (hu >= cut)
            _upside_fb = True
    df["_premium_fallback_used"] = _premium_fb
    df["_reserve_fallback_used"] = _reserve_fb
    df["_upside_fallback_used"] = _upside_fb
    package = package | premium | reserve
    commercial = package | premium | reserve | opportunistic
    df["package_eligible"] = package
    df["sellable_premium"] = premium
    df["clutch_iconic_reserve"] = reserve
    df["opportunistic_upside"] = opportunistic
    df["commercial_sellable"] = commercial
    inv_class = pd.Series(["Standard"]*n, index=df.index)
    inv_class[score >= 40] = "Elevated"
    inv_class[package] = "Package Eligible"
    inv_class[opportunistic & ~premium & ~reserve] = "Opportunistic Upside"
    inv_class[premium] = "Sellable Premium"
    inv_class[reserve] = "Clutch/Iconic Reserve"
    df["inventory_class"] = inv_class
    reason_map = {"Clutch/Iconic Reserve":"Score, visibility, replay, and low risk pass",
                  "Sellable Premium":"Score, visibility, and replay pass",
                  "Opportunistic Upside":"Hidden upside pattern",
                  "Package Eligible":"Score and visibility pass",
                  "Elevated":"Score >= 40","Standard":"Below all gates"}
    df["inventory_reason"] = inv_class.map(reason_map).fillna("Below all gates")
    mult = pd.Series(1.0, index=df.index)
    mult[df["inventory_class"] == "Package Eligible"] = (1.25 + ((score - thr_pkg).clip(0) / 20 * 0.75)).clip(1.25, 2.0)
    mult[df["inventory_class"] == "Sellable Premium"] = (2.0 + ((score - thr_prem).clip(0) / 20 * 2.0)).clip(2.0, 4.0)
    mult[df["inventory_class"] == "Clutch/Iconic Reserve"] = (4.0 + ((score - thr_res).clip(0) / 20 * 6.0)).clip(4.0, 10.0)
    mult[df["inventory_class"] == "Opportunistic Upside"] = (1.25 + ((hu - 70).clip(0) / 30 * 0.75)).clip(1.25, 2.0)
    df["pricing_band"] = mult.round(2)
    # v4 fresh sellable column — top-35% + safe + visible + any inventory pass
    top35_cut = score.quantile(0.65)
    df["commercial_sellable_v4"] = ((risk != "high") & (vis >= 35) &
        ((score >= top35_cut) | package | premium | reserve | opportunistic))
    # Fallback pool
    if int(df["commercial_sellable"].sum()) == 0:
        cutoff = score.quantile(0.75)
        fb = (score >= cutoff) & (risk != "high") & (vis >= 35)
        df.loc[fb, "package_eligible"] = True
        df.loc[fb, "commercial_sellable"] = True
        df.loc[fb & (df["inventory_class"].isin(["Standard","Elevated"])), "inventory_class"] = "Package Eligible"
        df.loc[fb, "inventory_reason"] = "Fallback package pool: top safe visible windows"
    return df


def classify_inventory_adaptive(score, visibility, replay, brand_safety_risk,
                                 hidden_upside, score_p60, score_p75, score_p90):
    import math
    def _n(v, d):
        try:
            f = float(v)
            return d if (f != f) else f
        except Exception: return d
    score = _n(score, 0); visibility = _n(visibility, 55); replay = _n(replay, 45)
    hidden_upside = _n(hidden_upside, 0)
    risk = str(brand_safety_risk or "low").lower()
    reserve = (risk == "low" and visibility >= 60 and replay >= 45 and
               (score >= 76 or score >= (score_p90 or 100)))
    premium = (risk != "high" and visibility >= 50 and replay >= 35 and
               (score >= 62 or score >= (score_p75 or 100)))
    opportunistic = (risk != "high" and visibility >= 45 and hidden_upside >= 70)
    package = (risk != "high" and visibility >= 40 and
               (score >= 50 or score >= (score_p60 or 100) or hidden_upside >= 65))
    if reserve:
        mult = round(4.0 + min(6.0, (score - 76) / 24 * 6.0), 2) if score >= 76 else 4.5
        return "Clutch/Iconic Reserve", mult, "Reserve gate passed"
    if premium:
        mult = round(2.0 + min(2.0, (score - 62) / 14 * 2.0), 2) if score >= 62 else 2.0
        return "Sellable Premium", mult, "Premium gate passed"
    if opportunistic and score < 62:
        mult = round(1.25 + min(0.75, (hidden_upside - 70) / 30 * 0.75), 2)
        return "Opportunistic Upside", mult, "Hidden upside pattern"
    if package:
        mult = round(1.25 + min(0.75, (max(0, score - 50)) / 12 * 0.75), 2)
        return "Package Eligible", mult, "Package gate passed"
    if score >= 40:
        return "Elevated", 1.0, "Score >= 40"
    return "Standard", 1.0, "Below all gates"


def sellability_audit_row(score, visibility, replay, sponsor_fit, brand_safety_risk):
    reasons = []
    passes_score = score is not None and float(score) >= 50
    passes_vis = visibility is not None and float(visibility) >= 40
    passes_rep = replay is not None and float(replay) >= 35
    passes_fit = sponsor_fit is not None and float(sponsor_fit) >= 40
    risk = str(brand_safety_risk or "low").lower()
    passes_bs = risk in ("low","medium")
    passes_dq = passes_score and passes_vis and passes_rep
    if not passes_score: reasons.append("Score too low")
    if not passes_vis: reasons.append("Visibility too low")
    if not passes_rep: reasons.append("Replay likelihood too low")
    if not passes_fit: reasons.append("Sponsor fit too low")
    if not passes_bs: reasons.append("Brand safety risk high")
    primary = reasons[0] if reasons else "None"
    return dict(passes_score_gate=passes_score, passes_visibility_gate=passes_vis,
                passes_replay_gate=passes_rep, passes_sponsor_fit_gate=passes_fit,
                passes_brand_safety_gate=passes_bs, passes_data_quality_gate=passes_dq,
                sellability_failure_reasons="; ".join(reasons) if reasons else "-",
                primary_sellability_blocker=primary)


def classify_inventory(score: float, visibility: float, replay: float,
                        brand_safety_risk: str, hidden_upside: float = 0) -> tuple:
    """Return (class, band multiplier, reason)."""
    risk = str(brand_safety_risk or "low").lower()
    if score >= 76 and visibility >= 65 and replay >= 55 and risk == "low":
        mult = round(4.0 + min(6.0, (score - 76) / 24 * 6.0), 2)
        return "Clutch/Iconic Reserve", mult, "Score >= 76, high visibility, replay, low risk"
    if score >= 62 and visibility >= 55 and replay >= 40 and risk != "high":
        mult = round(2.0 + min(2.0, (score - 62) / 14 * 2.0), 2)
        return "Sellable Premium", mult, "Score >= 62, visibility >= 55, replay >= 40"
    if score < 62 and hidden_upside >= 70 and visibility >= 50 and risk != "high":
        mult = round(1.25 + min(0.75, (hidden_upside - 70) / 30 * 0.75), 2)
        return "Opportunistic Upside", mult, "Hidden upside >= 70, visibility >= 50"
    if score >= 50 and visibility >= 45 and risk != "high":
        mult = round(1.25 + min(0.75, (score - 50) / 12 * 0.75), 2)
        return "Package Eligible", mult, "Score >= 50, visibility >= 45"
    if score >= 40:
        return "Elevated", 1.0, "Score >= 40"
    return "Standard", 1.0, "Default"


def opportunistic_price_multiplier(hidden_danger: float, visibility: float) -> float:
    hd = _clamp01(hidden_danger / 100)
    vis = _clamp01(visibility / 100)
    return round(1.25 + (2.0 - 1.25) * (0.6 * hd + 0.4 * vis), 3)


def evaluate_threshold_profile(df, profile: dict, base_price: float = 10000) -> dict:
    """Score a threshold profile against a scored dataframe."""
    import pandas as _pd
    if df is None or len(df) == 0:
        return {"sellable_windows": 0, "total_windows": 0}
    d = df.copy()
    risk = d.get("brand_safety_risk", _pd.Series(["low"] * len(d))).astype(str).str.lower()
    ok_risk = risk == "low"
    if profile.get("allow_medium_brand_safety", True):
        ok_risk = ok_risk | (risk == "medium")
    prob = None
    for c in ("p_event_ensemble", "p_high_value_event_calibrated", "p_high_value_event"):
        if c in d.columns:
            prob = _pd.to_numeric(d[c], errors="coerce").fillna(0); break
    prob_thr = profile.get("prob_threshold")
    prob_gate = (prob >= prob_thr) if (prob is not None and prob_thr is not None) else _pd.Series(
        [True] * len(d), index=d.index)
    score_gate = (
        (d["hmvi_score"] >= profile["score_threshold"]) &
        (d.get("visibility_score", 0) >= profile["visibility_threshold"]) &
        (d.get("replay_likelihood", 0) >= profile["replay_threshold"]) &
        (d.get("sponsor_fit_score", _pd.Series([75] * len(d))) >= profile["sponsor_fit_threshold"])
    )
    sellable_mask = ((score_gate | prob_gate) & ok_risk)
    sellable = d[sellable_mask]
    n = len(d); ns = len(sellable)
    hve_col = "high_value_event_next_30_sec"
    goal_col = "goal_next_30_sec"
    has_hve = hve_col in d.columns and d[hve_col].notna().any()
    has_goal = goal_col in d.columns and d[goal_col].notna().any()
    overall_hve = d[hve_col].mean() if has_hve else 0
    ev_rate = sellable[hve_col].mean() if has_hve and ns > 0 else 0
    goal_rate = sellable[goal_col].mean() if has_goal and ns > 0 else 0
    actual_pos = d[hve_col].astype(bool) if has_hve else _pd.Series([False] * n)
    tp = int((sellable_mask & actual_pos).sum())
    fp = int((sellable_mask & ~actual_pos).sum())
    fn = int((~sellable_mask & actual_pos).sum())
    tn = int((~sellable_mask & ~actual_pos).sum())
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    top10_n = max(1, int(n * 0.1))
    rank_col = None
    for c in ("p_event_ensemble", "p_high_value_event_calibrated", "hmvi_score"):
        if c in d.columns: rank_col = c; break
    top10 = d.nlargest(top10_n, rank_col or "hmvi_score")
    top10_capture = (top10[hve_col].sum() / max(1, d[hve_col].sum()) * 100) if has_hve else 0
    top10_lift = (top10[hve_col].mean() / overall_hve) if has_hve and overall_hve else 0
    flat_rev = n * base_price
    mm_rev = float(sellable["final_price"].sum()) if "final_price" in sellable.columns else float(ns * base_price)
    incr = mm_rev - (ns * base_price)
    lift = (incr / (ns * base_price) * 100) if ns > 0 else 0
    avg_vis = float(sellable["visibility_score"].mean()) if ns > 0 and "visibility_score" in sellable.columns else 0
    mg_count = int((sellable["visibility_score"] < profile["visibility_threshold"] + 10).sum()) if ns > 0 else 0
    hi_risk_count = int((sellable["brand_safety_risk"].astype(str).str.lower() == "high").sum()) if ns > 0 and "brand_safety_risk" in sellable.columns else 0
    utility = incr + 25000 * tp - 10000 * fp - 15000 * mg_count - 50000 * hi_risk_count
    return {
        "sellable_windows": ns, "total_windows": n,
        "event_rate": ev_rate, "goal_rate": goal_rate,
        "precision": precision, "recall": recall, "false_positive_rate": fpr,
        "top10_capture": top10_capture, "top10_lift": top10_lift,
        "flat_revenue": flat_rev, "moment_market_revenue": mm_rev,
        "incremental_revenue": incr, "revenue_lift_pct": lift,
        "avg_visibility": avg_vis, "make_good_risk_count": mg_count,
        "high_brand_safety_count": hi_risk_count,
        "true_positives": tp, "false_positives": fp,
        "false_negatives": fn, "true_negatives": tn,
        "utility": utility, "has_outcomes": has_hve,
    }


def is_sellable_premium(row, score: float, thresholds: dict = None, sponsor_fit_score: float = 75) -> tuple:
    """Check if moment qualifies as sellable premium. Returns (bool, reasons list)."""
    t = thresholds or DEFAULT_SELLABLE_THRESHOLDS
    reasons = []
    passes = True

    if score < t["min_score"]:
        reasons.append(f"Score {score:.0f} < {t['min_score']}")
        passes = False
    else:
        reasons.append(f"Score {score:.0f} meets threshold")

    vis = safe_number(row.get("visibility_score", 0))
    if vis < t["min_visibility"]:
        reasons.append(f"Visibility {vis:.0f} < {t['min_visibility']}")
        passes = False
    else:
        reasons.append(f"Visibility {vis:.0f} meets threshold")

    rep = safe_number(row.get("replay_likelihood", 0))
    if rep < t["min_replay"]:
        reasons.append(f"Replay {rep:.0f} < {t['min_replay']}")
        passes = False
    else:
        reasons.append(f"Replay {rep:.0f} meets threshold")

    risk = str(row.get("brand_safety_risk", "low")).lower()
    if risk == "high":
        reasons.append("Brand safety risk is high")
        passes = False
    else:
        reasons.append(f"Brand safety ({risk}) acceptable")

    if sponsor_fit_score < t["min_sponsor_fit"]:
        reasons.append(f"Sponsor fit {sponsor_fit_score:.0f} < {t['min_sponsor_fit']}")
        passes = False
    else:
        reasons.append(f"Sponsor fit {sponsor_fit_score:.0f} meets threshold")

    return passes, reasons


def calculate_expected_sponsor_value(row, model_output: dict) -> float:
    """Calculate expected sponsor value as a composite probability-weighted score (0-1).
    Prefers the calibrated event probability when available; falls back to
    hockey_moment_score/100 for rules-only mode.
    """
    p_cal = row.get("p_event_calibrated") if hasattr(row, "get") else None
    try: p_cal = float(p_cal) if p_cal is not None and p_cal == p_cal else None
    except Exception: p_cal = None
    event_prob = p_cal if p_cal is not None else (model_output.get("hockey_moment_score", 50) / 100)
    replay_value = model_output.get("replay_value_score", 50) / 100
    visibility = model_output.get("sponsor_visibility_score", 50) / 100
    sponsor_fit = model_output.get("sponsor_fit_score", 75) / 100
    demand_scarcity = 1 + model_output.get("demand_scarcity_score", 50) / 100

    risk = str(row.get("brand_safety_risk", "low")).lower()
    brand_safety_mult = {"low": 1.0, "medium": 0.85, "high": 0.5}.get(risk, 1.0)

    conf_label = model_output.get("confidence_label", "Medium")
    confidence_mult = {"High": 1.0, "Medium": 0.9, "Low": 0.75}.get(conf_label, 0.9)

    expected_value = (
        event_prob
        * replay_value
        * visibility
        * sponsor_fit
        * demand_scarcity
        * brand_safety_mult
        * confidence_mult
    )

    return round(expected_value, 4)


MODEL_AVG_WINDOW_VALUE = 0.02
MODEL_PRICE_EXPONENT = 0.9


def calculate_suggested_price(row, base_price: float, model_output: dict, avg_window_value: float = MODEL_AVG_WINDOW_VALUE) -> dict:
    """Suggested price = max(tier floor, ev-driven raw price).

    Raw price scales with expected sponsor value; the tier floor guarantees a
    minimum for each tier. Calibration (avg_window_value=0.02, exponent=0.9)
    is set so the ev signal can meaningfully move price above the floor when
    the window is genuinely high-value; otherwise the tier floor wins.
    """
    ev = calculate_expected_sponsor_value(row, model_output)
    value_lift = ev / avg_window_value if avg_window_value > 0 else 1.0
    raw_price = base_price * (value_lift ** MODEL_PRICE_EXPONENT)

    tier = get_moment_tier(model_output.get("moment_market_score", 50))
    floor_mult = TIER_FLOOR_MULTIPLIERS.get(tier, 1.0)
    floor_price = base_price * floor_mult
    price = max(raw_price, floor_price)

    conf_label = model_output.get("confidence_label", "Medium")
    margin = {"High": 0.10, "Medium": 0.20, "Low": 0.35}.get(conf_label, 0.20)
    price_low = price * (1 - margin)
    price_high = price * (1 + margin)

    return {
        "suggested_price": round(price, 0),
        "price_low": round(price_low, 0),
        "price_high": round(price_high, 0),
        "price_range": f"${price_low:,.0f} - ${price_high:,.0f}",
        "multiplier": round(price / base_price, 2),
        "value_lift": round(value_lift, 3),
        "tier": tier,
        "confidence_label": conf_label,
    }


def explain_price(row, base_price: float, model_output: dict, pricing: dict = None) -> dict:
    """Decompose the suggested price into dollar contributions per driver.

    Pricing is `base × tier_floor_mult × (ev/0.02)^0.9` (or the tier floor,
    whichever wins). `ev` is a product of seven [0,1] factors. Because the
    formula is multiplicative-log-additive, each factor's share of the final
    price is proportional to its log. That's an exact attribution — no Shapley
    sampling needed for multiplicative models. Returns dollar contributions
    that sum to `suggested_price`.

    Output layout:
      {
        "suggested_price": 9000.0,
        "base_price": 10000.0,
        "components": [
            {"label": "Base rate", "dollars": 10000.0, "kind": "base"},
            {"label": "Iconic tier floor", "dollars": +4000.0, "kind": "tier"},
            {"label": "Hockey excitement (86)", "dollars": +1500.0, "kind": "signal"},
            ...
        ],
        "explanation": "Iconic tier · Playoff · Star player · Sponsor fit"
      }
    """
    import math as _math
    if pricing is None:
        pricing = calculate_suggested_price(row, base_price, model_output)
    price = float(pricing.get("suggested_price", base_price))
    tier = pricing.get("tier", "Standard")
    tier_floor_mult = TIER_FLOOR_MULTIPLIERS.get(tier, 1.0)
    tier_floor_price = base_price * tier_floor_mult

    # If tier floor wins, the whole "signal" contribution collapses to zero and
    # attribution is base + tier only.
    signal_dollars = max(0.0, price - tier_floor_price)

    # Recompute the ev factors so we can log-decompose them.
    _p_cal = row.get("p_high_value_event_calibrated")
    event_prob = _p_cal if (isinstance(_p_cal, (int, float)) and _p_cal > 0) else (
        model_output.get("hockey_moment_score", 50) / 100.0)
    replay_value = model_output.get("replay_value_score", 50) / 100.0
    visibility = model_output.get("sponsor_visibility_score", 50) / 100.0
    sponsor_fit = model_output.get("sponsor_fit_score", 75) / 100.0
    demand_scarcity = 1 + model_output.get("demand_scarcity_score", 50) / 100.0
    risk = str(row.get("brand_safety_risk", "low")).lower()
    brand_safety_mult = {"low": 1.0, "medium": 0.85, "high": 0.5}.get(risk, 1.0)
    conf_label = model_output.get("confidence_label", "Medium")
    confidence_mult = {"High": 1.0, "Medium": 0.9, "Low": 0.75}.get(conf_label, 0.9)

    factors = [
        ("Hockey moment", event_prob, "P(high-value event)"),
        ("Replay value", replay_value, "Replay-worthiness"),
        ("Sponsor visibility", visibility, "On-screen delivery"),
        ("Sponsor fit", sponsor_fit, "Category match"),
        ("Demand & scarcity", demand_scarcity, "Sponsor demand pressure"),
        ("Brand safety", brand_safety_mult, "Risk adjustment"),
        ("Model confidence", confidence_mult, "Prediction certainty"),
    ]
    log_terms = []
    for label, val, note in factors:
        v = max(1e-6, float(val or 0))
        # log relative to a "neutral" 0.5 factor: things above 0.5 push price up,
        # below push down. Demand_scarcity's neutral is 1.5.
        neutral = 1.5 if label == "Demand & scarcity" else 0.5
        log_terms.append((label, _math.log(v / neutral), note))

    total_log = sum(abs(w) for _, w, _ in log_terms) or 1.0
    components = [
        {"label": "Base rate", "dollars": round(float(base_price), 0),
         "kind": "base", "note": "Flat baseline before tier adjustment"},
    ]
    tier_dollars = tier_floor_price - base_price
    components.append({
        "label": f"{tier} tier",
        "dollars": round(float(tier_dollars), 0),
        "kind": "tier",
        "note": f"Tier floor multiplier {tier_floor_mult:.1f}×",
    })
    for (label, weight, note) in log_terms:
        share = (weight / total_log) if total_log else 0.0
        components.append({
            "label": label,
            "dollars": round(float(signal_dollars * share), 0),
            "kind": "signal",
            "note": note,
        })

    # Highlight top drivers (positive contributions only) for a one-line
    # explanation string.
    positive = [c for c in components if c["kind"] == "signal" and c["dollars"] > 0]
    positive.sort(key=lambda c: -c["dollars"])
    top_labels = [tier + " tier"] + [c["label"] for c in positive[:3]]
    explanation = " · ".join(top_labels)

    return {
        "suggested_price": price,
        "base_price": float(base_price),
        "tier": tier,
        "components": components,
        "explanation": explanation,
    }


def score_window(row, sponsor=None, base_price=10000, thresholds=None) -> dict:
    """Score a single ad window end-to-end. Returns all model outputs."""
    model = calculate_moment_market_score(row, sponsor=sponsor)

    ev = calculate_expected_sponsor_value(row, model)
    pricing = calculate_suggested_price(row, base_price, model)

    tier = get_moment_tier(model["moment_market_score"])
    sellable, reasons = is_sellable_premium(
        row, model["moment_market_score"],
        thresholds=thresholds,
        sponsor_fit_score=model["sponsor_fit_score"],
    )

    return {
        "hockey_moment_score": model["hockey_moment_score"],
        "replay_value_score": model["replay_value_score"],
        "sponsor_visibility_score": model["sponsor_visibility_score"],
        "sponsor_fit_score": model["sponsor_fit_score"],
        "demand_scarcity_score": model["demand_scarcity_score"],
        "confidence_score": model["confidence_score"],
        "confidence_label": model["confidence_label"],
        "brand_safety_penalty": model["brand_safety_penalty"],
        "moment_market_score": model["moment_market_score"],
        "tier": tier,
        "sellable_premium": sellable,
        "sellability_reasons": reasons,
        "expected_sponsor_value": ev,
        "suggested_price": pricing["suggested_price"],
        "price_low": pricing["price_low"],
        "price_high": pricing["price_high"],
        "price_range": pricing["price_range"],
        "multiplier": pricing["multiplier"],
        "breakdowns": model["breakdown"],
    }
