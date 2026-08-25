# Video Labeling Guide - 200 Windows

**Goal**: Label 200 actual game windows to measure sponsor value delivery  
**Time**: 5 minutes per window = ~17 hours total (2-3 weeks part-time)  
**Output**: Training data to retrain model on real sponsor outcomes

---

## What You're Measuring

For each 30-second window, watch broadcast video and label:

### **1. DED Logo Visibility** (0-30 seconds)
Count total seconds DED board logo is clearly visible on TV broadcast.

**Clear visibility = can read brand name from standard viewing distance**

- ✅ Count: Center ice camera, logo in focus, ≥30% of frame height
- ❌ Don't count: Blurry, <20% frame, zoomed in (physical boards showing)
- ❌ Don't count: Replays showing old DED ads (only live broadcast)

**Record**: `visibility_seconds` (0-30)

### **2. Replay Within 2 Minutes** (Yes/No)
Did broadcast replay this moment within 2 minutes?

**Replay = any slow-motion or instant replay showing the window timestamp**

- ✅ Count: Goal replay, save replay, hit replay, contested call
- ✅ Count: Split-screen replay while play continues
- ❌ Don't count: Coach/player reaction shots (not the play itself)

**Record**: `replay_occurred` (0 or 1)

### **3. Brand Safety** (Clean/Medium/High Risk)
Any brand-unsafe content visible during window?

- **Clean** (0): Normal hockey, celebrations, saves
- **Medium** (-5%): Minor penalties, arguing, hard (but clean) hits  
- **High** (-15%): Fighting, blood, injury, player down, gross unsportsmanlike

**Record**: `brand_safety` (clean/medium/high_risk)

### **4. Camera Angle Quality** (1-5 scale)
How good was primary camera angle for DED visibility?

- **5**: Center ice, boards prominent, perfect angle
- **4**: Center ice, slight angle, boards visible 80%+ of window
- **3**: Off-center or zoomed, boards visible 50-80%
- **2**: Corner angle or tight zoom, boards visible <50%
- **1**: No DED boards visible (behind-net cam, bench cam)

**Record**: `camera_quality` (1-5)

---

## Composite Target

After labeling, calculate:

```python
sponsor_value_delivered = (
    (visibility_seconds >= 3) AND 
    (replay_occurred == 1 OR visibility_seconds >= 10) AND
    (brand_safety != 'high_risk')
)
```

**This becomes your training target** (replaces `high_value_event_next_30_sec`)

---

## Sampling Strategy

**Don't label randomly.** Use stratified sampling:

### **Distribution**
- 40 windows: Period 1, tied/close game
- 40 windows: Period 2, tied/close game  
- 60 windows: Period 3, tied/close game (over-sample high-leverage)
- 30 windows: Overtime (if available)
- 30 windows: Blowouts (any period) - negative examples

### **Coverage**
- 50% home games (camera angles consistent)
- 50% away games (test generalization)
- Mix of: Power play, even strength, penalty kill
- Mix of: Goals scored, saves, neutral play

---

## Labeling Template (CSV)

```csv
window_id,game_id,period,time,visibility_seconds,replay_occurred,brand_safety,camera_quality,notes
1,2024020653,3,17:23,12,1,clean,5,"Goal scored, replayed 3x"
2,2024020653,1,05:45,4,0,clean,3,"Routine faceoff, off-center cam"
3,2024020654,3,02:15,18,1,medium,5,"OT goal, minor scrum after"
...
```

---

## Quick Start (First 10 Windows)

1. Pick 1 recent TOR home game (local broadcast)
2. Find 10 windows: 2 per period (P1, P2, P3) + 4 high-leverage (final 5 min)
3. Label using template above
4. Takes ~50 minutes
5. **Validate**: Do high-leverage windows have higher `sponsor_value_delivered`?
6. If YES → continue to 200. If NO → model hypothesis may be wrong.

---

## Tools Needed

- NHL.tv or broadcast archive access
- Spreadsheet (Google Sheets, Excel)
- Stopwatch or frame-by-frame player
- 2 monitors (video + labeling sheet)

---

## Expected Results

After labeling 200 windows and retraining:
- **AUC**: 0.65-0.72 (vs 0.52 now)
- **Lift**: 2.0-2.8× (vs 1.16× now)
- **Proof**: 8/10 (video-verified sponsor value)

Total investment: 17 hours labeling + 1 week retraining = **$40-48M revenue unlocked**
