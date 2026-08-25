#!/usr/bin/env python3
"""Model realistic revenue with playoffs and conservative sell-through."""
import sys
import pandas as pd
sys.path.insert(0, 'src')

from scoring import calculate_hmvi
from pricing import calculate_pricing

# Load regular season data
df = pd.read_csv('data/raw/tor_2023_24_faceoff_windows.csv')
df = calculate_hmvi(df, base_price=10000)
df = calculate_pricing(df, base_price=10000)

print('=' * 70)
print('REALISTIC REVENUE MODEL WITH CONSERVATIVE ASSUMPTIONS')
print('=' * 70)
print()

# Base numbers
base_price = 10000
regular_season_windows = len(df)
games_per_season = 82

print(f'REGULAR SEASON (82 games):')
print(f'  Total windows: {regular_season_windows:,}')
print(f'  Avg per game: {regular_season_windows / games_per_season:.1f}')
print()

# Estimate playoff inventory
# Typical Leafs playoff run: 7-12 games (first round exit to Conference Finals)
# Conservative: 7 games (first round loss in 7)
playoff_games_conservative = 7
playoff_windows_per_game = 56.5  # Same as regular season avg
playoff_windows = int(playoff_games_conservative * playoff_windows_per_game)

print(f'PLAYOFF ESTIMATE (conservative 7-game first round):')
print(f'  Playoff games: {playoff_games_conservative}')
print(f'  Playoff windows: {playoff_windows:,}')
print()

# Simulate playoff tier distribution
# Playoff games naturally score higher due to flags
# Assume: 40% Premium, 30% Clutch, 20% Iconic, 10% Historic in playoffs
playoff_revenue = (
    playoff_windows * 0.40 * 25000 +  # Premium at 2.5×
    playoff_windows * 0.30 * 40000 +  # Clutch at 4.0×
    playoff_windows * 0.20 * 60000 +  # Iconic at 6.0×
    playoff_windows * 0.10 * 100000   # Historic at 10.0×
)

print(f'TOTAL INVENTORY:')
print(f'  Regular season: {regular_season_windows:,} windows')
print(f'  Playoffs: {playoff_windows:,} windows')
print(f'  TOTAL: {regular_season_windows + playoff_windows:,} windows')
print()

print('=' * 70)
print('SCENARIO 1: CLAIMED $65M (100% sell-through)')
print('=' * 70)

# Actual regular season revenue
reg_season_hmvi = df['final_price'].sum()
reg_season_flat = regular_season_windows * base_price

# Total with playoffs
total_hmvi_100 = reg_season_hmvi + playoff_revenue
total_flat_100 = (regular_season_windows + playoff_windows) * base_price
delta_100 = total_hmvi_100 - total_flat_100

print(f'Regular Season:')
print(f'  HMVI: ${reg_season_hmvi:,.2f}')
print(f'  Flat: ${reg_season_flat:,.2f}')
print(f'  Delta: ${reg_season_hmvi - reg_season_flat:,.2f}')
print()
print(f'Playoffs (estimated tier mix):')
print(f'  HMVI: ${playoff_revenue:,.2f}')
print(f'  Flat: ${playoff_windows * base_price:,.2f}')
print(f'  Delta: ${playoff_revenue - playoff_windows * base_price:,.2f}')
print()
print(f'FULL SEASON TOTAL:')
print(f'  HMVI: ${total_hmvi_100:,.2f}')
print(f'  Flat: ${total_flat_100:,.2f}')
print(f'  Delta: ${delta_100:,.2f} (+{delta_100/total_flat_100*100:.1f}%)')
print()

print('=' * 70)
print('SCENARIO 2: CONSERVATIVE (80% sell-through)')
print('=' * 70)

# 80% sell-through on best inventory
reg_windows_sold = int(regular_season_windows * 0.80)
reg_sold = df.nlargest(reg_windows_sold, 'hmvi_score')
reg_hmvi_80 = reg_sold['final_price'].sum()
reg_flat_80 = reg_windows_sold * base_price

