"""
Test momentum and velocity features for HMVI prediction improvement.

Features tested:
1. Shot velocity: shots_last_30 / shots_last_60 (acceleration)
2. Pressure sustained: attempts_last_30 AND attempts_prior_30 both high
3. Score momentum: recent_goal in last 2 min
4. Shift fatigue: high event density suggests fresh lines
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, precision_recall_curve
import warnings
warnings.filterwarnings('ignore')

# Load data
print("Loading data...")
df = pd.read_csv('/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/data/validation/nhl_realistic_scored.csv')
print(f"Loaded {len(df):,} rows")

# Target variable
target = 'high_value_event_next_30_sec'

# Check data quality
print(f"\nTarget distribution:")
print(df[target].value_counts())
print(f"Target rate: {df[target].mean():.3%}")

# Sort by game and time to create rolling windows
df = df.sort_values(['game_id', 'period', 'seconds_elapsed']).reset_index(drop=True)

# Convert period to numeric (1, 2, 3, 4 for OT, 5 for 2OT, etc.)
period_map = {'1': 1, '2': 2, '3': 3, 'OT': 4, '2OT': 5, '3OT': 6, '4OT': 7}
df['period_numeric'] = df['period'].astype(str).map(period_map).fillna(df['period']).astype(int)

print("\nCreating momentum features...")

# Feature 1: Shot velocity (acceleration)
# Calculate shots in previous 30-60 second window
df['shots_prior_30_sec'] = df.groupby(['game_id', 'team'])['shots_last_30_sec'].shift(1).fillna(0)
df['shot_velocity'] = np.where(
    df['shots_prior_30_sec'] > 0,
    df['shots_last_30_sec'] / (df['shots_prior_30_sec'] + 0.1),  # Add small constant to avoid division by zero
    df['shots_last_30_sec']
)

# Feature 2: Pressure sustained (attempts high in both windows)
df['attempts_prior_30_sec'] = df.groupby(['game_id', 'team'])['shot_attempts_last_30_sec'].shift(1).fillna(0)
# Define "high" as above 75th percentile
attempts_threshold = df['shot_attempts_last_30_sec'].quantile(0.75)
df['pressure_sustained'] = (
    (df['shot_attempts_last_30_sec'] >= attempts_threshold) &
    (df['attempts_prior_30_sec'] >= attempts_threshold)
).astype(int)

# Feature 3: Score momentum (recent goal in last 2 minutes)
# Check if any goal happened in last 120 seconds (2 minutes) for this team
# Use a simpler approach: look back over previous rows
def get_recent_goals(group):
    return group['is_goal'].rolling(window=4, min_periods=1).sum().shift(1).fillna(0)

df['recent_goal_last_2min'] = df.groupby(['game_id', 'team'], group_keys=False).apply(get_recent_goals).values

# Feature 4: Shift fatigue (event density)
# Events per second in last 30 seconds - approximated by counting recent events
def get_event_density(group):
    return group['event_type'].rolling(window=10, min_periods=1).count().shift(1).fillna(0)

df['event_density'] = df.groupby(['game_id'], group_keys=False).apply(get_event_density).values

# High density = top quartile
density_threshold = df['event_density'].quantile(0.75)
df['high_event_density'] = (df['event_density'] >= density_threshold).astype(int)

print("\nFeature summary:")
print(f"Shot velocity: mean={df['shot_velocity'].mean():.2f}, std={df['shot_velocity'].std():.2f}")
print(f"Pressure sustained: {df['pressure_sustained'].sum():,} events ({df['pressure_sustained'].mean():.1%})")
print(f"Recent goal (2min): {df['recent_goal_last_2min'].sum():,} events")
print(f"High event density: {df['high_event_density'].sum():,} events ({df['high_event_density'].mean():.1%})")

# Define baseline features (existing features)
baseline_features = [
    'period_numeric',
    'minutes_remaining',
    'score_diff_for_team',
    'shots_last_30_sec',
    'shot_attempts_last_30_sec',
    'goals_last_30_sec',
    'high_danger_chances_last_30_sec',
    'is_shot',
    'is_goal'
]

# Add categorical encoding
df['strength_pp'] = (df['strength_state'].str.contains('5v4')).astype(int)
df['strength_pk'] = (df['strength_state'].str.contains('4v5')).astype(int)
df['score_tied'] = (df['score_state'] == 'tied').astype(int)
df['score_close'] = (df['score_state'].isin(['tied', 'one_goal'])).astype(int)

baseline_features.extend(['strength_pp', 'strength_pk', 'score_tied', 'score_close'])

# New momentum features
momentum_features = [
    'shot_velocity',
    'pressure_sustained',
    'recent_goal_last_2min',
    'high_event_density'
]

# Remove rows with missing target
df_clean = df[df[target].notna()].copy()
print(f"\nAfter removing missing targets: {len(df_clean):,} rows")

# Split data
X_baseline = df_clean[baseline_features].fillna(0)
X_momentum = df_clean[baseline_features + momentum_features].fillna(0)
y = df_clean[target]

# Train/test split (80/20)
X_base_train, X_base_test, y_train, y_test = train_test_split(
    X_baseline, y, test_size=0.2, random_state=42, stratify=y
)

X_mom_train, X_mom_test, _, _ = train_test_split(
    X_momentum, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\nTrain set: {len(X_base_train):,} | Test set: {len(X_base_test):,}")

# Train baseline model
print("\nTraining baseline model...")
baseline_model = GradientBoostingClassifier(
    n_estimators=100,
    max_depth=5,
    learning_rate=0.1,
    random_state=42
)
baseline_model.fit(X_base_train, y_train)

# Train momentum-enhanced model
print("Training momentum-enhanced model...")
momentum_model = GradientBoostingClassifier(
    n_estimators=100,
    max_depth=5,
    learning_rate=0.1,
    random_state=42
)
momentum_model.fit(X_mom_train, y_train)

# Evaluate models
baseline_pred = baseline_model.predict_proba(X_base_test)[:, 1]
momentum_pred = momentum_model.predict_proba(X_mom_test)[:, 1]

baseline_auc = roc_auc_score(y_test, baseline_pred)
momentum_auc = roc_auc_score(y_test, momentum_pred)

print(f"\n{'='*60}")
print("MODEL PERFORMANCE")
print(f"{'='*60}")
print(f"Baseline AUC:  {baseline_auc:.4f}")
print(f"Momentum AUC:  {momentum_auc:.4f}")
print(f"AUC Improvement: {momentum_auc - baseline_auc:.4f} ({((momentum_auc/baseline_auc - 1) * 100):.2f}%)")

# Lift analysis - top 10% of predictions
def calculate_lift(y_true, y_pred, percentile=90):
    threshold = np.percentile(y_pred, percentile)
    top_decile = y_pred >= threshold
    lift = y_true[top_decile].mean() / y_true.mean()
    return lift, y_true[top_decile].mean()

baseline_lift, baseline_rate = calculate_lift(y_test.values, baseline_pred)
momentum_lift, momentum_rate = calculate_lift(y_test.values, momentum_pred)

print(f"\n{'='*60}")
print("LIFT ANALYSIS (Top 10% predictions)")
print(f"{'='*60}")
print(f"Baseline:  {baseline_lift:.2f}x lift (event rate: {baseline_rate:.1%})")
print(f"Momentum:  {momentum_lift:.2f}x lift (event rate: {momentum_rate:.1%})")
print(f"Lift Improvement: {momentum_lift - baseline_lift:.2f}x ({((momentum_lift/baseline_lift - 1) * 100):.1f}%)")

# Feature importance for momentum model
print(f"\n{'='*60}")
print("FEATURE IMPORTANCE (Top 15)")
print(f"{'='*60}")
feature_names = baseline_features + momentum_features
importances = momentum_model.feature_importances_
feature_importance = pd.DataFrame({
    'feature': feature_names,
    'importance': importances
}).sort_values('importance', ascending=False)

for idx, row in feature_importance.head(15).iterrows():
    is_momentum = row['feature'] in momentum_features
    marker = " [MOMENTUM]" if is_momentum else ""
    print(f"{row['feature']:30s} {row['importance']:.4f}{marker}")

# Analyze each momentum feature individually
print(f"\n{'='*60}")
print("INDIVIDUAL MOMENTUM FEATURE ANALYSIS")
print(f"{'='*60}")

results = []

for feature in momentum_features:
    # Train model with baseline + single momentum feature
    X_single_train = X_base_train.copy()
    X_single_test = X_base_test.copy()
    X_single_train[feature] = X_mom_train[feature]
    X_single_test[feature] = X_mom_test[feature]

    model = GradientBoostingClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42
    )
    model.fit(X_single_train, y_train)
    pred = model.predict_proba(X_single_test)[:, 1]

    auc = roc_auc_score(y_test, pred)
    lift, rate = calculate_lift(y_test.values, pred)

    auc_improvement = auc - baseline_auc
    lift_improvement = lift - baseline_lift

    print(f"\n{feature}:")
    print(f"  AUC: {auc:.4f} (Δ{auc_improvement:+.4f})")
    print(f"  Lift: {lift:.2f}x (Δ{lift_improvement:+.2f}x)")
    print(f"  Top 10% event rate: {rate:.1%}")

    # Check if viable (positive lift improvement, which is more important than AUC for this use case)
    viable = lift_improvement > 0

    results.append({
        'feature': feature,
        'auc': auc,
        'auc_improvement': auc_improvement,
        'lift': lift,
        'lift_improvement': lift_improvement,
        'viable': viable
    })

    print(f"  Viable: {'YES' if viable else 'NO'}")

# Correlation with target for momentum features
print(f"\n{'='*60}")
print("MOMENTUM FEATURE CORRELATIONS WITH TARGET")
print(f"{'='*60}")

for feature in momentum_features:
    correlation = df_clean[feature].corr(df_clean[target])
    print(f"{feature:30s} {correlation:.4f}")

# Summary recommendations
print(f"\n{'='*60}")
print("RECOMMENDATIONS")
print(f"{'='*60}")

viable_features = [r for r in results if r['viable']]
if viable_features:
    print(f"\nViable features ({len(viable_features)}/{len(momentum_features)}):")
    for r in sorted(viable_features, key=lambda x: x['lift_improvement'], reverse=True):
        print(f"  - {r['feature']}: +{r['lift_improvement']:.2f}x lift improvement")
else:
    print("\nNo momentum features show positive improvement.")

not_viable = [r for r in results if not r['viable']]
if not_viable:
    print(f"\nNot recommended ({len(not_viable)}/{len(momentum_features)}):")
    for r in sorted(not_viable, key=lambda x: x['lift_improvement']):
        print(f"  - {r['feature']}: {r['lift_improvement']:.2f}x lift change")

print(f"\nOverall momentum feature set: {'+' if momentum_lift > baseline_lift else ''}{momentum_lift - baseline_lift:.2f}x lift improvement")

# Test with only viable features
if viable_features:
    print(f"\n{'='*60}")
    print("TESTING WITH ONLY VIABLE FEATURES")
    print(f"{'='*60}")

    viable_feature_names = [r['feature'] for r in viable_features]
    X_viable_train = X_base_train.copy()
    X_viable_test = X_base_test.copy()

    for feat in viable_feature_names:
        X_viable_train[feat] = X_mom_train[feat]
        X_viable_test[feat] = X_mom_test[feat]

    viable_model = GradientBoostingClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42
    )
    viable_model.fit(X_viable_train, y_train)
    viable_pred = viable_model.predict_proba(X_viable_test)[:, 1]

    viable_auc = roc_auc_score(y_test, viable_pred)
    viable_lift, viable_rate = calculate_lift(y_test.values, viable_pred)

    print(f"\nViable features: {', '.join(viable_feature_names)}")
    print(f"AUC: {viable_auc:.4f} (Δ{viable_auc - baseline_auc:+.4f})")
    print(f"Lift: {viable_lift:.2f}x (Δ{viable_lift - baseline_lift:+.2f}x)")
    print(f"Top 10% event rate: {viable_rate:.1%}")

# Save results
results_df = pd.DataFrame(results)
output_path = '/Users/Arica.Ng@MLSE.com/moment_maker_draft/moment-market-hmvi/momentum_feature_results.csv'
results_df.to_csv(output_path, index=False)
print(f"\nResults saved to: {output_path}")

print("\nDone!")
