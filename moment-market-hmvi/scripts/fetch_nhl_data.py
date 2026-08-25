#!/usr/bin/env python3
"""Fetch real NHL game data and create validation dataset."""

import requests
import pandas as pd
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))


def parse_time_remaining(time_in_period: str, period: int) -> float:
    """Convert 'MM:SS' to minutes remaining in period."""
    try:
        parts = time_in_period.split(":")
        elapsed_minutes = int(parts[0])
        elapsed_seconds = int(parts[1])
        elapsed_total = elapsed_minutes + elapsed_seconds / 60.0
        return 20.0 - elapsed_total
    except:
        return 10.0  # Default


def parse_strength_state(situation_code: str) -> str:
    """Parse situation code to strength state."""
    try:
        # Format: XXYY (XX=home with goalie, YY=away with goalie)
        home = int(situation_code[:2]) - 1  # Subtract goalie
        away = int(situation_code[2:]) - 1

        if home == away:
            return "even"
        elif home > away:
            return "five_on_three" if home - away >= 2 else "power_play"
        else:
            return "penalty_kill"
    except:
        return "even"


def parse_score_state(home_score: int, away_score: int, is_home: bool) -> str:
    """Determine score state from team perspective."""
    diff = abs(home_score - away_score)

    if diff == 0:
        return "tied"
    elif diff == 1:
        return "one_goal"
    elif diff == 2:
        return "two_goal"
    else:
        return "blowout"


def parse_faceoff_zone(zone_code: str, home_defending: str, is_home: bool) -> str:
    """Convert NHL zone code to offensive/neutral/defensive."""
    # O = offensive for attacking team
    # N = neutral
    # D = defensive for attacking team

    if zone_code == "N":
        return "neutral"

    # Determine which team is attacking based on which end they're defending
    if is_home:
        # Home team: O zone depends on which end they're attacking
        return "offensive" if zone_code == "O" else "defensive"
    else:
        return "offensive" if zone_code == "O" else "defensive"


def estimate_visibility(zone: str, x_coord: float, y_coord: float) -> float:
    """Estimate DED visibility from faceoff location."""
    if zone == "offensive":
        # Boards in offensive zone have best visibility
        if abs(x_coord) > 60:  # Corner boards
            return 80
        return 70
    elif zone == "neutral":
        return 55
    else:  # defensive
        return 45


def label_outcome_next_30(plays: list, faceoff_idx: int, period: int) -> tuple:
    """Label goal and high-value event in next 30 seconds.

    Returns: (goal_next_30, hve_next_30)
    """
    if faceoff_idx >= len(plays) - 1:
        return (0, 0)

    faceoff = plays[faceoff_idx]
    faceoff_time = faceoff.get("timeInPeriod", "0:00")

    try:
        fo_parts = faceoff_time.split(":")
        fo_seconds = int(fo_parts[0]) * 60 + int(fo_parts[1])
    except:
        return (0, 0)

    goal_found = False
    hve_found = False

    # Look ahead in same period
    for i in range(faceoff_idx + 1, len(plays)):
        event = plays[i]

        # Stop if different period
        if event.get("period") != period:
            break

        event_time = event.get("timeInPeriod", "0:00")
        try:
            ev_parts = event_time.split(":")
            ev_seconds = int(ev_parts[0]) * 60 + int(ev_parts[1])
        except:
            continue

        # Check if within 30 seconds
        time_diff = abs(ev_seconds - fo_seconds)
        if time_diff > 30:
            break

        event_type = event.get("typeDescKey", "")

        if event_type == "goal":
            goal_found = True
            hve_found = True
        elif event_type in ["penalty", "fight", "hit"]:
            hve_found = True

    return (1 if goal_found else 0, 1 if hve_found else 0)


