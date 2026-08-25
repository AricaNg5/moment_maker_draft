"""Canonical pricing / tier constants. Single source of truth.

CRITICAL UPDATES (2026-07-28):
- Historic tier REMOVED: Unreachable with real data (max score 62.7 vs 93 threshold)
- Base price marked as PILOT BASELINE pending market validation
- Inventory scope: 7,320 windows (40 local games + ~21 national games split with NHL)
- Revenue projections based on regular season only (0 playoff control)
"""

# SIMPLIFIED 3-tier model for pilot (pending video validation)
TIER_ORDER = ["Standard", "Premium", "Clutch"]

TIER_THRESHOLDS = [
    (0, 42, "Standard"),      # Bottom 50% - routine play
    (42, 50, "Premium"),      # 40% - high-value moments
    (50, 100, "Clutch"),      # Top 10% - critical moments
]

# Tier multipliers: Base pricing ratios applied to DEFAULT_BASE_PRICE per tier.
# UPDATED: Simplified 3-tier model for pilot (pending video validation)
# Rationale: Narrow score range (33-60) doesn't support fine-grained tiers.
# Once scoring formula is fixed and video-validated, can expand to 5 tiers.
#
# - Standard (1.0×): Routine inventory - most game time
# - Premium (2.5×): High-value moments - late periods, tied games
# - Clutch (5.0×): Critical moments - final 5 min close games, OT
#
# Multipliers aligned with NBA/NFL playoff premiums (2-5×).
TIER_MULTIPLIERS = {
    "Standard": 1.0,
    "Premium": 2.5,
    "Clutch": 5.0,
}

TIER_FLOOR_MULTIPLIERS = dict(TIER_MULTIPLIERS)

# Base price: PILOT BASELINE pending market validation
# $10,000 is order-of-magnitude estimate for 30-second DED exposure in TOR market.
# NOT validated against actual MLSE contracts. Conservative anchor for tier multipliers.
# TODO: Validate with 3-5 actual TOR DED contract prices before stakeholder presentations.
DEFAULT_BASE_PRICE = 10_000

# MLSE-Controlled Inventory (Regular Season Only)
# - Local broadcasts (TSN/Sportsnet Ontario): ~40 games × 120 windows = 4,800
# - National broadcasts (split with NHL): ~42 games × 120 × 50% ≈ 2,520
# - Total controllable: ~7,320 windows per season
# - Playoffs: 0 windows (NHL controls 100% of DED inventory)
MLSE_INVENTORY = {
    "local_games": 40,
    "national_games_split": 21,  # Approximate 50% of 42 national games
    "windows_per_game": 120,
    "total_controllable_windows": 7_320,  # (40 + 21) × 120
    "playoff_windows": 0,  # NHL controls 100%
}

COMPONENT_MAX_POINTS = {
    "game_leverage": 25,
    "star_story": 20,
    "scoring_probability": 15,
    "ice_location": 15,
    "replay_potential": 10,
    "visibility": 10,
    "scarcity": 5,
}


def assign_tier(score: float) -> str:
    """Assign tier based on HMVI score (actual range: 33-60).

    UPDATED: 3-tier model for pilot. Thresholds calibrated to actual score distribution.
    Can expand to 5 tiers once scoring formula uses full 0-100 range and is video-validated.
    """
    if score is None:
        return "Standard"
    try:
        s = float(score)
    except (TypeError, ValueError):
        return "Standard"
    if s != s:
        return "Standard"
    s = max(0.0, min(100.0, s))
    if s < 42:
        return "Standard"
    if s < 50:
        return "Premium"
    return "Clutch"
