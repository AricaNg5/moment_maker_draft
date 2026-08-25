"""Unit tests for HMVI scoring components."""

import pytest
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import assign_tier, TIER_MULTIPLIERS
from src.scoring import calculate_hmvi


def test_tier_assignment_boundaries():
    """Test tier boundaries are correct."""
    assert assign_tier(0) == "Standard"
    assert assign_tier(25) == "Standard"
    assert assign_tier(25.9) == "Standard"
    assert assign_tier(26) == "Elevated"
    assert assign_tier(45) == "Elevated"
    assert assign_tier(45.9) == "Elevated"
    assert assign_tier(46) == "Premium"
    assert assign_tier(65) == "Premium"
    assert assign_tier(65.9) == "Premium"
    assert assign_tier(66) == "Clutch"
    assert assign_tier(80) == "Clutch"
    assert assign_tier(80.9) == "Clutch"
    assert assign_tier(81) == "Iconic"
    assert assign_tier(92) == "Iconic"
    assert assign_tier(92.9) == "Iconic"
    assert assign_tier(93) == "Historic"
    assert assign_tier(100) == "Historic"


def test_tier_assignment_edge_cases():
    """Test edge cases for tier assignment."""
    # None/NaN should return Standard
    assert assign_tier(None) == "Standard"
    assert assign_tier(float('nan')) == "Standard"

    # Out of bounds should clamp
    assert assign_tier(-10) == "Standard"
    assert assign_tier(150) == "Historic"


def test_tier_multipliers_complete():
    """All tiers have multipliers defined."""
    tiers = ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]
    for tier in tiers:
        assert tier in TIER_MULTIPLIERS
        assert TIER_MULTIPLIERS[tier] > 0


def test_tier_multipliers_increasing():
    """Multipliers increase with tier."""
    assert TIER_MULTIPLIERS["Standard"] < TIER_MULTIPLIERS["Elevated"]
    assert TIER_MULTIPLIERS["Elevated"] < TIER_MULTIPLIERS["Premium"]
    assert TIER_MULTIPLIERS["Premium"] < TIER_MULTIPLIERS["Clutch"]
    assert TIER_MULTIPLIERS["Clutch"] < TIER_MULTIPLIERS["Iconic"]
    assert TIER_MULTIPLIERS["Iconic"] < TIER_MULTIPLIERS["Historic"]


def test_calculate_hmvi_minimal():
    """Test HMVI calculation with minimal data."""
    df = pd.DataFrame([{
        "period": "1",
        "minutes_remaining": 10.0,
        "score_state": "tied",
        "faceoff_zone": "neutral",
        "strength_state": "even",
    }])

    result = calculate_hmvi(df)

    # Should have core columns
    assert "hmvi_score" in result.columns
    assert "tier" in result.columns
    assert len(result) == 1

    # Score should be in valid range
    assert 0 <= result["hmvi_score"].iloc[0] <= 100

    # Should assign a tier
    assert result["tier"].iloc[0] in ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]


def test_calculate_hmvi_high_leverage():
    """Test high-leverage scenario scores high."""
    df = pd.DataFrame([{
        "period": "3",
        "minutes_remaining": 2.0,
        "score_state": "tied",
        "faceoff_zone": "offensive",
        "strength_state": "power_play",
        "star_player_on_ice": True,
        "playoff_game": True,
        "overtime": False,
        "national_broadcast": True,
        "rivalry_game": True,
    }])

    result = calculate_hmvi(df)

    # Should score high (likely Clutch or better)
    assert result["hmvi_score"].iloc[0] >= 60


def test_calculate_hmvi_overtime():
    """Test overtime windows score very high."""
    df = pd.DataFrame([{
        "period": "OT",
        "minutes_remaining": 3.0,
        "score_state": "tied",
        "faceoff_zone": "offensive",
        "strength_state": "even",
        "overtime": True,
        "playoff_game": True,
        "elimination_game": True,
    }])

    result = calculate_hmvi(df)

    # OT + playoff + elimination should be Iconic or Historic
    assert result["hmvi_score"].iloc[0] >= 81


def test_calculate_hmvi_low_leverage():
    """Test low-leverage scenario scores low."""
    df = pd.DataFrame([{
        "period": "1",
        "minutes_remaining": 15.0,
        "score_state": "blowout",
        "faceoff_zone": "defensive",
        "strength_state": "even",
        "star_player_on_ice": False,
        "playoff_game": False,
        "overtime": False,
    }])

    result = calculate_hmvi(df)

    # Should score low (Standard or Elevated)
    assert result["hmvi_score"].iloc[0] <= 45


def test_calculate_hmvi_batch():
    """Test batch calculation with multiple windows."""
    df = pd.DataFrame([
        {"period": "1", "score_state": "tied", "faceoff_zone": "neutral", "strength_state": "even", "minutes_remaining": 10},
        {"period": "2", "score_state": "one_goal", "faceoff_zone": "offensive", "strength_state": "power_play", "minutes_remaining": 8},
        {"period": "3", "score_state": "tied", "faceoff_zone": "offensive", "strength_state": "even", "minutes_remaining": 2},
    ])

    result = calculate_hmvi(df)

    assert len(result) == 3
    assert all(0 <= score <= 100 for score in result["hmvi_score"])

    # Period 3 late should score highest
    assert result["hmvi_score"].iloc[2] > result["hmvi_score"].iloc[0]


def test_calculate_hmvi_reproducible():
    """Test same input produces same output."""
    df = pd.DataFrame([{
        "period": "3",
        "minutes_remaining": 2.0,
        "score_state": "tied",
        "faceoff_zone": "offensive",
        "strength_state": "power_play",
    }])

    result1 = calculate_hmvi(df.copy(), base_price=10000)
    result2 = calculate_hmvi(df.copy(), base_price=10000)

    # Scores should be identical
    assert result1["hmvi_score"].iloc[0] == result2["hmvi_score"].iloc[0]


def test_tier_distribution_sensible():
    """Test tier distribution is sensible across random games."""
    # Generate 100 typical windows
    df = pd.DataFrame([{
        "period": str((i % 3) + 1),
        "minutes_remaining": 10.0,
        "score_state": ["tied", "one_goal", "two_goal"][i % 3],
        "faceoff_zone": ["offensive", "neutral", "defensive"][i % 3],
        "strength_state": "even",
    } for i in range(100)])

    result = calculate_hmvi(df)
    tier_counts = result["tier"].value_counts()

    # Standard + Elevated should be majority
    basic_tiers = tier_counts.get("Standard", 0) + tier_counts.get("Elevated", 0)
    assert basic_tiers > 50

    # Historic should be rare or absent
    assert tier_counts.get("Historic", 0) < 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