def fetch_game_data(game_id: str, team_code: str = "TOR") -> pd.DataFrame:
    """Fetch play-by-play data for a single game.

    Args:
        game_id: NHL game ID (e.g., "2023020001")
        team_code: Team code (TOR, BOS, etc.)

    Returns:
        DataFrame with windows
    """
    url = f"https://api-web.nhle.com/v1/gamecenter/{game_id}/play-by-play"

    print(f"  Fetching {game_id}...")

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"    ❌ Error fetching {game_id}: {e}")
        return pd.DataFrame()

    plays = data.get("plays", [])
    if not plays:
        print(f"    ⚠️  No plays found")
        return pd.DataFrame()

    # Get game metadata
    home_team = data.get("homeTeam", {}).get("abbrev", "")
    away_team = data.get("awayTeam", {}).get("abbrev", "")
    is_home = (team_code == home_team)

    # Extract faceoffs
    faceoffs = [(i, p) for i, p in enumerate(plays) if p.get("typeDescKey") == "faceoff"]

    print(f"    Found {len(faceoffs)} faceoffs")

    windows = []

    for fo_idx, faceoff in faceoffs:
        period = faceoff.get("period", 1)

        # Skip shootout
        if period > 4:
            continue

        time_in_period = faceoff.get("timeInPeriod", "10:00")
        situation_code = faceoff.get("situationCode", "0551")
        details = faceoff.get("details", {})

        zone_code = details.get("zoneCode", "N")
        x_coord = details.get("xCoord", 0)
        y_coord = details.get("yCoord", 0)

        home_score = faceoff.get("homeScore", 0)
        away_score = faceoff.get("awayScore", 0)

        # Label outcomes
        goal_next_30, hve_next_30 = label_outcome_next_30(plays, fo_idx, period)

        window = {
            "game_id": f"{team_code}_{away_team if is_home else home_team}_{game_id}",
            "game_date": data.get("gameDate", "2024-01-01"),
            "opponent": away_team if is_home else home_team,
            "period": str(period) if period <= 3 else "OT",
            "minutes_remaining": parse_time_remaining(time_in_period, period),
            "score_state": parse_score_state(home_score, away_score, is_home),
            "faceoff_zone": parse_faceoff_zone(zone_code, data.get("homeTeamDefending"), is_home),
            "strength_state": parse_strength_state(situation_code),
            "overtime": period == 4,
            "playoff_game": game_id[4:6] == "03",  # Type 03 = playoffs
            "rivalry_game": (away_team if is_home else home_team) in ["BOS", "MTL", "OTT"],
            "national_broadcast": False,  # Would need boxscore API
            "goal_next_30_sec": goal_next_30,
            "high_value_event_next_30_sec": hve_next_30,
            "actual_visibility_score": estimate_visibility(
                parse_faceoff_zone(zone_code, data.get("homeTeamDefending"), is_home),
                x_coord or 0,
                y_coord or 0
            ),
            "star_player_on_ice": False,  # Would need shift data
            "notes": f"Auto-labeled from NHL API {game_id}",
        }

        windows.append(window)

    return pd.DataFrame(windows)


def fetch_season_games(team_code: str = "TOR", season: str = "2023",
                       game_type: str = "02", max_games: int = 10) -> pd.DataFrame:
    """Fetch multiple games from a season.

    Args:
        team_code: Team code (TOR, BOS, etc.)
        season: Season year (2023 = 2023-24)
        game_type: 02=regular season, 03=playoffs
        max_games: Maximum number of games to fetch

    Returns:
        Combined DataFrame with all windows
    """
    print(f"\nFetching {max_games} games for {team_code} from {season}-{int(season)+1} season")
    print("=" * 60)

    all_windows = []

    # Generate game IDs (increment through season)
    for game_num in range(1, max_games + 1):
        game_id = f"{season}{game_type}{game_num:04d}"

        df = fetch_game_data(game_id, team_code)
        if not df.empty:
            all_windows.append(df)

    if not all_windows:
        print("\n❌ No data collected")
        return pd.DataFrame()

    combined = pd.concat(all_windows, ignore_index=True)

    print("\n" + "=" * 60)
    print(f"✓ Collected {len(combined):,} windows from {len(all_windows)} games")
    print("=" * 60)

    return combined


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Fetch NHL data for HMVI validation")
    parser.add_argument("--team", default="TOR", help="Team code (TOR, BOS, etc.)")
    parser.add_argument("--season", default="2023", help="Season year (2023 = 2023-24)")
    parser.add_argument("--games", type=int, default=10, help="Number of games to fetch")
    parser.add_argument("--output", "-o", default="data/validation/nhl_api_data.csv",
                       help="Output CSV file")

    args = parser.parse_args()

    df = fetch_season_games(
        team_code=args.team,
        season=args.season,
        max_games=args.games
    )

    if not df.empty:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)

        print(f"\n✓ Saved to: {output_path}")
        print(f"\nNext steps:")
        print(f"  1. Review data: head {output_path}")
        print(f"  2. Run proof: python scripts/run_full_proof_pipeline.py {output_path}")
