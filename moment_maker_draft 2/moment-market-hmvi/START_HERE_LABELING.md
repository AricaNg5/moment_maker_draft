# START HERE - Video Labeling Instructions

## You Have 6 Windows Ready to Label

**File**: `windows_to_label_FIRST_10.csv`  
**Game**: BOS vs WSH, 2024-02-10 (Game ID: 2023020808)  
**Time**: ~30 minutes (5 min per window)

---

## What You Need

1. **Video access**: NHL.tv, broadcast archive, or recorded game
2. **The CSV file**: `windows_to_label_FIRST_10.csv`
3. **Spreadsheet app**: Excel, Google Sheets, or Numbers

---

## How to Label (Step-by-Step)

### **For Each Window**:

#### 1. Find the Moment
- Window 0: Period 1, 10:48 remaining, BOS penalty kill (4v5)
- Window 1: Period 1, 1:28 remaining, WSH power play (5v4)
- Window 2: Period 2, 8:13 remaining, WSH leading by 1
- Window 3: Period 2, 8:56 remaining, BOS down by 1
- Window 4: Period 3, 14:14 remaining, BOS down by 2
- Window 5: Period 3, 11:30 remaining, WSH up by 2

#### 2. Watch 30 Seconds
From the timestamp, watch the next 30 seconds of broadcast (NOT arena) video.

#### 3. Fill In Columns

**visibility_seconds** (0-30):
- Count seconds DED board logo is clearly visible on TV
- Must be readable, >30% of frame, in focus
- Example: 12 (boards visible 12 of 30 seconds)

**replay_occurred** (0 or 1):
- 1 if this moment was replayed within 2 minutes
- 0 if not replayed

**brand_safety** (clean/medium/high_risk):
- clean: Normal hockey
- medium: Minor penalty, arguing
- high_risk: Fight, blood, injury

**camera_quality** (1-5):
- 5: Center ice, boards prominent
- 3: Off-center, boards visible 50-80%
- 1: No DED boards visible

**notes**: Any observations
- "Goal scored, replayed 3x"
- "Routine faceoff"
- "Behind-net camera entire window"

**sponsor_value_delivered** (0 or 1):
- Calculate: (visibility ≥3 sec) AND (replay=1 OR visibility ≥10 sec) AND (safety≠high_risk)
- 1 if TRUE, 0 if FALSE

---

## Quick Reference Card

```
VISIBILITY_SECONDS (0-30)
✅ Count: DED boards on TV, clear, readable
❌ Skip: Blurry, zoomed in (physical boards), replays

REPLAY_OCCURRED (0 or 1)
✅ 1: Slow-mo or instant replay within 2 min
❌ 0: No replay

BRAND_SAFETY (clean/medium/high_risk)
✅ clean: Normal play
⚠️ medium: Minor penalty, argument
❌ high_risk: Fight, injury, blood

CAMERA_QUALITY (1-5)
5: Perfect center ice view
3: Off-center, boards 50-80% visible
1: No boards visible

SPONSOR_VALUE (0 or 1)
Formula: (vis≥3) AND (replay=1 OR vis≥10) AND (safe≠high)
```

---

## Example (Filled)

```csv
window_id,game_id,period,minutes_remaining,visibility_seconds,replay_occurred,brand_safety,camera_quality,notes,sponsor_value_delivered
0,2023020808,1,10.8,8,0,clean,4,"PK faceoff, boards visible",0
1,2023020808,1,1.47,15,1,clean,5,"PP goal, replayed 2x",1
```

---

## After Labeling 6 Windows

**Save the file**, then check:

1. Do high-leverage moments (Windows 1, 2, 3) have higher `sponsor_value_delivered` than routine moments (Windows 0, 4, 5)?

2. Count:
   - `sponsor_value_delivered = 1`: ___ windows
   - `sponsor_value_delivered = 0`: ___ windows

**If YES** (high-leverage correlates with value):
- ✅ Continue to 200 windows
- Model hypothesis is correct

**If NO** (no correlation):
- ⚠️ Pivot to simpler model using only NHL play-by-play features
- Current components don't predict sponsor value

---

## Get Help

**Video access issues**: Contact MLSE media/broadcast team  
**Questions on labeling**: See `VIDEO_LABELING_GUIDE.md`  
**Technical issues**: Check `EXPLAINER_FOR_STAKEHOLDERS.md`

---

**Start with Window 0. Takes ~30 minutes total. This validates whether the model hypothesis is correct before scaling to 200 windows.**
