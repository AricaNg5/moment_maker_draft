"""
Convert existing faceoff-based data to time-based 30-second windows.

This script:
1. Loads existing faceoff-based play-by-play data
2. Generates time-based 30-second windows
3. Maps events from faceoffs to their corresponding time windows
4. Aggregates multiple events within the same window
5. Scores the windows using the existing HMVI model
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from generate_time_based_windows import generate_game_windows


def map_event_to_window(minutes_remaining, period):
    """
    Determine which 30-second window an event belongs to.

    Windows are:
    20:00-19:30, 19:30-19:00, 19:00-18:30, ... 1:00-0:30, 0:30-0:00

    Args:
        minutes_remaining: Time remaining in period (e.g., 18.75 for 18:45)
        period: Period number

    Returns:
        Tuple of (window_start_minutes, window_end_minutes, window_label)
    """
    # Round down to nearest 0.5 minute to get window start
    window_start = np.floor(minutes_remaining * 2) / 2

    # Special case for exactly 20:00
    if minutes_remaining == 20.0:
        window_start = 20.0

    window_end = window_start - 0.5

    # Format as time strings
    start_min = int(window_start)
    start_sec = int((window_start % 1) * 60)
    end_min = int(window_end)
    end_sec = int((window_end % 1) * 60)

    window_label = f"P{period} {start_min}:{start_sec:02d}-{end_min}:{end_sec:02d}"

    return window_start, window_end, window_label


def aggregate_events_to_windows(events_df):
    """
    Aggregate play-by-play events into 30-second windows.

    Args:
        events_df: DataFrame with faceoff/event data including:
            - game_id
            - period
            - minutes_remaining
            - Various event columns (shots, goals, etc.)

    Returns:
        DataFrame with one row per 30-second window, aggregated events
    """
    if events_df is None or len(events_df) == 0:
        return None

    df = events_df.copy()

    # Map each event to its window
    df['window_start'], df['window_end'], df['window_label'] = zip(
        *df.apply(lambda row: map_event_to_window(
            row.get('minutes_remaining', 0),
            row.get('period', 1)
        ), axis=1)
    )

    # Group by game, period, and window
    group_cols = ['game_id', 'period', 'window_start', 'window_end']

    # Define aggregation functions for each column
    agg_dict = {
        'window_label': 'first',
    }

    # Event counts (sum within window)
    event_cols = [
        'is_shot', 'is_goal', 'shots_last_30_sec', 'goals_last_30_sec',
        'high_danger_chances_last_30_sec', 'high_value_event_next_30_sec'
    ]
    for col in event_cols:
        if col in df.columns:
            agg_dict[col] = 'sum'

    # Game state (take most recent value within window)
    state_cols = [
        'score_diff', 'score_state', 'strength_state', 'faceoff_zone',
        'star_player_on_ice', 'top_line_on_ice', 'overtime', 'playoff_game'
    ]
    for col in state_cols:
        if col in df.columns:
            agg_dict[col] = 'last'  # Use last event's state

    # Metadata (take first)
    meta_cols = [
        'game_date', 'team', 'opponent', 'day_of_week', 'saturday_night',
        'rivalry_game', 'national_broadcast', 'home_or_away'
    ]
    for col in meta_cols:
        if col in df.columns:
            agg_dict[col] = 'first'

    # Numeric scores/probabilities (take max or mean as appropriate)
    numeric_score_cols = [
        'visibility_score', 'replay_likelihood'
    ]
    for col in numeric_score_cols:
        if col in df.columns:
            agg_dict[col] = 'mean'

    # Categorical scores (take most common)
    categorical_score_cols = [
        'crowd_intensity', 'demand_level', 'brand_safety_risk',
        'sponsor_demand_level', 'expected_viewership_tier'
    ]
    for col in categorical_score_cols:
        if col in df.columns:
            agg_dict[col] = lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0]

    # Aggregate
    windows = df.groupby(group_cols, as_index=False).agg(agg_dict)

    # Rename columns to reflect they're window-level aggregates
    rename_map = {
        'is_shot': 'shots_in_window',
        'is_goal': 'goals_in_window',
        'shots_last_30_sec': 'total_shots',
        'goals_last_30_sec': 'total_goals',
        'high_danger_chances_last_30_sec': 'high_danger_chances',
        'high_value_event_next_30_sec': 'high_value_events'
    }
    windows.rename(columns=rename_map, inplace=True)

    # Add minutes_remaining for compatibility
    windows['minutes_remaining'] = windows['window_start']

    return windows


def fill_missing_windows(windows_df, game_id, periods=3):
    """
    Ensure all 120 (or more) windows exist for a game, filling gaps with defaults.

    Some time windows may have no events, so we need to create empty windows.

    Args:
        windows_df: DataFrame with existing windows
        game_id: Game identifier
        periods: Number of periods

    Returns:
        Complete DataFrame with all time windows
    """
    # Generate all possible windows
    all_windows = generate_game_windows(game_id, periods=periods, include_overtime=False)

    # Use minutes_remaining as the merge key (it's already numeric)
    merged = all_windows.merge(
        windows_df,
        on=['game_id', 'period', 'minutes_remaining'],
        how='left',
        suffixes=('', '_existing')
    )

    # Fill missing values with defaults
    if 'shots_in_window' in merged.columns:
        merged['shots_in_window'] = merged['shots_in_window'].fillna(0)
    if 'goals_in_window' in merged.columns:
        merged['goals_in_window'] = merged['goals_in_window'].fillna(0)
    if 'score_diff' in merged.columns:
        merged['score_diff'] = merged['score_diff'].fillna(0)
    if 'strength_state' in merged.columns:
        merged['strength_state'] = merged['strength_state'].fillna('even')

    return merged


def main():
    """Convert faceoff data to time-based windows."""

    # Load existing faceoff data
    data_dir = Path(__file__).parent.parent / "data" / "raw"
    faceoff_file = data_dir / "tor_2023_24_faceoff_windows.csv"

    if not faceoff_file.exists():
        print(f"Error: {faceoff_file} not found")
        return

    print(f"Loading faceoff data from {faceoff_file}...")
    df = pd.read_csv(faceoff_file)
    print(f"Loaded {len(df)} faceoff events")

    # Convert to time-based windows
    print("\nConverting to 30-second time-based windows...")
    windows = aggregate_events_to_windows(df)

    if windows is None:
        print("Error: No windows generated")
        return

    print(f"Created {len(windows)} windows with events")

    # Get unique games
    games = windows['game_id'].unique()
    print(f"\nProcessing {len(games)} unique games...")

    all_game_windows = []
    for game_id in games:
        game_windows = windows[windows['game_id'] == game_id]
        # Fill missing windows
        complete_windows = fill_missing_windows(game_windows, game_id, periods=3)
        all_game_windows.append(complete_windows)

    # Combine all games
    final_windows = pd.concat(all_game_windows, ignore_index=True)
    print(f"\nTotal windows after filling gaps: {len(final_windows)}")
    print(f"Windows per game: {len(final_windows) / len(games):.0f}")

    # Save
    output_dir = Path(__file__).parent.parent / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "time_based_windows_from_faceoff_data.csv"

    final_windows.to_csv(output_file, index=False)
    print(f"\nSaved to: {output_file}")

    # Show sample
    print("\nSample windows:")
    print(final_windows.head(10)[['game_id', 'period', 'window_start', 'window_end',
                                    'shots_in_window', 'goals_in_window', 'score_diff']])


if __name__ == "__main__":
    main()
