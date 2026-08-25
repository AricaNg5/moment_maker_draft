"""
Generate 30-second timer-based DED board ad windows.

DED boards rotate every 30 seconds on a timer throughout the game, independent of game events.
This script generates these time-based windows and scores them based on what happens during each window.

Hockey game structure:
- 3 periods of 20 minutes each (game clock counts DOWN from 20:00 to 0:00)
- 40 windows per period (20 minutes × 2 windows/minute)
- 120 windows per regulation game
- Additional windows for overtime if applicable
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta


def generate_game_windows(game_id, periods=3, include_overtime=False):
    """
    Generate all 30-second windows for a game based on game clock.

    Args:
        game_id: Unique game identifier
        periods: Number of regulation periods (default 3)
        include_overtime: Whether to include overtime period

    Returns:
        DataFrame with one row per 30-second window
    """
    windows = []

    for period in range(1, periods + 1):
        # Game clock counts DOWN from 20:00 to 0:00
        # First window: 20:00 to 19:30
        windows.append({
            'game_id': game_id,
            'period': period,
            'window_start': "20:00",
            'window_end': "19:30",
            'minutes_remaining': 20.0,
            'window_duration_sec': 30
        })

        # Remaining windows in 30-second intervals
        for minutes in range(19, 0, -1):
            # First half (e.g., 19:30 to 19:00)
            windows.append({
                'game_id': game_id,
                'period': period,
                'window_start': f"{minutes}:30",
                'window_end': f"{minutes}:00",
                'minutes_remaining': minutes + 0.5,
                'window_duration_sec': 30
            })

            # Second half (e.g., 19:00 to 18:30)
            window_end = f"{minutes-1}:30" if minutes > 1 else "0:30"
            windows.append({
                'game_id': game_id,
                'period': period,
                'window_start': f"{minutes}:00",
                'window_end': window_end,
                'minutes_remaining': float(minutes),
                'window_duration_sec': 30
            })

        # Last 30 seconds of period (0:30 to 0:00)
        windows.append({
            'game_id': game_id,
            'period': period,
            'window_start': "0:30",
            'window_end': "0:00",
            'minutes_remaining': 0.5,
            'window_duration_sec': 30
        })

    # Overtime (if applicable) - typically 5 minutes
    if include_overtime:
        period = 4  # OT period
        for minutes in range(5, 0, -1):
            for seconds in [30, 0]:
                if minutes == 5 and seconds == 30:
                    window_start = "5:00"
                    window_end = "4:30"
                    minutes_remaining = 5.0
                elif seconds == 30:
                    window_start = f"{minutes}:30"
                    window_end = f"{minutes}:00"
                    minutes_remaining = minutes + 0.5
                else:
                    window_start = f"{minutes}:00"
                    if minutes == 1:
                        window_end = "0:30"
                    else:
                        window_end = f"{minutes-1}:30"
                    minutes_remaining = float(minutes)

                windows.append({
                    'game_id': game_id,
                    'period': period,
                    'window_start': window_start,
                    'window_end': window_end,
                    'minutes_remaining': minutes_remaining,
                    'window_duration_sec': 30,
                    'overtime': True
                })

        # Last window
        windows.append({
            'game_id': game_id,
            'period': 4,
            'window_start': "0:30",
            'window_end': "0:00",
            'minutes_remaining': 0.5,
            'window_duration_sec': 30,
            'overtime': True
        })

    return pd.DataFrame(windows)


def enrich_windows_with_game_state(windows_df, play_by_play_df):
    """
    Enrich time-based windows with game state and events that occurred during each window.

    For each 30-second window, determine:
    - Score differential
    - Strength state (even, power play, etc.)
    - Events that occurred (shots, goals, penalties)
    - Players on ice

    Args:
        windows_df: DataFrame of 30-second windows
        play_by_play_df: Play-by-play event data with timestamps

    Returns:
        Enriched windows DataFrame
    """
    # This would join play-by-play events to windows based on timing
    # For now, return windows with placeholder columns

    enriched = windows_df.copy()

    # Add placeholder columns that will be populated from play-by-play data
    enriched['score_diff'] = 0
    enriched['strength_state'] = 'even'
    enriched['shots_in_window'] = 0
    enriched['goals_in_window'] = 0
    enriched['high_danger_chances'] = 0
    enriched['penalties_in_window'] = 0
    enriched['faceoffs_in_window'] = 0
    enriched['zone_time_offensive_pct'] = 50.0
    enriched['star_player_on_ice'] = False
    enriched['overtime'] = enriched.get('overtime', False)

    return enriched


def convert_faceoff_data_to_windows(faceoff_df):
    """
    Convert existing faceoff-based data to time-based windows.

    This is a bridge function to migrate existing faceoff data to the new time-based model.
    Each faceoff event will be assigned to its corresponding 30-second window.

    Args:
        faceoff_df: DataFrame with faceoff-based windows

    Returns:
        DataFrame with time-based windows
    """
    if faceoff_df is None or len(faceoff_df) == 0:
        return None

    df = faceoff_df.copy()

    # Determine which 30-second window each faceoff belongs to
    # Round minutes_remaining to nearest 0.5 minute
    if 'minutes_remaining' in df.columns:
        df['window_minutes'] = (df['minutes_remaining'] * 2).round() / 2
        df['window_start_minutes'] = df['window_minutes']
        df['window_end_minutes'] = df['window_minutes'] - 0.5

    # Group by game, period, and window to aggregate events
    if 'game_id' in df.columns and 'period' in df.columns:
        group_cols = ['game_id', 'period', 'window_minutes']

        # Aggregate events within each window
        window_agg = df.groupby(group_cols).agg({
            'is_shot': 'sum',
            'is_goal': 'sum',
            'high_value_event_next_30_sec': 'max',
            'score_diff': 'first',  # Take first value (should be consistent within window)
            'strength_state': 'first',
            'star_player_on_ice': 'max',
            'overtime': 'max',
        }).reset_index()

        window_agg.rename(columns={
            'is_shot': 'shots_in_window',
            'is_goal': 'goals_in_window',
            'window_minutes': 'minutes_remaining'
        }, inplace=True)

        return window_agg

    return df


def main():
    """Generate time-based windows for all games."""

    # Example: Generate windows for a single game
    game_id = "2023020001"
    windows = generate_game_windows(game_id, periods=3, include_overtime=False)

    print(f"Generated {len(windows)} windows for game {game_id}")
    print(f"\nFirst few windows:")
    print(windows.head(10))
    print(f"\nLast few windows:")
    print(windows.tail(10))
    print(f"\nWindows per period: {len(windows) / 3:.0f}")

    # Save to CSV
    output_dir = Path(__file__).parent.parent / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"time_based_windows_{game_id}.csv"
    windows.to_csv(output_file, index=False)
    print(f"\nSaved to: {output_file}")

    # With overtime
    windows_ot = generate_game_windows(game_id + "_OT", periods=3, include_overtime=True)
    print(f"\n\nWith overtime: {len(windows_ot)} total windows")
    print(f"Regulation: {len(windows)} windows")
    print(f"Overtime: {len(windows_ot) - len(windows)} windows")


if __name__ == "__main__":
    main()
