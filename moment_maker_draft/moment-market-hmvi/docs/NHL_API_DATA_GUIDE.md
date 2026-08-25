# NHL API Data Collection Guide

**Purpose**: Pull real game data from NHL API to automatically generate validation dataset.

---

## NHL API Overview

**Base URL**: `https://api-web.nhle.com/v1/`  
**Old API**: `https://statsapi.web.nhl.com/api/v1/` (being deprecated but still works)

**No authentication required** — public endpoints

---

## Key Endpoints for HMVI

### 1. Game Play-by-Play Data

**Endpoint**: `/gamecenter/{game_id}/play-by-play`  
**Example**: `https://api-web.nhle.com/v1/gamecenter/2023020001/play-by-play`

**Game ID Format**: `{season}{type}{game_number}`
- Season: `2023` = 2023-24 season
- Type: `02` = regular season, `03` = playoffs
- Game number: `0001` = game 1

**Returns**: All events (faceoffs, goals, penalties, hits, shots)

**HMVI Relevant Fields**:
```json
{
  "eventType": "FACEOFF",
  "period": 3,
  "timeInPeriod": "17:30",
  "situationCode": "0551",  // 5v5, 1 on ice
  "details": {
    "xCoord": 25,
    "yCoord": -22,
    "zoneCode": "O"  // Offensive zone
  },
  "homeTeamDefending": "left"
}
```

---

### 2. Game Schedule

**Endpoint**: `/club-schedule/{team}/week/now`  
**Example**: `https://api-web.nhle.com/v1/club-schedule/TOR/week/now`

**Returns**: Upcoming and recent games with game IDs

---

### 3. Game Boxscore

**Endpoint**: `/gamecenter/{game_id}/boxscore`  
**Returns**: Final score, stars, attendance, broadcast info

**HMVI Relevant**:
- Final score (for score_state calculation)
- National broadcast flag
- Star players (top 3 performers)

---

## Field Mapping: NHL API → HMVI

| HMVI Column | NHL API Field | Derivation |
|------------|---------------|------------|
| **game_id** | `id` | Format: `TOR_BOS_2024_01_15` |
| **game_date** | `gameDate` | ISO format |
| **period** | `period` | 1, 2, 3, or "OT" |
| **minutes_remaining** | `timeInPeriod` | 20 - parse("MM:SS") |
| **score_state** | `homeScore`, `awayScore` | tied/one_goal/two_goal/blowout |
| **faceoff_zone** | `details.zoneCode` | O=offensive, N=neutral, D=defensive |
| **strength_state** | `situationCode` | Parse: 0551 = even, 0541 = PP, 0451 = PK |
| **overtime** | `period` | 4 = OT, 5 = SO |
| **playoff_game** | `gameType` | 03 = playoffs |
| **star_player_on_ice** | `players` array + TOI | Check if Matthews/Marner/Nylander on ice |
| **national_broadcast** | Boxscore `broadcasts` | Check for "NBCSN", "ESPN", "TVAS" |
| **rivalry_game** | `opponent` | Hardcode: BOS, MTL, OTT |

---

## Automatic Outcome Labeling

### Goal Next 30 Sec

**Method**: Parse next 30 seconds of play-by-play events after faceoff

```python
def label_goal_next_30(events, faceoff_idx):
    faceoff_time = parse_time(events[faceoff_idx]["timeInPeriod"])
    
    for i in range(faceoff_idx + 1, len(events)):
        event = events[i]
        event_time = parse_time(event["timeInPeriod"])
        
        # Check if within 30 seconds
        if event_time - faceoff_time > 30:
            return 0  # No goal
        
        if event["eventType"] == "GOAL":
            return 1  # Goal within 30 sec
    
    return 0
```

### High-Value Event Next 30 Sec

**Events to count**:
- `GOAL`
- `PENALTY` (minor, major)
- `HIT` (if `hits >= 4` in 30 sec window)
- `BLOCKED_SHOT` (breakaway save)

```python
HIGH_VALUE_EVENT_TYPES = ["GOAL", "PENALTY", "FIGHT"]

def label_hve_next_30(events, faceoff_idx):
    # Same windowing logic
    # Count any HIGH_VALUE_EVENT_TYPES
    # OR cluster of 4+ hits/shots
    return 1 if found else 0
```

---

## Visibility Score Estimation

**Problem**: NHL API doesn't provide camera angles or DED visibility

**Solutions**:

### Option 1: Zone-Based Estimate (Fast)
```python
ZONE_VISIBILITY = {
    "O": 75,  # Offensive zone (good camera angles)
    "N": 60,  # Neutral zone
    "D": 50   # Defensive zone (far from camera)
}
```

### Option 2: Coordinate-Based (Better)
```python
def estimate_visibility(x_coord, y_coord, zone):
    """
    x_coord: -100 to 100 (rink width)
    y_coord: -42.5 to 42.5 (rink length from center)
    
    Boards are typically best visible at:
    - Offensive zone corners
    - Along boards (±75 < x < ±100)
    """
    if zone == "O" and abs(x_coord) > 60:
        return 80  # Corner boards, prime visibility
    elif zone == "O":
        return 70
    elif zone == "N":
        return 55
    else:
        return 45
```

