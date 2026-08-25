"""Build an upcoming-season schedule CSV for the Moment Market Season Planner.

Pulls the club schedule from the public NHL Edge API and emits the columns
expected by streamlit_app.py's `_season_normalize_schedule` and the Season
Planner forecast pipeline. Missing / unknowable fields are left blank; the
normalizer fills in reasonable defaults.

Usage
-----
python scripts/build_nhl_schedule.py --team TOR --season 20242025 \
    --out data/raw/schedule_TOR_2024_25.csv
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import requests

NHL_CLUB_SCHEDULE = "https://api-web.nhle.com/v1/club-schedule-season/{team}/{season}"
UA = {"User-Agent": "Mozilla/5.0 (moment-market-schedule-builder)"}

# Team-code -> division map, for rivalry / division-game detection.
# Source: NHL 2023-24 alignment (stable through 2025-26).
_DIVISION = {
    "ATL": {"BOS", "BUF", "DET", "FLA", "MTL", "OTT", "TBL", "TOR"},
    "MET": {"CAR", "CBJ", "NJD", "NYI", "NYR", "PHI", "PIT", "WSH"},
    "CEN": {"ARI", "CHI", "COL", "DAL", "MIN", "NSH", "STL", "UTA", "WPG"},
    "PAC": {"ANA", "CGY", "EDM", "LAK", "SEA", "SJS", "VAN", "VGK"},
}

# Rivalry pairs — used to flag rivalry_game & premium_opponent. Focused on TOR;
# extend for other teams as they onboard.
_RIVALS = {
    "TOR": {"MTL", "BOS", "OTT", "BUF", "DET", "FLA", "TBL", "NYR", "EDM"},
    "MTL": {"TOR", "BOS", "BUF", "OTT", "DET"},
    "BOS": {"MTL", "TOR", "NYR", "PHI"},
}

# Original Six flag — Season Planner uses this as a context multiplier bump.
_ORIGINAL_SIX = {"BOS", "CHI", "DET", "MTL", "NYR", "TOR"}

# Star opponents — a rough curated list; flips premium_opponent / star_matchup.
# Kept short; the Season Planner already re-weights via _season_multipliers.
_STAR_OPPONENTS = {"BOS", "COL", "EDM", "FLA", "NYR", "TBL", "VGK", "CAR", "DAL"}


def _fetch(url: str, retries: int = 3, sleep: float = 0.5) -> dict | None:
    for i in range(retries):
        try:
            r = requests.get(url, headers=UA, timeout=15)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (404, 400):
                return None
        except requests.RequestException:
            pass
        time.sleep(sleep * (i + 1))
    return None


def _division_of(team: str) -> str | None:
    for div, teams in _DIVISION.items():
        if team in teams:
            return div
    return None


def _is_national_broadcast(bcasts: list) -> bool:
    """Return True if any broadcast is a US/Canada national channel.
    NHL API returns 'network' codes like 'CBC', 'SN', 'TVAS', 'ESPN', 'TNT', 'ABC'.
    """
    if not bcasts:
        return False
    national = {"CBC", "SN", "SN1", "SNP", "SNW", "SNO", "SNE",  # Canadian
                "TVAS", "TVAS2",                                  # French Canadian
                "ESPN", "ESPN+", "TNT", "ABC", "HULU"}            # US
    for b in bcasts:
        code = (b.get("network") or b.get("networkName") or "").upper()
        if code in national:
            return True
    return False


def _build_row(team: str, game: dict) -> dict | None:
    home = (game.get("homeTeam") or {}).get("abbrev")
    away = (game.get("awayTeam") or {}).get("abbrev")
    game_id = game.get("id")
    date = game.get("gameDate")
    if not (home and away and game_id and date):
        return None
    is_home = home == team
    opponent = away if is_home else home
    home_or_away = "home" if is_home else "away"
    day_of_week = pd.to_datetime(date, errors="coerce").day_name() if date else ""

    team_div = _division_of(team)
    opp_div = _division_of(opponent)
    division_game = bool(team_div and opp_div and team_div == opp_div)
    rivalry = opponent in _RIVALS.get(team, set())
    original_six = team in _ORIGINAL_SIX and opponent in _ORIGINAL_SIX
    star_matchup = opponent in _STAR_OPPONENTS
    premium_opponent = star_matchup or rivalry
    nat = _is_national_broadcast(game.get("tvBroadcasts") or game.get("broadcasts") or [])
    saturday = day_of_week == "Saturday"

    # Sponsor demand / viewership tier are demand-side proxies. Rough mapping
    # from the objective flags — Season Planner _season_multipliers already
    # re-weights, so a coarse tier here is fine.
    viewership = "high" if nat else ("high" if premium_opponent else "medium")
    if nat and premium_opponent:
        viewership = "national"
    sponsor_demand = "high" if (nat or premium_opponent or saturday) else "medium"

    return {
        "game_id": str(game_id),
        "date": str(date),
        "home_team": home,
        "away_team": away,
        "opponent": opponent,
        "home_or_away": home_or_away,
        "day_of_week": day_of_week,
        "saturday_night": bool(saturday),
        "national_broadcast": bool(nat),
        "rivalry_game": bool(rivalry),
        "premium_opponent": bool(premium_opponent),
        "expected_viewership_tier": viewership,
        "playoff_rematch": False,        # not derivable without last-season bracket
        "division_game": bool(division_game),
        "star_matchup": bool(star_matchup),
        "sponsor_demand_level": sponsor_demand,
        "base_slot_price": "",           # let Season Planner default
        "original_six": bool(original_six),
        "home_opener": False,            # filled below
        "season_opener": False,          # filled below
    }


def build_schedule(team: str, season: str) -> pd.DataFrame:
    data = _fetch(NHL_CLUB_SCHEDULE.format(team=team, season=season))
    if not data:
        raise SystemExit(f"NHL API returned no data for team={team} season={season}")
    games = data.get("games") or []
    if not games:
        raise SystemExit(f"No games in schedule payload for team={team} season={season}")
    # Keep only regular season + playoffs (gameType 2, 3). Preseason = 1.
    games = [g for g in games if g.get("gameType") in (2, 3)]
    rows = [r for r in (_build_row(team, g) for g in games) if r]
    if not rows:
        raise SystemExit("All rows failed to build — schedule payload shape may have changed.")
    df = pd.DataFrame(rows)
    df = df.sort_values("date").reset_index(drop=True)
    # Mark home_opener + season_opener on the first home / first game rows.
    if len(df):
        df.loc[df.index[0], "season_opener"] = True
        home_rows = df[df["home_or_away"] == "home"]
        if len(home_rows):
            df.loc[home_rows.index[0], "home_opener"] = True
    return df


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", required=True, help="Team abbreviation, e.g. TOR")
    ap.add_argument("--season", required=True,
                    help="Season code, e.g. 20242025")
    ap.add_argument("--out", required=True,
                    help="Output CSV path (repo-relative or absolute)")
    args = ap.parse_args()

    df = build_schedule(args.team.upper(), args.season)
    out = Path(args.out)
    if not out.is_absolute():
        out = Path(__file__).resolve().parent.parent / out
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Wrote {len(df):,} games -> {out}")
    print(f"Date range: {df['date'].min()} → {df['date'].max()}")
    n_home = int((df["home_or_away"] == "home").sum())
    n_nat = int(df["national_broadcast"].sum())
    n_riv = int(df["rivalry_game"].sum())
    print(f"Home games: {n_home}  |  National broadcast: {n_nat}  |  Rivalry: {n_riv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
