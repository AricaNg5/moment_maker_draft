"""Unit tests for pricing logic."""

import pytest
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pricing import (
    calculate_pricing,
    category_elasticity_multiplier,
    compute_scarcity_multiplier,
)


def test_calculate_pricing_basic():
    """Test basic pricing calculation."""
    df = pd.DataFrame([{
        "hmvi_score": 50,
        "visibility_score": 60,
        "demand_level": "medium",
    }])

    result = calculate_pricing(df, base_price=10000)

    assert "tier" in result.columns
    assert "final_price" in result.columns
    assert result["tier"].iloc[0] == "Premium"  # 50 score = Premium
    assert result["final_price"].iloc[0] > 10000  # Should be > base


def test_category_elasticity():
    """Test category elasticity multipliers."""
    # Beer sponsors pay premium for Iconic
    assert category_elasticity_multiplier("Iconic", "beer") > 1.0

    # Banking sponsors prefer Premium
    assert category_elasticity_multiplier("Premium", "banking") > 1.0

    # Unknown category returns 1.0
    assert category_elasticity_multiplier("Premium", "unknown") == 1.0
    assert category_elasticity_multiplier("Premium", None) == 1.0


def test_category_elasticity_normalization():
    """Test category name normalization."""
    # Should handle case and spaces
    assert category_elasticity_multiplier("Iconic", "Beer") == \
           category_elasticity_multiplier("Iconic", "beer")
    assert category_elasticity_multiplier("Premium", "Quick Service") == \
           category_elasticity_multiplier("Premium", "quickservice")


def test_scarcity_multiplier_single_week():
    """Test scarcity multiplier with single-week data."""
    df = pd.DataFrame([
        {"tier": "Premium", "game_date": "2024-01-15"},
        {"tier": "Premium", "game_date": "2024-01-15"},
        {"tier": "Clutch", "game_date": "2024-01-15"},
    ])

    result = compute_scarcity_multiplier(df)

    # Should return 1.0 for single-week data
    assert all(result == 1.0)


def test_scarcity_multiplier_multi_week():
    """Test scarcity with multiple weeks."""
    # Create data: Clutch is rare in week 1, common in week 2
    df = pd.DataFrame([
        {"tier": "Clutch", "game_date": "2024-01-08"},
        {"tier": "Clutch", "game_date": "2024-01-15"},
        {"tier": "Clutch", "game_date": "2024-01-15"},
        {"tier": "Clutch", "game_date": "2024-01-15"},
    ])

    result = compute_scarcity_multiplier(df)

    # Week 1 (rare) should have higher multiplier than week 2 (common)
    week1_mult = result.iloc[0]
    week2_mult = result.iloc[1]

    assert week1_mult > week2_mult
    assert 0.8 <= week1_mult <= 1.6
    assert 0.8 <= week2_mult <= 1.6


def test_pricing_with_sponsor_category():
    """Test pricing varies by sponsor category."""
    df = pd.DataFrame([{"hmvi_score": 85}])  # Iconic tier

    beer_price = calculate_pricing(df.copy(), base_price=10000, sponsor_category="beer")
    banking_price = calculate_pricing(df.copy(), base_price=10000, sponsor_category="banking")

    # Beer pays premium for Iconic
    assert beer_price["final_price"].iloc[0] > banking_price["final_price"].iloc[0]


def test_pricing_visibility_adjustment():
    """Test visibility affects price."""
    df_low_vis = pd.DataFrame([{"hmvi_score": 50, "visibility_score": 30}])
    df_high_vis = pd.DataFrame([{"hmvi_score": 50, "visibility_score": 90}])

    low_result = calculate_pricing(df_low_vis, base_price=10000)
    high_result = calculate_pricing(df_high_vis, base_price=10000)

    # High visibility should cost more
    assert high_result["final_price"].iloc[0] > low_result["final_price"].iloc[0]


def test_pricing_demand_adjustment():
    """Test demand level affects price."""
    df_low = pd.DataFrame([{"hmvi_score": 50, "demand_level": "low"}])
    df_high = pd.DataFrame([{"hmvi_score": 50, "demand_level": "high"}])

    low_result = calculate_pricing(df_low, base_price=10000)
    high_result = calculate_pricing(df_high, base_price=10000)

    # High demand should cost more
    assert high_result["final_price"].iloc[0] > low_result["final_price"].iloc[0]


def test_pricing_tier_multipliers_applied():
    """Test tier multipliers are correctly applied."""
    test_cases = [
        (20, "Standard", 1.0),
        (35, "Elevated", 1.5),
        (55, "Premium", 2.5),
        (70, "Clutch", 4.0),
        (85, "Iconic", 6.0),
        (95, "Historic", 10.0),
    ]

    for score, expected_tier, expected_mult in test_cases:
        df = pd.DataFrame([{
            "hmvi_score": score,
            "visibility_score": 60,  # neutral
            "demand_level": "medium",  # neutral
        }])

        result = calculate_pricing(df, base_price=10000)

        assert result["tier"].iloc[0] == expected_tier
        assert result["tier_multiplier"].iloc[0] == expected_mult


def test_pricing_range_sensible():
    """Test final prices are in sensible ranges."""
    df = pd.DataFrame([
        {"hmvi_score": 20},  # Standard
        {"hmvi_score": 50},  # Premium
        {"hmvi_score": 95},  # Historic
    ])

    result = calculate_pricing(df, base_price=10000)

    # Standard should be close to base
    assert 5000 <= result["final_price"].iloc[0] <= 20000

    # Premium should be 2-4× base
    assert 15000 <= result["final_price"].iloc[1] <= 50000

    # Historic should be 5-15× base
    assert 50000 <= result["final_price"].iloc[2] <= 200000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