### Option 3: Request Video API (Manual)
- NHL has video endpoints but require partner access
- For 50-sample video proof, manually review broadcast footage

---

## Star Player Detection

**Method 1: Game Roster + TOI**
```python
def get_stars_on_ice(players_on_ice, star_list):
    """
    players_on_ice: [player_id, ...]
    star_list: ["Matthews", "Marner", "Nylander"]
    """
    return any(p["name"] in star_list for p in players_on_ice)
```

**Method 2: Top 3 TOI from Boxscore**
- Use `boxscore` endpoint
- Sort by `timeOnIce`
- Mark top 3 as stars

---

## Strength State Parsing

**Situation Code Format**: `XXYY`
- XX = Home skaters (incl. goalie)
- YY = Away skaters

```python
def parse_strength(situation_code):
    home = int(situation_code[:2])
    away = int(situation_code[2:])
    
    # Adjust for goalies
    home_skaters = home - 1
    away_skaters = away - 1
    
    if home_skaters == away_skaters:
        return "even"
    elif home_skaters > away_skaters:
        if home_skaters - away_skaters == 2:
            return "five_on_three"
        return "power_play"
    else:
        return "penalty_kill"
```

---

## Replay Likelihood Estimation

**Not in NHL API** — Must estimate from context

```python
def estimate_replay_likelihood(period, score_diff, time_remaining):
    base = 30
    
    if period == 3 and time_remaining < 5:
        base += 30
    if score_diff == 0:  # Tied
        base += 20
    if period == "OT":
        base += 40
    
    return min(base, 100)
```

---

## Sample Data Collection Script

### Minimal Version (200 Windows)

```python
import requests

# Get TOR games from 2023-24 season
season = "2023"
games = [
    "2023020001",  # Oct 10, 2023
    "2023020015",  # Oct 15, 2023
    # ... more game IDs
]

windows = []

for game_id in games:
    url = f"https://api-web.nhle.com/v1/gamecenter/{game_id}/play-by-play"
    data = requests.get(url).json()
    
    # Filter faceoffs
    faceoffs = [e for e in data["plays"] if e["eventType"] == "FACEOFF"]
    
    # Sample 20 faceoffs per game (diverse periods/situations)
    sampled = sample_faceoffs(faceoffs, n=20)
    
    for fo in sampled:
        window = {
            "game_id": game_id,
            "period": fo["period"],
            "faceoff_zone": fo["details"]["zoneCode"],
            # ... map all fields
            "goal_next_30_sec": label_goal_next_30(data["plays"], fo_idx),
            "high_value_event_next_30_sec": label_hve_next_30(data["plays"], fo_idx),
        }
        windows.append(window)

# Export
pd.DataFrame(windows).to_csv("validation_real_nhl.csv", index=False)
```

---

## What NHL API Provides (✅) vs. Manual (❌)

| Feature | NHL API | Manual Required |
|---------|---------|-----------------|
| Period, time, score | ✅ | - |
| Faceoff zone | ✅ | - |
| Strength state | ✅ (parse) | - |
| Goals next 30 sec | ✅ (label) | - |
| High-value events | ✅ (label) | - |
| Star players | ✅ (boxscore) | - |
| National broadcast | ✅ (boxscore) | - |
| Rivalry games | ⚠️ (hardcode) | BOS/MTL list |
| Visibility score | ❌ | Estimate or measure |
| Replay likelihood | ❌ | Estimate |
| Sponsor fit | ❌ | Not applicable |

**Conclusion**: NHL API covers **~80% of required fields**. Only visibility needs manual work (or zone-based estimates).

---

## Recommended Collection Strategy

### Phase 1: Automated (1 hour)
1. Pull 10 TOR games from 2023-24 season
2. Extract all P3 faceoffs (high-leverage)
3. Auto-label outcomes (goal/event next 30 sec)
4. Estimate visibility from zone/coordinates
5. **Output**: 150-200 windows, fully labeled

### Phase 2: Manual Validation (1 day)
6. Watch 50 windows on NHL.tv or YouTube highlights
7. Verify outcome labels (did goal actually happen?)
8. Measure actual visibility (count logo seconds)
9. Adjust estimates

### Phase 3: Run Proof (1 hour)
10. `python scripts/run_full_proof_pipeline.py validation_nhl_api.csv`
11. Generate reports, charts
12. Share with stakeholders

---

## Next Steps

See `scripts/fetch_nhl_data.py` for implementation.

**Timeline**: 2-3 hours for 200 automated windows + 1 day for validation = **Real 8/10 proof**

---

## NHL API Documentation

**Official (New API)**: https://gitlab.com/dword4/nhlapi  
**Community Docs**: https://github.com/erunion/sport-api-specifications/tree/master/nhl  
**Old API (Still Works)**: https://statsapi.web.nhl.com/api/v1/game/{game_id}/feed/live
