"""Data loader with validation for hockey ad-window CSVs."""
import pandas as pd

REQUIRED_COLUMNS = [
    "game_id", "period", "minutes_remaining", "score_state", "score_diff",
    "faceoff_zone", "strength_state", "star_player_on_ice", "top_line_on_ice",
    "playoff_game", "rivalry_game", "overtime", "elimination_game",
    "milestone_chance", "recent_pressure", "visibility_score", "demand_level",
    "outcome_next_30_sec", "goal_next_30_sec", "high_value_event_next_30_sec",
]

VALID_PERIODS = ["1", "2", "3", "OT"]
VALID_SCORE_STATES = ["tied", "one_goal", "two_goal", "blowout"]
VALID_ZONES = ["offensive", "neutral", "defensive"]
VALID_STRENGTH = ["even", "power_play", "penalty_kill", "five_on_three"]
VALID_PRESSURE = ["low", "medium", "high"]
VALID_DEMAND = ["low", "medium", "high"]
VALID_OUTCOMES = ["none", "shot", "high_danger_shot", "penalty", "goal"]
VALID_RISK = ["low", "medium", "high"]


def validate_windows(df: pd.DataFrame) -> list:
    """Return list of validation warnings."""
    warnings = []
    df["period"] = df["period"].astype(str)
    invalid_periods = df[~df["period"].isin(VALID_PERIODS)]["period"].unique()
    if len(invalid_periods) > 0:
        warnings.append(f"Invalid periods found: {list(invalid_periods)}. Valid: {VALID_PERIODS}")
    invalid_strength = df[~df["strength_state"].isin(VALID_STRENGTH)]["strength_state"].unique()
    if len(invalid_strength) > 0:
        warnings.append(f"Invalid strength_state: {list(invalid_strength)}")
    invalid_zones = df[~df["faceoff_zone"].isin(VALID_ZONES)]["faceoff_zone"].unique()
    if len(invalid_zones) > 0:
        warnings.append(f"Invalid faceoff_zone: {list(invalid_zones)}")
    if "visibility_score" in df.columns:
        if (df["visibility_score"] < 0).any() or (df["visibility_score"] > 100).any():
            warnings.append("visibility_score must be 0-100")
    if "replay_likelihood" in df.columns:
        if (df["replay_likelihood"] < 0).any() or (df["replay_likelihood"] > 100).any():
            warnings.append("replay_likelihood must be 0-100")
    if (df["minutes_remaining"] < 0).any():
        warnings.append("minutes_remaining cannot be negative")
    return warnings


def load_windows(filepath: str) -> pd.DataFrame:
    """Load and validate a hockey ad-window CSV."""
    df = pd.read_csv(filepath)
    if "period" not in df.columns:
        df["period"] = "1"
    df["period"] = df["period"].astype(str)

    bool_cols = [c for c in df.columns if df[c].dtype == object and
                 set(df[c].dropna().unique()).issubset({"True","False","true","false","0","1"})]
    explicit_bools = [
        "star_player_on_ice", "top_line_on_ice", "opponent_star_on_ice",
        "playoff_game", "rivalry_game", "overtime", "elimination_game",
        "milestone_chance", "hat_trick_chance", "record_chase",
        "national_broadcast", "saturday_night", "goalie_pulled",
        "goal_next_30_sec", "high_value_event_next_30_sec",
    ]
    for col in explicit_bools:
        if col in df.columns:
            df[col] = df[col].astype(str).str.lower().map({"true": True, "1": True, "false": False, "0": False}).fillna(False)

    return df
