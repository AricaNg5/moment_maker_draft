#!/usr/bin/env python3
"""
Deep dive into multiplicative combinations - investigate P3 issue and test alternative formulations.
"""

import pandas as pd
import numpy as np

df = pd.read_csv('/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/data/validation/nhl_realistic_scored.csv')

# Create boolean columns
df['power_play'] = df['strength_state'].str.contains('5v4|4v3', na=False)
df['offensive_zone'] = df['zone_code'] == 'O'
df['shots_last_30_gte_2'] = df['shots_last_30_sec'] >= 2
df['period_3'] = df['period'] == 3
df['minutes_lt_5'] = df['minutes_remaining'] < 5
df['one_goal_game'] = df['score_state'] == 'one_goal'
df['high_danger'] = df['high_danger_chances_last_30_sec'] >= 1
df['target'] = df['high_value_event_next_30_sec']

baseline_rate = df['target'].mean()
baseline_score = df['hmvi_score'].mean()

print("="*100)
print("DEBUGGING PERIOD 3 COMBINATION")
print("="*100)

print(f"\nPeriod 3 rows: {df['period_3'].sum():,} ({df['period_3'].mean()*100:.1f}%)")
print(f"Minutes < 5: {df['minutes_lt_5'].sum():,} ({df['minutes_lt_5'].mean()*100:.1f}%)")
print(f"One-goal games: {df['one_goal_game'].sum():,} ({df['one_goal_game'].mean()*100:.1f}%)")

# Check each component separately
p3 = df['period_3']
min_lt5 = df['minutes_lt_5']
one_goal = df['one_goal_game']

print(f"\nP3 AND minutes<5: {(p3 & min_lt5).sum():,}")
print(f"P3 AND one_goal: {(p3 & one_goal).sum():,}")
print(f"Minutes<5 AND one_goal: {(min_lt5 & one_goal).sum():,}")
print(f"P3 AND minutes<5 AND one_goal: {(p3 & min_lt5 & one_goal).sum():,}")

# Try alternative formulation: period 3 final minutes in close games
print("\n" + "="*100)
print("ALTERNATIVE FORMULATIONS")
print("="*100)

additional_combos = [
    {
        'name': 'period_3 × minutes<3',
        'condition': df['period_3'] & (df['minutes_remaining'] < 3),
        'description': 'P3 final 3 minutes'
    },
    {
        'name': 'period_3 × one_goal_game',
        'condition': df['period_3'] & df['one_goal_game'],
        'description': 'P3 in 1-goal game'
    },
    {
        'name': 'minutes<5 × one_goal_game',
        'condition': df['minutes_lt_5'] & df['one_goal_game'],
        'description': 'Final 5 min, 1-goal game'
    },
    {
        'name': 'power_play × high_danger_chances',
        'condition': df['power_play'] & df['high_danger'],
        'description': 'PP with high danger'
    },
    {
        'name': 'offensive_zone × goals_last_30',
        'condition': df['offensive_zone'] & (df['goals_last_30_sec'] > 0),
        'description': 'O-zone after goal'
    },
]

results = []

for combo in additional_combos:
    name = combo['name']
    condition = combo['condition']
    description = combo['description']

    combo_df = df[condition]

    if len(combo_df) == 0:
        print(f"\n{name}: NO DATA")
        continue

    actual_rate = combo_df['target'].mean()
    actual_lift = actual_rate / baseline_rate if baseline_rate > 0 else 0

    avg_model_score = combo_df['hmvi_score'].mean()
    current_model_lift = avg_model_score / baseline_score if baseline_score > 0 else 0

    improvement = actual_lift - current_model_lift
    improvement_pct = (improvement / current_model_lift * 100) if current_model_lift > 0 else 0

    results.append({
        'combo': name,
        'description': description,
        'n': len(combo_df),
        'actual_event_rate': actual_rate,
        'actual_lift': actual_lift,
        'avg_model_score': avg_model_score,
        'current_model_lift': current_model_lift,
        'improvement': improvement,
        'improvement_pct': improvement_pct
    })

    print(f"\n{name}")
    print(f"  Description: {description}")
    print(f"  Sample: {len(combo_df):,} windows ({len(combo_df)/len(df)*100:.1f}%)")
    print(f"  Actual lift: {actual_lift:.2f}x")
    print(f"  Model lift: {current_model_lift:.2f}x")
    print(f"  Improvement: {improvement:+.2f}x ({improvement_pct:+.1f}%)")

    if improvement > 0.5:
        print(f"  ⚠️  STRONG MULTIPLICATIVE EFFECT")

# Combine with original results
original_results = pd.read_csv('/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/multiplicative_analysis_results.csv')
additional_results = pd.DataFrame(results)

if len(additional_results) > 0:
    all_results = pd.concat([original_results, additional_results], ignore_index=True)
else:
    all_results = original_results

all_results = all_results.sort_values('improvement', ascending=False)

print("\n" + "="*100)
print("COMPLETE RANKING")
print("="*100)
print(all_results.to_string(index=False))

# Identify combinations worth implementing
print("\n" + "="*100)
print("RECOMMENDATIONS FOR MULTIPLICATIVE TERMS")
print("="*100)

strong_effects = all_results[all_results['improvement'] > 0.3].sort_values('improvement', ascending=False)
if len(strong_effects) > 0:
    print(f"\nFound {len(strong_effects)} combinations with improvement > 0.3x:\n")
    for idx, row in strong_effects.iterrows():
        print(f"{idx+1}. {row['combo']}")
        print(f"   Sample: {row['n']:,} windows")
        print(f"   Actual: {row['actual_lift']:.2f}x | Model: {row['current_model_lift']:.2f}x | Gap: {row['improvement']:+.2f}x")
        print()
else:
    print("\nNo combinations show improvement > 0.3x")

# Save complete results
all_results.to_csv('/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/multiplicative_analysis_complete.csv', index=False)
print(f"Complete results saved to: multiplicative_analysis_complete.csv")
