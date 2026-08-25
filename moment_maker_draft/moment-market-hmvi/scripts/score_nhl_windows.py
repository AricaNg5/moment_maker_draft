#!/usr/bin/env python3
"""Score NHL API windows with HMVI model."""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.moment_market_model import calculate_moment_market_score
from src.config import assign_tier, TIER_MULTIPLIERS, DEFAULT_BASE_PRICE


def map_nhl_to_hmvi(row):
    """Map NHL API format to HMVI model inputs using REAL metrics only."""

    # Map period (handle OT/SO)
    if row['period'] == 'OT':
        period = '4'
    elif row['period'] == 'SO':
        period = '5'
    else:
        period = str(row.get('period', 1))

    # Map score state - REAL from API
    score_state = row.get('score_state', 'tied')

    # Map strength state - REAL from API
    strength = row.get('strength_state', '5v5')
    if 'v' in str(strength):
        parts = strength.split('v')
        if len(parts) == 2:
            us, them = int(parts[0]), int(parts[1])
            if us > them:
                strength_state = 'power_play'
            elif us < them:
                strength_state = 'penalty_kill'
            else:
                strength_state = 'even'
        else:
            strength_state = 'even'
    else:
        strength_state = 'even'

    # REAL metrics from NHL API
    zone = row.get('zone_code', 'N')
    faceoff_zone = 'offensive' if zone == 'O' else ('defensive' if zone == 'D' else 'neutral')

    # REAL shot metrics from API (trailing 30 seconds)
    shots_last_30 = int(row.get('shots_last_30_sec', 0))
    attempts_last_30 = int(row.get('shot_attempts_last_30_sec', 0))
    goals_last_30 = int(row.get('goals_last_30_sec', 0))
    hd_chances_last_30 = int(row.get('high_danger_chances_last_30_sec', 0))

    # Pressure classification from REAL shot attempts
    if attempts_last_30 >= 4:
        pressure = 'high'
    elif attempts_last_30 >= 2:
        pressure = 'medium'
    else:
        pressure = 'low'

    # Detect rivalry from opponent
    opponent = row.get('opponent', '')
    rivalry = opponent in ['BOS', 'MTL', 'OTT', 'BUF']

    # Minutes remaining - REAL from API
    minutes_remaining = float(row.get('minutes_remaining', 10.0))

    # Overtime detection - REAL
    overtime = int(period) >= 4

    # Build HMVI input with REAL metrics only
    return {
        # REAL game state
        'period': period,
        'minutes_remaining': minutes_remaining,
        'score_state': score_state,
        'score_diff': int(row.get('score_diff_for_team', 0)),
        'faceoff_zone': faceoff_zone,
        'strength_state': strength_state,
        'overtime': overtime,

        # REAL recent action (trailing 30 sec)
        'recent_pressure': pressure,
        'recent_shots_for': shots_last_30,
        'recent_shot_attempts_for': attempts_last_30,
        'recent_high_danger_chances_for': hd_chances_last_30,
        'recent_goals': goals_last_30,

        # Context (would be enhanced with more API data)
        'playoff_game': False,  # TODO: extract from game_id (03=playoff)
        'rivalry_game': rivalry,
        'national_broadcast': False,
        'star_player_on_ice': shots_last_30 >= 2,  # High shot rate = elite players
        'top_line_on_ice': attempts_last_30 >= 3,

        # Defaults for fields not in NHL API
        'visibility_score': 65,  # Would need video analysis
        'crowd_intensity': 'high' if minutes_remaining < 5 and period == '3' else 'medium',
        'replay_likelihood': 50,
        'brand_safety_risk': 'low',
        'demand_level': 'high' if overtime or (period == '3' and minutes_remaining < 10) else 'medium',
    }


def score_nhl_dataset(input_csv: str, output_csv: str):
    """Score all windows in NHL API format."""

    print(f"Loading NHL data from {input_csv}...")
    df = pd.read_csv(input_csv)

    print(f"Scoring {len(df):,} windows...")

    scored_rows = []

    for idx, row in df.iterrows():
        if idx % 1000 == 0:
            print(f"  Progress: {idx:,}/{len(df):,} ({idx/len(df)*100:.1f}%)")

        try:
            # Map to HMVI format
            hmvi_input = map_nhl_to_hmvi(row)

            # Score using full moment market model
            result = calculate_moment_market_score(hmvi_input)
            score = result['moment_market_score']
            tier = assign_tier(score)

            # Calculate price from tier multiplier
            multiplier = TIER_MULTIPLIERS.get(tier, 1.0)
            price = DEFAULT_BASE_PRICE * multiplier

            # Combine original + scored data with component breakdown
            scored_row = row.to_dict()
            scored_row.update({
                'hmvi_score': score,
                'tier': tier,
                'dynamic_price': price,
                'comp_hockey_moment': result.get('hockey_moment_score', 0),
                'comp_replay_value': result.get('replay_value_score', 0),
                'comp_sponsor_visibility': result.get('sponsor_visibility_score', 0),
                'comp_sponsor_fit': result.get('sponsor_fit_score', 0),
                'comp_demand_scarcity': result.get('demand_scarcity_score', 0),
                'comp_confidence': result.get('confidence_score', 0),
                'comp_brand_safety_penalty': result.get('brand_safety_penalty', 0),
            })

            scored_rows.append(scored_row)

        except Exception as e:
            print(f"  ⚠️  Error scoring row {idx}: {e}")
            continue

    # Save
    scored_df = pd.DataFrame(scored_rows)
    scored_df.to_csv(output_csv, index=False)

    print(f"\n✓ Scored {len(scored_df):,} windows")
    print(f"✓ Saved to: {output_csv}")

    # Summary stats
    print(f"\nHMVI Score Distribution:")
    print(f"  Mean: {scored_df['hmvi_score'].mean():.1f}")
    print(f"  Median: {scored_df['hmvi_score'].median():.1f}")
    print(f"  Min: {scored_df['hmvi_score'].min():.1f}")
    print(f"  Max: {scored_df['hmvi_score'].max():.1f}")

    print(f"\nTier Distribution:")
    print(scored_df['tier'].value_counts().sort_index())

    print(f"\nPrice Range:")
    print(f"  Min: ${scored_df['dynamic_price'].min():,.0f}")
    print(f"  Max: ${scored_df['dynamic_price'].max():,.0f}")
    print(f"  Mean: ${scored_df['dynamic_price'].mean():,.0f}")

    return scored_df


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Score NHL API windows with HMVI")
    parser.add_argument("--input", "-i", required=True, help="Input CSV (NHL API format)")
    parser.add_argument("--output", "-o", required=True, help="Output CSV (scored)")

    args = parser.parse_args()

    score_nhl_dataset(args.input, args.output)
