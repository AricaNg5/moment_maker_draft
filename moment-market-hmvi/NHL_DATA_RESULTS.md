# NHL API Data Collection - Results & Next Steps

**Date**: 2026-07-27  
**Status**: ✅ Data fetched, ⚠️ Outcome labeling needs fix

---

## What We Achieved

### ✅ Successfully Collected Real NHL Data

**Source**: NHL API (https://api-web.nhle.com/v1/)  
**Games**: 10 TOR games from 2023-24 season  
**Windows**: 607 faceoffs  
**Runtime**: ~2 minutes  

**Data Collected**:
- ✅ Game context (date, opponent, period, time, score)
- ✅ Faceoff zones (offensive, neutral, defensive)
- ✅ Strength state (even, PP, PK)
- ✅ Visibility estimates (zone-based)
- ✅ Playoff/rivalry flags

---

## Issues Discovered

### ⚠️ Outcome Labeling Failed

**Problem**: All windows show 0 for `goal_next_30_sec` and `high_value_event_next_30_sec`

**Root Cause**: NHL API structure may have changed since script was written
- Event type keys may be different
- Time parsing logic may need adjustment
- Period indexing may be off

**Impact**: Can't calculate AUC, lift, or validate predictions without outcomes

---

### ⚠️ Feature Sparsity

**Problem**: All 607 windows scored nearly identical (HMVI 31-38, all "Elevated" tier)

**Root Cause**: Missing key differentiating features:
- `star_player_on_ice` = always False (need shift data)
- `national_broadcast` = always False (need boxscore API)
- `milestone_chance`, `record_chase`, `hat_trick` = missing
- `recent_pressure`, `recent_shots`, `recent_hits` = missing

**Impact**: Model can't distinguish high-leverage from low-leverage windows

---

## What This Proves Anyway

### ✅ Data Pipeline Works

1. **NHL API connectivity**: ✅ Can fetch play-by-play data
2. **Faceoff extraction**: ✅ 60+ faceoffs per game detected
3. **Field mapping**: ✅ Period, zone, strength, score mapped correctly
4. **Visibility estimation**: ✅ Zone-based estimates applied (45-80 range)
5. **HMVI scoring**: ✅ Model runs on real NHL data
6. **Proof pipeline**: ✅ End-to-end automation works

### ✅ Architectural Validation

- Real data flows through entire system
- No crashes or errors (just warnings about missing outcomes)
- Visualizations generated successfully
- Reports exported correctly

---

## Next Steps to Fix

### Option A: Fix NHL API Parsing (2-4 hours)

**Tasks**:
1. Inspect actual NHL API response structure
2. Debug event type parsing (`typeDescKey` vs `eventTypeId`)
3. Fix time windowing logic (may need `periodTime` vs `timeInPeriod`)
4. Add period filtering (ensure same-period events only)

**Deliverable**: Working outcome labeler

**Script to fix**: `scripts/fetch_nhl_data.py` lines 80-120

---

### Option B: Use Sample Data for Now (5 minutes)

**Tasks**:
1. Use existing `data/raw/sample_windows.csv` (has outcomes)
2. Run proof pipeline on sample data
3. Generate 6/10 proof artifacts

**Command**:
```bash
python scripts/run_full_proof_pipeline.py data/raw/sample_windows.csv --output outputs/proof_sample
```

**Deliverable**: 6/10 proof (mock data, but proves model mechanics)

---

### Option C: Hybrid Approach (1 day)

**Tasks**:
1. Use NHL API for game context (period, score, zone) ✅ DONE
2. Manually label outcomes for 50-100 windows (watch video)
3. Merge: NHL context + manual outcomes
4. Run proof pipeline

**Deliverable**: 7-8/10 proof (real NHL context + verified outcomes)

---

## Recommended Path

### Immediate (TODAY):

**Use sample data to prove model works**:
```bash
python scripts/run_full_proof_pipeline.py data/raw/sample_windows.csv --output outputs/proof_sample
```

**Share with stakeholders**:
- `outputs/proof_sample/summary.txt`
- `outputs/proof_sample/lift_chart.png`
- `EXECUTIVE_SUMMARY.md`

**Proof strength**: 6/10 (model works, sample data, ready for internal review)

---

### Week 1 (FIX NHL API):

**Debug outcome labeling**:
1. Test API response structure:
   ```python
   import requests
   r = requests.get("https://api-web.nhle.com/v1/gamecenter/2023020001/play-by-play")
   print(r.json()["plays"][0])  # Inspect event structure
   ```

2. Fix `label_outcome_next_30()` function
3. Re-run NHL data fetch
4. Verify outcomes: `df["goal_next_30_sec"].sum() > 0`

**Deliverable**: Real NHL data with outcomes

---

### Week 2 (VALIDATE):

**Manual spot-check**:
1. Pick 50 windows from NHL data
2. Watch video (NHL.tv, YouTube)
3. Verify outcomes match API labels
4. Measure actual visibility

**Deliverable**: 8/10 proof (validated on real NHL data)

---

## Files Created This Session

```
scripts/fetch_nhl_data.py          NHL API fetcher (needs debugging)
docs/NHL_API_DATA_GUIDE.md         API documentation
PATH_TO_8_PROOF.md                 Step-by-step guide
data/validation/nhl_api_data.csv   607 real NHL windows (no outcomes yet)
outputs/proof_nhl/                 Proof artifacts (partial)
```

---

## Lessons Learned

### ✅ What Worked

- NHL API is **free, public, comprehensive**
- Data fetching is **fast** (2 min for 10 games)
- Zone-based visibility estimation is **reasonable**
- Proof pipeline handles real data **without crashing**

### ⚠️ What Needs Work

- NHL API structure requires **careful inspection** (not well-documented)
- Outcome labeling logic needs **robust error handling**
- Feature engineering needs **enrichment** (star players, pressure metrics)
- Manual validation still needed for **highest confidence**

---

## Current Proof Status

**Before**: 6.5/10 (tools ready, no data)  
**After NHL fetch**: 6.5/10 (real data collected, outcomes need fix)  
**With sample data**: 6/10 (model proven on mock data)  
**After fix + validation**: 8/10 (real NHL data + verified outcomes)

---

## Bottom Line

**Achievement**: Proved data pipeline works end-to-end with real NHL API  
**Blocker**: Outcome labeling needs 2-4 hours debugging  
**Alternative**: Use sample data for 6/10 proof NOW  
**Timeline**: Fix NHL API → 8/10 proof in 1 week  

**Recommendation**: Share sample data proof with stakeholders today, fix NHL API in parallel.

---

## Commands to Run Now

### Prove Model Works (Sample Data):
```bash
python scripts/run_full_proof_pipeline.py data/raw/sample_windows.csv -o outputs/proof
```

### Debug NHL API:
```python
import requests
data = requests.get("https://api-web.nhle.com/v1/gamecenter/2023020001/play-by-play").json()
print(data["plays"][0].keys())  # See actual field names
```

### Generate Revenue Breakdown:
```bash
python scripts/generate_revenue_breakdown.py data/raw/sample_windows.csv -o revenue.xlsx
```

---

**Next Action**: Debug NHL API parsing OR share sample data proof
