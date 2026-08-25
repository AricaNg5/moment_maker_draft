# Validation Data Collection Guide

**Goal**: Label 200+ real game windows with actual outcomes to validate HMVI model.

---

## Required Columns

### Game Context
- **game_id**: `TOR_OPP_YYYY_MM_DD` format
- **game_date**: `YYYY-MM-DD`
- **opponent**: 3-letter team code (BOS, MTL, etc.)
- **period**: `1`, `2`, `3`, or `OT`
- **minutes_remaining**: Decimal (e.g., `2.5` = 2:30 left)

### Situation Features
- **score_state**: `tied`, `one_goal`, `two_goal`, `blowout`
- **faceoff_zone**: `offensive`, `neutral`, `defensive`
- **strength_state**: `even`, `power_play`, `penalty_kill`, `five_on_three`
- **star_player_on_ice**: `TRUE`/`FALSE` (Auston Matthews, Mitch Marner, William Nylander)
- **playoff_game**: `TRUE`/`FALSE`
- **overtime**: `TRUE`/`FALSE`

### Outcome Labels (Ground Truth)
- **goal_next_30_sec**: `1` if goal occurred within 30 seconds, `0` otherwise
- **high_value_event_next_30_sec**: `1` if goal, penalty, big hit, or replay-worthy event within 30 sec, `0` otherwise
- **actual_visibility_score**: `0-100` (measured from video if available, estimated otherwise)

### Optional
- **notes**: Brief description for reference

---

## Data Sources

1. **NHL Play-by-Play API**: Get game context (period, score, strength)
2. **Video Review**: Watch broadcast to label outcomes
3. **NHL Stats**: Verify star players on ice (TOI logs)

---

## Labeling Guidelines

### Goal Next 30 Sec
- Start timer at faceoff
- Count ANY goal (for or against) within 30 seconds
- Include empty-net goals

### High-Value Event
Include any of:
- Goal
- Penalty (minor, major, misconduct)
- Big hit that draws replay
- Breakaway save
- Fight or scrum
- Broadcasters replaying the moment

### Visibility Score (if measuring from video)
- **90-100**: Logo clearly visible 10+ seconds, prime camera angle
- **70-89**: Logo visible 6-10 seconds, good angle
- **50-69**: Logo visible 3-6 seconds or partially obstructed
- **30-49**: Logo visible <3 seconds or heavily obstructed
- **0-29**: Logo barely/not visible (bad angle, crowd blocking)

If you can't measure from video, use:
- Offensive zone faceoff: 75
- Neutral zone: 60
- Defensive zone: 50

---

## Sampling Strategy

To get diverse data, sample across:

### Tiers (predict using model first, then label)
- 50 windows: Standard (HMVI 0-25)
- 50 windows: Elevated/Premium (HMVI 26-65)
- 50 windows: Clutch/Iconic (HMVI 66-92)
- 50 windows: Historic (HMVI 93-100) — may need playoff games

### Game Types
- 100 regular season
- 50 playoff games (if available)
- 50 rivalry games (BOS, MTL)

### Periods
- 50 Period 1
- 50 Period 2
- 80 Period 3 (more high-leverage)
- 20 Overtime

---

## Quality Checks

Before submitting:
1. ✅ No duplicate game_id + faceoff combinations
2. ✅ All required columns present
3. ✅ goal_next_30_sec is `0` or `1` (not blank)
4. ✅ high_value_event_next_30_sec ≥ goal_next_30_sec (every goal is a high-value event)
5. ✅ period = "OT" only when overtime = TRUE
6. ✅ At least 200 rows total

---

## Example Workflow

1. **Select game**: TOR vs BOS, 2024-01-15
2. **Watch broadcast**: Note all faceoffs in P3
3. **For each faceoff**:
   - Record time, zone, strength
   - Start 30-second timer
   - Label outcome (goal? event?)
   - Estimate visibility (or measure if possible)
4. **Export to CSV**: Append to `VALIDATION_TEMPLATE.csv`
5. **Repeat** for 200+ windows

---

## Validation Script

Once data collected, test it:

```bash
python scripts/validate_labeled_data.py data/validation/labeled_outcomes.csv
```

This checks:
- Column presence
- Value ranges
- Logical consistency (e.g., OT only in period=OT)

---

## Contact

Questions about labeling: hmvi-support@mlse.com

---

**Target**: 200 windows minimum, 500 ideal for robust validation.
