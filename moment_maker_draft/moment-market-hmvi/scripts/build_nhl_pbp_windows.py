"""Build real NHL play-by-play windows for the Moment Market pipeline.

Fetches live play-by-play from the public NHL Edge API (api-web.nhle.com),
emits one row per shot/goal/hit/turnover/faceoff/penalty event with:
  - authoritative period + time-in-period from the API (no imputation)
  - rolling 30-second counters computed from prior events only
  - a forward 30-second label for training/validation

Missing fields are left blank. The script fails loudly if any required column
is absent from the assembled frame BEFORE writing the CSV.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

NHL_PBP = "https://api-web.nhle.com/v1/gamecenter/{game_id}/play-by-play"
NHL_SCHEDULE = "https://api-web.nhle.com/v1/schedule/{date}"
UA = {"User-Agent": "Mozilla/5.0 (moment-market-pbp-builder)"}

REQUIRED_COLS = [
    "game_id", "game_date", "team", "opponent", "period", "period_time",
    "seconds_elapsed", "seconds_remaining", "minutes_remaining",
    "score_home", "score_away", "score_diff_for_team", "score_state",
    "strength_state", "event_type", "event_team",
    "x_coord", "y_coord", "zone_code", "shot_type",
    "is_shot", "is_goal", "is_missed_shot", "is_blocked_shot",
    "shots_last_30_sec", "shot_attempts_last_30_sec",
    "goals_last_30_sec", "high_danger_chances_last_30_sec",
    "high_value_event_next_30_sec",
]

SHOT_TYPES = {"shot-on-goal", "goal", "missed-shot", "blocked-shot"}
ATTEMPT_TYPES = {"shot-on-goal", "goal", "missed-shot", "blocked-shot"}
HIGH_VALUE_TYPES = {"shot-on-goal", "goal"}


def _mmss_to_seconds(mmss: str) -> int | None:
    if not mmss or ":" not in mmss:
        return None
    m, s = mmss.split(":")
    try: return int(m) * 60 + int(s)
    except Exception: return None


def _period_len(period: int, game_type: int | None = None) -> int:
    # Regulation periods are 20 min; regular-season OT is 5 min (SO after);
    # playoff OT rounds are 20 min each. game_type: 2=regular, 3=playoff.
    if period <= 3:
        return 1200
    return 1200 if game_type == 3 else 300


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


def list_game_ids(dates: list[str]) -> list[str]:
    ids: list[str] = []
    for d in dates:
        data = _fetch(NHL_SCHEDULE.format(date=d))
        if not data: continue
        for day in data.get("gameWeek", []) or []:
            if day.get("date") != d: continue
            for g in day.get("games", []) or []:
                if g.get("gameType") in (2, 3):
                    ids.append(str(g.get("id")))
    return sorted(set(ids))


def _strength_from_situation(code: str, event_team_is_home: bool | None) -> str | None:
    """situationCode = 4 chars: away_goalie, away_skaters, home_skaters, home_goalie.
    e.g. '1551' = both goalies in, 5v5. '1451' = 5v4 for away team.
    """
    if not code or len(code) != 4 or not code.isdigit(): return None
    ag, aw, hs, hg = (int(c) for c in code)
    if event_team_is_home is None: return f"{hs}v{aw}"
    us, them = (hs, aw) if event_team_is_home else (aw, hs)
    return f"{us}v{them}"


def _score_state(diff: int) -> str:
    a = abs(diff)
    if a == 0: return "tied"
    if a == 1: return "one_goal"
    if a == 2: return "two_goal"
    return "blowout"


def _is_high_danger(evt: dict) -> bool:
    """Slot / low-slot shot heuristic on NHL rink coords (offensive zone).
    Uses |xCoord| >= 60 (in front of net) and |yCoord| <= 15 (between dots).
    Missing coords -> False.
    """
    d = evt.get("details") or {}
    x = d.get("xCoord"); y = d.get("yCoord")
    if x is None or y is None: return False
    try:
        return abs(float(x)) >= 60 and abs(float(y)) <= 15
    except Exception:
        return False


def build_game_rows(game_id: str) -> list[dict] | None:
    data = _fetch(NHL_PBP.format(game_id=game_id))
    if not data or not data.get("plays"): return None
    home_id = (data.get("homeTeam") or {}).get("id")
    away_id = (data.get("awayTeam") or {}).get("id")
    home_ab = (data.get("homeTeam") or {}).get("abbrev")
    away_ab = (data.get("awayTeam") or {}).get("abbrev")
    game_date = data.get("gameDate")
    game_type = data.get("gameType")
    if not (home_id and away_id and game_date): return None

    plays = sorted(data["plays"], key=lambda p: p.get("sortOrder", 0))
    home_score = 0; away_score = 0
    rows: list[dict] = []
    for p in plays:
        etype = p.get("typeDescKey")
        if etype in ("period-start", "period-end", "game-end", "stoppage", "delayed-penalty"):
            # advance state without emitting a row
            continue
        pd_desc = p.get("periodDescriptor") or {}
        period = pd_desc.get("number")
        if period is None: continue
        tin = _mmss_to_seconds(p.get("timeInPeriod"))
        trem = _mmss_to_seconds(p.get("timeRemaining"))
        if tin is None or trem is None: continue
        details = p.get("details") or {}
        et_id = details.get("eventOwnerTeamId")
        event_team = home_ab if et_id == home_id else (away_ab if et_id == away_id else None)
        is_home = None if et_id is None else (et_id == home_id)

        if etype == "goal":
            if is_home: home_score += 1
            elif is_home is False: away_score += 1

        # Emit one row for the acting team. For events with no owning team
        # (e.g. faceoffs, period-start), emit a single home-perspective row
        # tagged as neutral so the same physical event isn't counted for
        # both teams in the (game_id, team) rolling groups downstream.
        perspectives = []
        if is_home is True:
            perspectives.append((home_ab, away_ab, True))
        elif is_home is False:
            perspectives.append((away_ab, home_ab, False))
        else:
            perspectives.append((home_ab, away_ab, True))
        for team, opp, home_flag in perspectives:
            score_for = home_score if home_flag else away_score
            score_against = away_score if home_flag else home_score
            diff = score_for - score_against
            rows.append({
                "game_id": game_id,
                "game_date": game_date,
                "team": team,
                "opponent": opp,
                "period": (
                    str(period) if period <= 3
                    else ("SO" if period == 5 and game_type == 2 else "OT")
                ),
                "period_time": p.get("timeInPeriod"),
                "seconds_elapsed": tin,
                "seconds_remaining": trem,
                "minutes_remaining": round(trem / 60.0, 2),
                "score_home": home_score,
                "score_away": away_score,
                "score_diff_for_team": diff,
                "score_state": _score_state(diff),
                "strength_state": _strength_from_situation(p.get("situationCode"), home_flag),
                "event_type": etype,
                "event_team": event_team,
                "x_coord": details.get("xCoord"),
                "y_coord": details.get("yCoord"),
                "zone_code": details.get("zoneCode"),
                "shot_type": details.get("shotType"),
                "is_shot": int(etype == "shot-on-goal" or etype == "goal"),
                "is_goal": int(etype == "goal"),
                "is_missed_shot": int(etype == "missed-shot"),
                "is_blocked_shot": int(etype == "blocked-shot"),
                "_is_hd": int(_is_high_danger(p) and (etype in HIGH_VALUE_TYPES)),
                "_is_attempt": int(etype in ATTEMPT_TYPES),
                "_period_int": period,
                "_game_type": game_type,
                "_home_flag": int(bool(home_flag)),
            })
    return rows


def add_rolling_and_forward_labels(df: pd.DataFrame) -> pd.DataFrame:
    """For each row: count team's shots/attempts/goals/HD chances in the prior
    30 s and set the forward label based on the same team's next 30 s.
    Uses absolute game seconds (period * period-length + seconds_elapsed).
    """
    if df.empty:
        for c in ("shots_last_30_sec", "shot_attempts_last_30_sec",
                  "goals_last_30_sec", "high_danger_chances_last_30_sec",
                  "high_value_event_next_30_sec"):
            df[c] = pd.Series(dtype=int)
        return df
    df = df.copy()
    df["_abs_sec"] = df.apply(
        lambda r: sum(_period_len(p, r.get("_game_type")) for p in range(1, int(r["_period_int"])))
                  + int(r["seconds_elapsed"]), axis=1)
    df = df.sort_values(["game_id", "team", "_abs_sec"]).reset_index(drop=True)

    def _roll_group(g: pd.DataFrame) -> pd.DataFrame:
        sec = g["_abs_sec"].values
        shot = g["is_shot"].values.astype(int)
        attempt = g["_is_attempt"].values.astype(int)
        goal = g["is_goal"].values.astype(int)
        hd = g["_is_hd"].values.astype(int)
        hv = ((g["event_type"] == "shot-on-goal") | (g["event_type"] == "goal")).astype(int).values
        n = len(g)
        s30 = [0] * n; a30 = [0] * n; g30 = [0] * n; hd30 = [0] * n
        fwd = [0] * n
        lo = 0; hi = 0
        for i in range(n):
            # Trailing window (t-30, t)
            while lo < i and sec[i] - sec[lo] > 30: lo += 1
            for j in range(lo, i):
                s30[i] += shot[j]; a30[i] += attempt[j]
                g30[i] += goal[j]; hd30[i] += hd[j]
            # Forward window (t, t+30]
            while hi < n and sec[hi] <= sec[i]: hi += 1
            j = hi
            while j < n and sec[j] - sec[i] <= 30:
                if hv[j] == 1: fwd[i] = 1; break
                j += 1
        g["shots_last_30_sec"] = s30
        g["shot_attempts_last_30_sec"] = a30
        g["goals_last_30_sec"] = g30
        g["high_danger_chances_last_30_sec"] = hd30
        g["high_value_event_next_30_sec"] = fwd
        return g

    out = (df.groupby(["game_id", "team"], group_keys=False)
             .apply(_roll_group)
             .reset_index(drop=True))
    return out.drop(columns=[c for c in ("_abs_sec","_is_hd","_is_attempt","_period_int","_game_type","_home_flag") if c in out.columns])


def validate_required(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise SystemExit(f"Aborting write. Required columns missing: {missing}")
    empty_cols = [c for c in REQUIRED_COLS if df[c].isna().all()]
    if empty_cols:
        print(f"[warn] These required columns are fully empty in this fetch: {empty_cols}", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dates", nargs="+", required=True,
                     help="YYYY-MM-DD dates to pull all NHL games from.")
    ap.add_argument("--max-games", type=int, default=100)
    ap.add_argument("--out", type=str,
                     default="data/raw/real_nhl_play_by_play_windows_VALIDATED.csv")
    args = ap.parse_args()

    ids = list_game_ids(args.dates)
    if not ids:
        print("No games returned from schedule API for the requested dates.", file=sys.stderr)
        return 2
    print(f"Discovered {len(ids)} games. Fetching up to {args.max_games}.")
    all_rows: list[dict] = []
    for i, gid in enumerate(ids[: args.max_games], 1):
        rows = build_game_rows(gid)
        if not rows:
            print(f"  [{i}/{len(ids)}] {gid}: no plays"); continue
        all_rows.extend(rows)
        print(f"  [{i}/{len(ids)}] {gid}: {len(rows)} rows")
    if not all_rows:
        print("No rows built. Aborting.", file=sys.stderr); return 3
    df = pd.DataFrame(all_rows)
    df = add_rolling_and_forward_labels(df)
    validate_required(df)
    df = df[REQUIRED_COLS]
    out = Path(args.out)
    if not out.is_absolute():
        out = Path(__file__).resolve().parent.parent / out
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"\nWrote {len(df):,} rows across {df['game_id'].nunique()} games -> {out}")
    print(f"Positive rate (high_value_event_next_30_sec): {df['high_value_event_next_30_sec'].mean():.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