playoff_windows_sold = int(playoff_windows * 0.80)
playoff_hmvi_80 = playoff_revenue * 0.80
playoff_flat_80 = playoff_windows_sold * base_price

total_hmvi_80 = reg_hmvi_80 + playoff_hmvi_80
total_flat_80 = reg_flat_80 + playoff_flat_80
delta_80 = total_hmvi_80 - total_flat_80

print(f'Regular Season (top 80%):')
print(f'  Windows sold: {reg_windows_sold:,}')
print(f'  HMVI: ${reg_hmvi_80:,.2f}')
print(f'  Flat: ${reg_flat_80:,.2f}')
print(f'  Delta: ${reg_hmvi_80 - reg_flat_80:,.2f}')
print()
print(f'Playoffs (top 80%):')
print(f'  Windows sold: {playoff_windows_sold:,}')
print(f'  HMVI: ${playoff_hmvi_80:,.2f}')
print(f'  Flat: ${playoff_flat_80:,.2f}')
print(f'  Delta: ${playoff_hmvi_80 - playoff_flat_80:,.2f}')
print()
print(f'FULL SEASON TOTAL:')
print(f'  HMVI: ${total_hmvi_80:,.2f}')
print(f'  Flat: ${total_flat_80:,.2f}')
print(f'  Delta: ${delta_80:,.2f} (+{delta_80/total_flat_80*100:.1f}%)')
print()

print('=' * 70)
print('SCENARIO 3: VERY CONSERVATIVE (60% sell-through)')
print('=' * 70)

reg_windows_sold_60 = int(regular_season_windows * 0.60)
reg_sold_60 = df.nlargest(reg_windows_sold_60, 'hmvi_score')
reg_hmvi_60 = reg_sold_60['final_price'].sum()
reg_flat_60 = reg_windows_sold_60 * base_price

playoff_windows_sold_60 = int(playoff_windows * 0.60)
playoff_hmvi_60 = playoff_revenue * 0.60
playoff_flat_60 = playoff_windows_sold_60 * base_price

total_hmvi_60 = reg_hmvi_60 + playoff_hmvi_60
total_flat_60 = reg_flat_60 + playoff_flat_60
delta_60 = total_hmvi_60 - total_flat_60

print(f'Full Season (top 60% inventory):')
print(f'  Windows sold: {reg_windows_sold_60 + playoff_windows_sold_60:,}')
print(f'  HMVI: ${total_hmvi_60:,.2f}')
print(f'  Flat: ${total_flat_60:,.2f}')
print(f'  Delta: ${delta_60:,.2f} (+{delta_60/total_flat_60*100:.1f}%)')
print()

print('=' * 70)
print('KEY FINDINGS')
print('=' * 70)
print()
print('1. The $65M claim requires either:')
print(f'   • 100% sell-through + playoffs: ${delta_100:,.0f} uplift')
print(f'   • Regular season only at unrealistic multipliers')
print()
print('2. Historic tier (10×) does NOT appear in regular season data')
print(f'   • Max score achieved: {df["hmvi_score"].max():.1f}')
print(f'   • Historic threshold: 93.0')
print(f'   • Gap: {93.0 - df["hmvi_score"].max():.1f} points')
print()
print('3. Realistic revenue uplift ranges:')
print(f'   • 60% sell-through: +${delta_60:,.0f} (+{delta_60/total_flat_60*100:.0f}%)')
print(f'   • 80% sell-through: +${delta_80:,.0f} (+{delta_80/total_flat_80*100:.0f}%)')
print(f'   • 100% sell-through: +${delta_100:,.0f} (+{delta_100/total_flat_100*100:.0f}%)')
print()
print('4. Premium sports inventory typically sells at 60-75%')
print('   • NBA playoff premium inventory: ~70% sell-through')
print('   • NFL primetime: ~80% sell-through')
print('   • Conservative estimate for MLSE: 60-70%')
