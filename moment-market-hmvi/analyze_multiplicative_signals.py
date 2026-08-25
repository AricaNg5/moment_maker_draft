#!/usr/bin/env python3
"""
Test multiplicative signal combinations vs additive model predictions.
Compares actual lift for signal combinations against the model's predicted score.
"""

import pandas as pd
import numpy as np

# Load data
df = pd.read_csv('/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/data/validation/nhl_realistic_scored.csv')

print(f"Loaded {len(df)} rows")
print(f"Columns: {df.columns.tolist()}")

# Create helper boolean columns
df['power_play'] = df['strength_state'].str.contains('5v4|4v3', na=False)
df['offensive_zone'] = df['zone_code'] == 'O'
df['shots_last_30_gte_2'] = df['shots_last_30_sec'] >= 2
df['period_3'] = df['period'] == 3
df['minutes_lt_5'] = df['minutes_remaining'] < 5
df['one_goal_game'] = df['score_state'] == 'one_goal'
df['high_danger'] = df['high_danger_chances_last_30_sec'] >= 1

# Target variable: high value event in next 30 seconds
df['target'] = df['high_value_event_next_30_sec']

print(f"\nTarget variable distribution:")
print(df['target'].value_counts())
print(f"Base rate: {df['target'].mean():.3f}")

# Define combinations to test
combinations = [
    {
        'name': 'power_play × offensive_zone',
        'condition': df['power_play'] & df['offensive_zone'],
        'description': 'PP in offensive zone'
    },
    {
        'name': 'offensive_zone × (shots_last_30 >= 2)',
        'condition': df['offensive_zone'] & df['shots_last_30_gte_2'],
        'description': 'O-zone with 2+ shots'
    },
    {
        'name': 'period_3 × minutes<5 × one_goal_game',
        'condition': df['period_3'] & df['minutes_lt_5'] & df['one_goal_game'],
        'description': 'P3 final 5 min, 1-goal game'
    },
    {
        'name': 'high_danger_chances × offensive_zone',
        'condition': df['high_danger'] & df['offensive_zone'],
        'description': 'High danger + O-zone'
    }
]

# Calculate baseline rate
baseline_rate = df['target'].mean()

results = []

print("\n" + "="*100)
print("MULTIPLICATIVE SIGNAL ANALYSIS")
print("="*100)

for combo in combinations:
    name = combo['name']
    condition = combo['condition']
    description = combo['description']

    # Filter to rows matching the combination
    combo_df = df[condition]

    if len(combo_df) == 0:
        print(f"\n{name}: NO DATA")
        continue

    # Actual lift: observed event rate for this combination
    actual_rate = combo_df['target'].mean()
    actual_lift = actual_rate / baseline_rate if baseline_rate > 0 else 0

    # Current model's predicted lift: average HMVI score for this combination
    # The model is additive, so it predicts based on sum of component scores
    avg_model_score = combo_df['hmvi_score'].mean()
    baseline_model_score = df['hmvi_score'].mean()
    current_model_lift = avg_model_score / baseline_model_score if baseline_model_score > 0 else 0

    # Improvement: how much more lift does the combination actually have vs what model predicts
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
    print(f"  Sample size: {len(combo_df):,} windows ({len(combo_df)/len(df)*100:.1f}% of data)")
    print(f"  Actual event rate: {actual_rate:.3f} (baseline: {baseline_rate:.3f})")
    print(f"  Actual lift: {actual_lift:.2f}x")
    print(f"  Current model avg score: {avg_model_score:.1f} (baseline: {baseline_model_score:.1f})")
    print(f"  Current model lift: {current_model_lift:.2f}x")
    print(f"  Improvement: {improvement:+.2f}x ({improvement_pct:+.1f}%)")

    if improvement > 0.5:
        print(f"  ⚠️  STRONG MULTIPLICATIVE EFFECT - model underestimates by {improvement:.2f}x")
    elif improvement < -0.5:
        print(f"  ⚠️  Model overestimates by {abs(improvement):.2f}x")

# Sort by improvement (descending)
results_df = pd.DataFrame(results)
results_df = results_df.sort_values('improvement', ascending=False)

print("\n" + "="*100)
print("SUMMARY: RANKED BY MULTIPLICATIVE STRENGTH")
print("="*100)
print(results_df.to_string(index=False))

# Identify best performers
print("\n" + "="*100)
print("BEST MULTIPLICATIVE PERFORMERS")
print("="*100)

best_performers = results_df[results_df['improvement'] > 0].sort_values('improvement', ascending=False)
if len(best_performers) > 0:
    for idx, row in best_performers.iterrows():
        print(f"\n{row['combo']}")
        print(f"  Actual lift: {row['actual_lift']:.2f}x")
        print(f"  Model predicted: {row['current_model_lift']:.2f}x")
        print(f"  Multiplicative bonus: {row['improvement']:.2f}x ({row['improvement_pct']:+.1f}%)")
        print(f"  Sample: {row['n']:,} windows")
else:
    print("\nNo combinations show positive multiplicative effects.")
    print("The additive model adequately captures signal interactions.")

# Statistical significance check
print("\n" + "="*100)
print("STATISTICAL VALIDATION")
print("="*100)

from scipy import stats

for combo in combinations:
    name = combo['name']
    condition = combo['condition']

    combo_df = df[condition]
    if len(combo_df) == 0:
        continue

    # Compare event rate in combo vs baseline
    combo_events = combo_df['target'].sum()
    combo_total = len(combo_df)
    baseline_events = df['target'].sum()
    baseline_total = len(df)

    # Chi-square test
    observed = [[combo_events, combo_total - combo_events],
                [baseline_events - combo_events, baseline_total - combo_total - (baseline_events - combo_events)]]

    try:
        chi2, p_value = stats.chi2_contingency(observed)[:2]
        print(f"\n{name}")
        print(f"  Chi-square p-value: {p_value:.4f}")
        if p_value < 0.001:
            print(f"  *** HIGHLY SIGNIFICANT (p < 0.001)")
        elif p_value < 0.01:
            print(f"  ** SIGNIFICANT (p < 0.01)")
        elif p_value < 0.05:
            print(f"  * SIGNIFICANT (p < 0.05)")
        else:
            print(f"  Not significant (p >= 0.05)")
    except:
        print(f"\n{name}: Could not compute significance")

print("\n" + "="*100)
print("CONCLUSION")
print("="*100)

if len(best_performers) > 0:
    top = best_performers.iloc[0]
    print(f"\nStrongest multiplicative effect: {top['combo']}")
    print(f"  - Shows {top['actual_lift']:.2f}x lift (model only predicts {top['current_model_lift']:.2f}x)")
    print(f"  - Multiplicative bonus: {top['improvement']:.2f}x")
    print(f"\nRecommendation: Consider adding multiplicative terms for combinations with improvement > 0.5x")
else:
    print("\nNo strong multiplicative effects detected.")
    print("Current additive model appears adequate for these signal combinations.")

# Save results
output_path = '/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/multiplicative_analysis_results.csv'
results_df.to_csv(output_path, index=False)
print(f"\nResults saved to: {output_path}")
