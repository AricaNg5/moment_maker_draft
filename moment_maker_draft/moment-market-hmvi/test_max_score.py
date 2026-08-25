"""Test to verify maximum possible HMVI score with all max inputs."""
import sys
sys.path.insert(0, '/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi')

from src.moment_market_model import (
    calculate_hockey_moment_score,
    calculate_replay_value_score,
    calculate_sponsor_visibility_score,
    calculate_sponsor_fit_score,
    calculate_demand_scarcity_score,
    calculate_confidence_score,
    calculate_brand_safety_penalty,
    calculate_moment_market_score,
)

# Create a "perfect storm" window with ALL maximum values
max_window = {
    # Game leverage maximums
    "score_state": "tied",  # 12 points
    "period": "OT",  # triggers OT bonus
    "minutes_remaining": 1,  # late game (< 5 min in P3 or OT)
    "overtime": True,  # 6 points
    "playoff_game": True,  # 5 points
    "elimination_game": True,  # 5 points (Game 7)

    # Scoring probability maximums
    "strength_state": "five_on_three",  # 12 points (max)
    "goalie_pulled": True,  # 7 points
    "empty_net": True,  # covered by goalie_pulled
    "faceoff_zone": "offensive",  # 5 points
    "recent_pressure": "high",  # 3 points
    "recent_high_danger_chances_for": 3,  # 3 points

    # Star context maximums
    "star_player_on_ice": True,  # 8 points
    "top_line_on_ice": True,  # 5 points
    "opponent_star_on_ice": True,  # 4 points

    # Momentum maximums
    "recent_shots_for": 6,  # 5 points (3 for >=3, 2 more for >=5)
    "recent_penalties": 2,  # 2 points
    "recent_hits": 5,  # 2 points
    "recent_takeaways": 2,  # 2 points
    "recent_giveaways": 3,  # 1 point

    # Replay/broadcast maximums
    "national_broadcast": True,  # 12 points
    "saturday_night": True,  # 8 points
    "rivalry_game": True,  # 4 points
    "milestone_chance": True,  # 5 points
    "hat_trick_chance": True,  # 4 points
    "record_chase": True,  # 6 points
    "crowd_intensity": "high",  # 10 points
    "social_velocity": "high",  # 10 points
    "replay_likelihood": 100,  # 20 points (100% replay)

    # Sponsor visibility maximums
    "visibility_score": 100,  # 55 points (100/100 * 55)
    "ad_visible_seconds": 30,  # 15 points (>= 25 sec)
    "replay_visible": "Yes",  # 12 points
    "estimated_impressions": 300000,  # 13 points (>= 250k)
    "faceoff_side": "strong",  # 2 points (zone boost)

    # Demand/scarcity maximums
    "demand_level": "high",  # 30 points

    # Confidence maximums (affects weighting but not directly scored)
    "brand_safety_risk": "low",  # no penalty

    # Fit score (neutral/baseline)
    "sponsor_fit_score": 75,

    # Tier for demand calculation (will be assigned based on score)
    "tier": "Historic",
}

print("=" * 80)
print("MAXIMUM SCORE TEST - 'Perfect Storm' Window")
print("=" * 80)
print("\nScenario: Game 7 OT, elimination game, 5-on-3 PP, goalie pulled,")
print("all star players, milestone chase, 100% visibility, national broadcast,")
print("rivalry game, maximum impressions, maximum crowd/social engagement")
print("\n" + "=" * 80)

# Calculate each component
hockey_score, hockey_bd = calculate_hockey_moment_score(max_window)
print(f"\nHockey Moment Score: {hockey_score:.2f}/100")
for k, v in hockey_bd.items():
    print(f"  {k}: {v:.2f}")

replay_score, replay_bd = calculate_replay_value_score(max_window)
print(f"\nReplay Value Score: {replay_score:.2f}/100")
for k, v in replay_bd.items():
    print(f"  {k}: {v:.2f}")

visibility_score, vis_bd = calculate_sponsor_visibility_score(max_window)
print(f"\nSponsor Visibility Score: {visibility_score:.2f}/100")
for k, v in vis_bd.items():
    print(f"  {k}: {v:.2f}")

fit_score, fit_bd = calculate_sponsor_fit_score(max_window, sponsor=None)
print(f"\nSponsor Fit Score: {fit_score:.2f}/100")
for k, v in fit_bd.items():
    print(f"  {k}: {v:.2f}")

demand_score, demand_bd = calculate_demand_scarcity_score(max_window)
print(f"\nDemand/Scarcity Score: {demand_score:.2f}/100")
for k, v in demand_bd.items():
    print(f"  {k}: {v:.2f}")

confidence, conf_bd = calculate_confidence_score(max_window)
print(f"\nConfidence Score: {confidence:.2f}/100")
for k, v in conf_bd.items():
    print(f"  {k}: {v:.2f}")

safety_penalty, safety_bd = calculate_brand_safety_penalty(max_window)
print(f"\nBrand Safety Penalty: {safety_penalty:.2f}")

# Calculate composite score
print("\n" + "=" * 80)
print("COMPOSITE SCORE CALCULATION")
print("=" * 80)

raw = (
    0.35 * hockey_score +
    0.25 * replay_score +
    0.20 * visibility_score +
    0.10 * fit_score +
    0.05 * demand_score +
    0.05 * confidence -
    safety_penalty
)

print(f"\nFormula: 0.35×hockey + 0.25×replay + 0.20×visibility + 0.10×fit + 0.05×demand + 0.05×confidence - penalty")
print(f"\nCalculation:")
print(f"  0.35 × {hockey_score:.2f} = {0.35 * hockey_score:.2f}")
print(f"  0.25 × {replay_score:.2f} = {0.25 * replay_score:.2f}")
print(f"  0.20 × {visibility_score:.2f} = {0.20 * visibility_score:.2f}")
print(f"  0.10 × {fit_score:.2f} = {0.10 * fit_score:.2f}")
print(f"  0.05 × {demand_score:.2f} = {0.05 * demand_score:.2f}")
print(f"  0.05 × {confidence:.2f} = {0.05 * confidence:.2f}")
print(f"  - {safety_penalty:.2f} (penalty) = -{safety_penalty:.2f}")

print(f"\nRaw Score (before capping): {raw:.2f}")
final_score = max(0, min(100, raw))
print(f"Final Score (capped 0-100): {final_score:.2f}")

print("\n" + "=" * 80)
print("TIER ASSIGNMENT")
print("=" * 80)

from src.config import assign_tier, TIER_THRESHOLDS

tier = assign_tier(final_score)
print(f"\nScore: {final_score:.2f} → Tier: {tier}")
print(f"\nTier Thresholds:")
for low, high, name in TIER_THRESHOLDS:
    marker = " ← MAXIMUM SCORE" if name == tier else ""
    print(f"  {low:3d}-{high:3d}: {name}{marker}")

print("\n" + "=" * 80)
print("FINDING VERIFICATION")
print("=" * 80)

if final_score < 93:
    gap = 93 - final_score
    print(f"\n⚠️  CONFIRMED: Historic tier (93-100) is UNREACHABLE")
    print(f"\n   Maximum possible score: {final_score:.2f}")
    print(f"   Historic tier threshold: 93.00")
    print(f"   Gap: {gap:.2f} points")
    print(f"\n   The scoring formula mathematically CANNOT reach 93+ points")
    print(f"   even with all maximum inputs (Game 7 OT, 5-on-3 PP, etc.)")
else:
    print(f"\n✓ Historic tier IS reachable at score {final_score:.2f}")

print("\n" + "=" * 80)
