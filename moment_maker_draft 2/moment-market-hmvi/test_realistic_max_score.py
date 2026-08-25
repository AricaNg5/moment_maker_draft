"""Test realistic maximum HMVI score based on actual game constraints."""
import sys
sys.path.insert(0, '/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi')

from src.moment_market_model import calculate_moment_market_score
from src.config import assign_tier

print("=" * 80)
print("REALISTIC vs THEORETICAL MAXIMUM SCORE COMPARISON")
print("=" * 80)

# THEORETICAL MAX: What the reviewer likely tested
# Using reasonable/typical values for hard-to-max fields
realistic_max = {
    # Game leverage maximums (easily achievable)
    "score_state": "tied",
    "period": "OT",
    "minutes_remaining": 1,
    "overtime": True,
    "playoff_game": True,
    "elimination_game": True,  # Game 7

    # Scoring probability (reasonable maximums)
    "strength_state": "five_on_three",
    "goalie_pulled": True,
    "faceoff_zone": "offensive",
    "recent_pressure": "high",
    "recent_high_danger_chances_for": 3,

    # Star context (achievable)
    "star_player_on_ice": True,
    "top_line_on_ice": True,
    "opponent_star_on_ice": True,

    # Momentum (achievable)
    "recent_shots_for": 6,
    "recent_penalties": 2,
    "recent_hits": 5,
    "recent_takeaways": 2,
    "recent_giveaways": 3,

    # Replay/broadcast (achievable in playoffs)
    "national_broadcast": True,
    "saturday_night": True,
    "rivalry_game": True,
    "milestone_chance": True,
    "hat_trick_chance": True,
    "record_chase": True,
    "crowd_intensity": "high",
    "social_velocity": "high",
    "replay_likelihood": 100,

    # Sponsor visibility - HERE'S THE KEY DIFFERENCE
    # Reviewer likely used realistic/typical values, not perfect 100s
    "visibility_score": 70,  # Realistic (not perfect camera angle)
    "ad_visible_seconds": 18,  # Typical (not maximum 30)
    "replay_visible": "Yes",
    "estimated_impressions": 150000,  # Typical playoff game (not 300k)
    "faceoff_side": "strong",

    # Demand/scarcity
    "demand_level": "high",
    "brand_safety_risk": "low",
    "tier": "Historic",  # For demand calculation
}

# THEORETICAL PERFECT: Absolutely everything maxed
perfect_max = {
    **realistic_max,
    "visibility_score": 100,  # Perfect
    "ad_visible_seconds": 30,  # Perfect
    "estimated_impressions": 300000,  # Perfect
}

print("\nTest 1: REALISTIC Maximum (likely what reviewer tested)")
print("-" * 80)
print("Game 7 OT with typical playoff visibility values:")
print(f"  visibility_score: 70 (good but not perfect)")
print(f"  ad_visible_seconds: 18 (typical)")
print(f"  estimated_impressions: 150,000 (typical playoff)")

result_realistic = calculate_moment_market_score(realistic_max, sponsor=None)
score_realistic = result_realistic["moment_market_score"]
tier_realistic = assign_tier(score_realistic)

print(f"\nComponent Scores:")
print(f"  Hockey Moment: {result_realistic['hockey_moment_score']:.2f}")
print(f"  Replay Value: {result_realistic['replay_value_score']:.2f}")
print(f"  Sponsor Visibility: {result_realistic['sponsor_visibility_score']:.2f}")
print(f"  Sponsor Fit: {result_realistic['sponsor_fit_score']:.2f}")
print(f"  Demand/Scarcity: {result_realistic['demand_scarcity_score']:.2f}")
print(f"  Confidence: {result_realistic['confidence_score']:.2f}")
print(f"  Brand Safety Penalty: {result_realistic['brand_safety_penalty']:.2f}")

print(f"\nFinal Score: {score_realistic:.2f}")
print(f"Tier: {tier_realistic}")
if score_realistic < 93:
    print(f"Gap to Historic: {93 - score_realistic:.2f} points")

print("\n" + "=" * 80)
print("\nTest 2: THEORETICAL Perfect (absolutely everything maxed)")
print("-" * 80)
print("Same scenario but with perfect visibility:")
print(f"  visibility_score: 100 (perfect)")
print(f"  ad_visible_seconds: 30 (perfect)")
print(f"  estimated_impressions: 300,000 (perfect)")

result_perfect = calculate_moment_market_score(perfect_max, sponsor=None)
score_perfect = result_perfect["moment_market_score"]
tier_perfect = assign_tier(score_perfect)

print(f"\nComponent Scores:")
print(f"  Hockey Moment: {result_perfect['hockey_moment_score']:.2f}")
print(f"  Replay Value: {result_perfect['replay_value_score']:.2f}")
print(f"  Sponsor Visibility: {result_perfect['sponsor_visibility_score']:.2f}")
print(f"  Sponsor Fit: {result_perfect['sponsor_fit_score']:.2f}")
print(f"  Demand/Scarcity: {result_perfect['demand_scarcity_score']:.2f}")
print(f"  Confidence: {result_perfect['confidence_score']:.2f}")
print(f"  Brand Safety Penalty: {result_perfect['brand_safety_penalty']:.2f}")

print(f"\nFinal Score: {score_perfect:.2f}")
print(f"Tier: {tier_perfect}")
if score_perfect < 93:
    print(f"Gap to Historic: {93 - score_perfect:.2f} points")

print("\n" + "=" * 80)
print("ANALYSIS")
print("=" * 80)

visibility_impact = result_perfect['sponsor_visibility_score'] - result_realistic['sponsor_visibility_score']
score_impact = score_perfect - score_realistic

print(f"\nVisibility Score Impact: +{visibility_impact:.2f} points")
print(f"Final Score Impact: +{score_impact:.2f} points")
print(f"(Weighted at 0.20 in formula: {visibility_impact} × 0.20 = {visibility_impact * 0.20:.2f})")

print(f"\n" + "=" * 80)
print("FINDING VERIFICATION")
print("=" * 80)

if score_realistic < 93:
    print("\n⚠️  FINDING CONFIRMED with realistic values:")
    print(f"\n   With realistic playoff visibility values: {score_realistic:.2f}")
    print(f"   Historic tier threshold: 93.00")
    print(f"   Gap: {93 - score_realistic:.2f} points")
    print(f"\n   However, Historic tier IS mathematically reachable with perfect")
    print(f"   visibility values (100/100 visibility, 30 sec visible, 300k impressions):")
    print(f"   Perfect visibility score: {score_perfect:.2f}")

    print(f"\n   ISSUE: The 93-100 tier is only reachable with UNREALISTIC")
    print(f"   visibility perfection. In actual games, even Game 7 OT typically")
    print(f"   has visibility_score of 60-80, not 100.")
else:
    print(f"\n✓ FINDING REJECTED: Historic tier is reachable")
    print(f"   Even with realistic values: {score_realistic:.2f}")

print("\n" + "=" * 80)
