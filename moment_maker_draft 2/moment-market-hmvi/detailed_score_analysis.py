#!/usr/bin/env python3
"""Deep dive into score distributions and multiplier impact."""
import sys
import pandas as pd
import numpy as np
sys.path.insert(0, 'src')

from scoring import calculate_hmvi
from pricing import calculate_pricing

# Load data
df = pd.read_csv('data/raw/tor_2023_24_faceoff_windows.csv')
df = calculate_hmvi(df, base_price=10000)
df = calculate_pricing(df, base_price=10000)

print('=== HMVI SCORE DISTRIBUTION ===')
print(f'Min score: {df["hmvi_score"].min():.2f}')
print(f'Max score: {df["hmvi_score"].max():.2f}')
print(f'Mean score: {df["hmvi_score"].mean():.2f}')
print(f'Median score: {df["hmvi_score"].median():.2f}')
print()
print('Score percentiles:')
for p in [50, 75, 90, 95, 99, 99.9]:
    val = df["hmvi_score"].quantile(p/100)
    print(f'  {p:5.1f}th percentile: {val:.2f}')
print()

# Show top 20 highest scores
print('=== TOP 20 HIGHEST SCORED WINDOWS ===')
top20 = df.nlargest(20, 'hmvi_score')[['game_id', 'period', 'minutes_remaining',
                                        'score_state', 'overtime', 'playoff_game',
                                        'hmvi_score', 'tier', 'final_price']]
print(top20.to_string(index=False))
print()

# Check price adjustments beyond tier multiplier
print('=== PRICE MULTIPLIER ANALYSIS ===')
df['effective_multiplier'] = df['final_price'] / 10000
print(f'Tier multipliers only: 1.5× (Elevated) to 2.5× (Premium)')
print(f'Actual price range: {df["final_price"].min():.2f} - {df["final_price"].max():.2f}')
print(f'Effective multiplier range: {df["effective_multiplier"].min():.2f}× - {df["effective_multiplier"].max():.2f}×')
print()

print('Additional multipliers being applied:')
print(f'  Context premium: {df["context_premium"].min():.2f} - {df["context_premium"].max():.2f}')
print(f'  Visibility adj: {df["visibility_adjustment"].min():.2f} - {df["visibility_adjustment"].max():.2f}')
print(f'  Demand adj: {df["demand_adjustment"].min():.2f} - {df["demand_adjustment"].max():.2f}')
print(f'  Scarcity mult: {df["scarcity_multiplier"].min():.2f} - {df["scarcity_multiplier"].max():.2f}')
print(f'  Category mult: {df["category_multiplier"].min():.2f} - {df["category_multiplier"].max():.2f}')
print()

# Calculate revenue contribution by tier
print('=== REVENUE BREAKDOWN BY TIER ===')
tier_summary = df.groupby('tier').agg({
    'hmvi_score': 'count',
    'final_price': ['sum', 'mean']
}).round(2)
tier_summary.columns = ['count', 'revenue', 'avg_price']
tier_summary['pct_inventory'] = (tier_summary['count'] / len(df) * 100).round(1)
tier_summary['pct_revenue'] = (tier_summary['revenue'] / df['final_price'].sum() * 100).round(1)
print(tier_summary)
print()

# Compare to flat pricing
flat_base = 10000
print('=== WHY NO HIGH TIERS? ===')
print(f'HMVI score required for Clutch (4×): 66+')
print(f'HMVI score required for Iconic (6×): 81+')
print(f'HMVI score required for Historic (10×): 93+')
print()
print(f'Highest score achieved: {df["hmvi_score"].max():.2f}')
print(f'Windows scoring 66+: {(df["hmvi_score"] >= 66).sum()}')
print(f'Windows scoring 81+: {(df["hmvi_score"] >= 81).sum()}')
print(f'Windows scoring 93+: {(df["hmvi_score"] >= 93).sum()}')
print()
print('REGULAR SEASON DATA LIMITATIONS:')
print(f'• No playoff games (playoff_game adds +6 to leverage)')
print(f'• No overtime (OT adds +6 to leverage, +4 to scarcity)')
print(f'• No elimination games (adds +6 to leverage, +2 to scarcity)')
print()
print('These flags alone would add 12-18 points to qualifying windows.')
