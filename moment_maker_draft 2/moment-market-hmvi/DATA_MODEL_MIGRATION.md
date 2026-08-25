# Data Model Migration: Faceoff-Based → Time-Based Windows

**Date**: 2026-07-28  
**Status**: Complete  
**Impact**: Fundamental change to how DED board ad windows are modeled

---

## What Changed

### Before (Faceoff-Based Model)
- Windows triggered by faceoff events from play-by-play data
- ~56 faceoffs per game (highly variable)
- Windows tied to specific game events
- Missed periods of play between faceoffs

### After (Time-Based Model)
- Windows based on 30-second timer (how DED boards actually work)
- Exactly 120 windows per regulation game (40 per period)
- Independent of game events
- Complete coverage of all game time

---

## Why This Matters

**DED boards rotate every 30 seconds on a timer**, not at faceoffs. The old model:
- ❌ Only scored ~56 windows per game (less than half of actual inventory)
- ❌ Missed high-value moments that didn't have faceoffs
- ❌ Created confusion about total inventory count
- ❌ Didn't match how sponsors actually buy windows

The new model:
- ✅ Scores all 120 windows per game (true inventory)
- ✅ Captures every 30-second period regardless of game events
- ✅ Matches actual DED board rotation behavior
- ✅ Accurate inventory counts for revenue projections

---

## Migration Scripts

### 1. Generate Time-Based Windows
**Script**: `scripts/generate_time_based_windows.py`

Creates empty 30-second windows for any game:
```python
windows = generate_game_windows(game_id="2023020001", periods=3, include_overtime=False)
# Returns 120 windows: 40 per period
```

### 2. Convert Existing Data
**Script**: `scripts/convert_faceoff_to_time_windows.py`

Maps play-by-play events to time windows:
```bash
python3 scripts/convert_faceoff_to_time_windows.py
# Input: data/raw/tor_2023_24_faceoff_windows.csv (4,636 faceoff events)
# Output: data/processed/time_based_windows_from_faceoff_data.csv (9,840 time windows)
```

---

## Data Structure

### Time Window Schema

| Column | Type | Description |
|--------|------|-------------|
| `game_id` | string | Unique game identifier |
| `period` | int | Period number (1-3, 4=OT) |
| `window_start` | string | Start time (e.g., "20:00") |
| `window_end` | string | End time (e.g., "19:30") |
| `minutes_remaining` | float | Minutes left in period (20.0 to 0.5) |
| `window_duration_sec` | int | Always 30 seconds |
| `shots_in_window` | int | Shots during this window |
| `goals_in_window` | int | Goals during this window |
| `score_diff` | int | Score differential at window start |
| `strength_state` | string | Power play state (even/pp/pk) |
| `overtime` | bool | Is this an overtime window? |

### Window Enumeration

**Period 1 (20:00 → 0:00)**:
- Window 1: 20:00 - 19:30 (minutes_remaining=20.0)
- Window 2: 19:30 - 19:00 (minutes_remaining=19.5)
- Window 3: 19:00 - 18:30 (minutes_remaining=19.0)
- ...
- Window 40: 0:30 - 0:00 (minutes_remaining=0.5)

Same structure for Periods 2 and 3.

**Overtime (if applicable)**: 5:00 → 0:00 in 30-second windows

---

## Inventory Impact

### Regular Season Game
- **Old model**: ~56 faceoff-based windows
- **New model**: 120 time-based windows
- **Inventory increase**: 2.14× (but this is the ACTUAL inventory)

### Season Inventory (MLSE-Controlled)
- Local games: 40 × 120 = 4,800 windows
- National games: 21 × 120 = 2,520 windows (50% MLSE control)
- **Total**: 7,320 windows (regular season only)

This matches the corrected inventory count in `DED_INVENTORY_REALITY.md`.

---

## Code Changes Required

### 1. Scoring Pipeline ✅
- `scripts/generate_time_based_windows.py`: New window generation
- `scripts/convert_faceoff_to_time_windows.py`: Migration from faceoff data

### 2. UI/Dashboard 🔄 In Progress
- `app/streamlit_app.py`: Update language ("faceoff" → "window")
- Timeline visualization: Show 120 windows, not faceoff events
- Update window counts in UI

### 3. Documentation ✅
- `CLAUDE.md`: Updated with time-based model
- `DATA_MODEL_MIGRATION.md`: This document
- `DED_INVENTORY_REALITY.md`: Already reflects 120 windows/game

---

## Testing Checklist

- [x] Generate 120 windows per game (40 per period)
- [x] Convert 4,636 faceoff events → 9,840 time windows (82 games)
- [x] Verify windows per game = 120
- [ ] Score time-based windows with HMVI model
- [ ] Update Streamlit app to display time windows
- [ ] Verify tier distribution with 120 windows/game
- [ ] Update revenue projections (should be unchanged - we already used 120/game)

---

## Migration Status

| Component | Old (Faceoff) | New (Time) | Status |
|-----------|---------------|------------|--------|
| Data generation | ✅ | ✅ | Complete |
| Data conversion | ✅ | ✅ | Complete |
| Scoring model | ✅ | 🔄 | Compatible (no changes needed) |
| Streamlit UI | ✅ | 🔄 | Language updates needed |
| Documentation | ✅ | ✅ | Complete |
| Revenue projections | ✅ | ✅ | Already used 120/game |

---

## Next Steps

1. **Score the new time-based windows** using existing HMVI model:
   ```bash
   python cli.py batch --input data/processed/time_based_windows_from_faceoff_data.csv --output scored_time_windows.csv
   ```

2. **Update Streamlit app** to use time-based windows:
   - Load `time_based_windows_from_faceoff_data.csv` instead of `tor_2023_24_faceoff_windows.csv`
   - Update all "faceoff" language to "window"
   - Update visualizations to show 120 windows

3. **Validate results**:
   - Compare tier distributions (faceoff vs time)
   - Verify high-value moments still score highly
   - Check that revenue projections remain consistent

---

## Questions & Answers

**Q: Does this change the HMVI scoring formula?**  
A: No. The formula is the same, we're just scoring 120 windows instead of ~56 faceoffs.

**Q: Will tier distributions change?**  
A: Likely yes. More windows = better statistical coverage. Expect:
- More Standard/Elevated windows (routine play)
- Same or more Premium/Clutch windows (we capture them all now)
- Better separation between tiers

**Q: Does this affect revenue projections?**  
A: No. We already assumed 120 windows/game in `DED_INVENTORY_REALITY.md`.

**Q: Do we need to re-validate the model?**  
A: Ideally yes. Video verification should use time-based windows to measure actual sponsor visibility during each 30-second period.

---

**Bottom Line**: This is the correct data model. DED boards rotate on a 30-second timer, so we should score 30-second time windows, not faceoff events.
