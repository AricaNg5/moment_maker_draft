#!/usr/bin/env python3
"""Select 10 windows for quick validation labeling.

Stratified sampling: 2 from each period + 4 high-leverage moments.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import random

def select_validation_windows(data_path: str, n_windows: int = 10, output_path: str = "windows_to_label.csv"):
    """Select windows for labeling using stratified sampling."""

    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path)

    if 'game_date' in df.columns:
        df['game_date'] = pd.to_datetime(df['game_date'])
        df = df.sort_values('game_date', ascending=False)

    # Filter to one recent game
    if 'game_id' in df.columns:
        recent_game = df['game_id'].iloc[0]
        df = df[df['game_id'] == recent_game].copy()
        print(f"Selected most recent game: {recent_game}")

    selected = []

    # 2 from Period 1
    p1 = df[df['period'] == '1']
    if len(p1) >= 2:
        selected.extend(p1.sample(2).to_dict('records'))

    # 2 from Period 2
    p2 = df[df['period'] == '2']
    if len(p2) >= 2:
        selected.extend(p2.sample(2).to_dict('records'))

    # 2 from Period 3 (routine)
    p3 = df[(df['period'] == '3') & (df['minutes_remaining'] > 5)]
    if len(p3) >= 2:
        selected.extend(p3.sample(2).to_dict('records'))

    # 4 high-leverage (Period 3, final 5 min, close game)
    high_leverage = df[
        (df['period'] == '3') &
        (df['minutes_remaining'] <= 5) &
        (df['score_state'].isin(['tied', 'one_goal']))
    ]
    if len(high_leverage) >= 4:
        selected.extend(high_leverage.sample(4).to_dict('records'))
    elif len(high_leverage) > 0:
        # Take what we can get
        selected.extend(high_leverage.sample(min(len(high_leverage), 4)).to_dict('records'))
        # Fill remaining from any P3
        remaining = 4 - len(high_leverage)
        p3_any = df[df['period'] == '3']
        selected.extend(p3_any.sample(remaining).to_dict('records'))

    # Create output dataframe
    output_df = pd.DataFrame(selected)

    # Add labeling columns
    output_df['visibility_seconds'] = ''
    output_df['replay_occurred'] = ''
    output_df['brand_safety'] = ''
    output_df['camera_quality'] = ''
    output_df['notes'] = ''
    output_df['sponsor_value_delivered'] = ''

    # Select key columns for labeling
    key_cols = ['game_id', 'game_date', 'team', 'opponent', 'period',
                'minutes_remaining', 'score_state', 'strength_state']

    label_cols = ['visibility_seconds', 'replay_occurred', 'brand_safety',
                  'camera_quality', 'notes', 'sponsor_value_delivered']

    available_key_cols = [c for c in key_cols if c in output_df.columns]
    output_cols = available_key_cols + label_cols

    output_df = output_df[output_cols].reset_index(drop=True)
    output_df.index.name = 'window_id'

    # Save
    output_df.to_csv(output_path)
    print(f"\n✅ Selected {len(output_df)} windows for labeling")
    print(f"✅ Saved to: {output_path}")
    print(f"\nBreakdown:")
    print(f"  Period 1: {(output_df['period'] == '1').sum()} windows")
    print(f"  Period 2: {(output_df['period'] == '2').sum()} windows")
    print(f"  Period 3: {(output_df['period'] == '3').sum()} windows")
    print(f"\nNext: Open {output_path} and label by watching video")

    return output_df


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Select windows for video labeling')
    parser.add_argument('data_path', help='Path to scored windows CSV')
    parser.add_argument('--n-windows', type=int, default=10,
                        help='Number of windows to select (default 10)')
    parser.add_argument('--output', '-o', default='windows_to_label.csv',
                        help='Output CSV path')
    args = parser.parse_args()

    select_validation_windows(args.data_path, args.n_windows, args.output)
