#!/usr/bin/env python3
"""Analyze revenue claims and recalculate with conservative assumptions."""
import sys
import pandas as pd
sys.path.insert(0, 'src')

from scoring import calculate_hmvi
from pricing import calculate_pricing
from config import TIER_MULTIPLIERS, assign_tier

# Load data
df = pd.read_csv('data/raw/tor_2023_24_faceoff_windows.csv')
print(f'Loaded {len(df)} windows from {df["game_id"].nunique()} games')
print()

# Score and price
df = calculate_hmvi(df, base_price=10000)
df = calculate_pricing(df, base_price=10000)

# Tier distribution
print('=== TIER DISTRIBUTION ===')
tier_counts = df['tier'].value_counts()
for tier in ['Standard', 'Elevated', 'Premium', 'Clutch', 'Iconic', 'Historic']:
    count = tier_counts.get(tier, 0)
    pct = count / len(df) * 100
    mult = TIER_MULTIPLIERS[tier]
    print(f'{tier:12s}: {count:4d} windows ({pct:5.1f}%) @ {mult}× multiplier')

print()
print('=== REVENUE CALCULATION (100% SELL-THROUGH) ===')
base_price = 10000
flat_revenue = len(df) * base_price
hmvi_revenue = df['final_price'].sum()
delta = hmvi_revenue - flat_revenue

print(f'Total windows: {len(df):,}')
print(f'Flat pricing:  ${flat_revenue:,.2f} ({len(df)} × ${base_price:,})')
print(f'HMVI pricing:  ${hmvi_revenue:,.2f}')
print(f'Delta:         ${delta:,.2f} (+{delta/flat_revenue*100:.1f}%)')
print()

# Check Historic tier
historic = df[df['tier'] == 'Historic']
print(f'=== HISTORIC TIER DETAIL ===')
print(f'Historic windows: {len(historic)}')
if len(historic) > 0:
    print(f'Historic revenue: ${historic["final_price"].sum():,.2f}')
    print(f'Avg Historic price: ${historic["final_price"].mean():,.2f}')
    print(f'Price range: ${historic["final_price"].min():,.2f} - ${historic["final_price"].max():,.2f}')
else:
    print('No Historic tier windows in this dataset')
print()

# Conservative scenarios
print('=== CONSERVATIVE REVENUE SCENARIOS ===')
print()

# Scenario 1: 80% sell-through
sell_through_80 = df.nlargest(int(len(df) * 0.80), 'hmvi_score')
hmvi_80 = sell_through_80['final_price'].sum()
flat_80 = len(sell_through_80) * base_price
print(f'80% Sell-Through (top {len(sell_through_80):,} windows):')
print(f'  HMVI: ${hmvi_80:,.2f}')
print(f'  Flat: ${flat_80:,.2f}')
print(f'  Delta: ${hmvi_80 - flat_80:,.2f} (+{(hmvi_80-flat_80)/flat_80*100:.1f}%)')
print()

# Scenario 2: 60% sell-through
sell_through_60 = df.nlargest(int(len(df) * 0.60), 'hmvi_score')
hmvi_60 = sell_through_60['final_price'].sum()
flat_60 = len(sell_through_60) * base_price
print(f'60% Sell-Through (top {len(sell_through_60):,} windows):')
print(f'  HMVI: ${hmvi_60:,.2f}')
print(f'  Flat: ${flat_60:,.2f}')
print(f'  Delta: ${hmvi_60 - flat_60:,.2f} (+{(hmvi_60-flat_60)/flat_60*100:.1f}%)')
print()

# Scenario 3: Remove Historic tier (cap at Iconic 6×)
df_no_historic = df.copy()
df_no_historic.loc[df_no_historic['tier'] == 'Historic', 'tier'] = 'Iconic'
df_no_historic.loc[df_no_historic['tier'] == 'Iconic', 'tier_multiplier'] = 6.0
df_no_historic['final_price'] = (
    base_price * df_no_historic['tier_multiplier'] *
    df_no_historic['context_premium'] * df_no_historic['visibility_adjustment'] *
    df_no_historic['demand_adjustment'] * df_no_historic['scarcity_multiplier'] *
    df_no_historic['category_multiplier']
).round(2)

hmvi_no_historic = df_no_historic['final_price'].sum()
print(f'100% Sell-Through, No Historic Tier (cap at 6× Iconic):')
print(f'  HMVI: ${hmvi_no_historic:,.2f}')
print(f'  Flat: ${flat_revenue:,.2f}')
print(f'  Delta: ${hmvi_no_historic - flat_revenue:,.2f} (+{(hmvi_no_historic-flat_revenue)/flat_revenue*100:.1f}%)')
print()

# Scenario 4: 80% sell-through + no Historic tier
sell_through_80_nh = df_no_historic.nlargest(int(len(df_no_historic) * 0.80), 'hmvi_score')
hmvi_80_nh = sell_through_80_nh['final_price'].sum()
print(f'80% Sell-Through + No Historic Tier:')
print(f'  HMVI: ${hmvi_80_nh:,.2f}')
print(f'  Flat: ${flat_80:,.2f}')
print(f'  Delta: ${hmvi_80_nh - flat_80:,.2f} (+{(hmvi_80_nh-flat_80)/flat_80*100:.1f}%)')
print()

# Check assumptions
print('=== ASSUMPTIONS BAKED IN ===')
print(f'• Games analyzed: {df["game_id"].nunique()} (full 82-game season)')
print(f'• Windows per game: {len(df) / df["game_id"].nunique():.1f} avg')
print(f'• Base price: ${base_price:,} per 30-second window')
print(f'• Tier multipliers: 1.0× (Standard) to 10.0× (Historic)')
print(f'• Playoff games in dataset: {df[df["playoff_game"] == True]["game_id"].nunique()}')
print(f'• Overtime windows: {df[df["overtime"] == True].shape[0]}')
print(f'• Elimination windows: {df[df["elimination_game"] == True].shape[0]}')
print()
print('NOTE: This is regular season data only. No playoff games included.')
print('The claimed $65M uplift appears to be based on regular season inventory.')
