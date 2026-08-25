# Scoring Formula Analysis

## Current State (2026-07-28)

### Observed Score Ranges

**Component Scores (0-100 scale):**
- Hockey Moment: 26-44 (18-point range)
- Replay Value: 40-59 (19-point range)
- Sponsor Visibility: 36-58 (22-point range)
- Sponsor Fit: 75 (constant - no variation)
- Demand/Scarcity: 32 (constant - no variation)
- Confidence: 60-79 (19-point range)

**Final HMVI Score:**
- Observed: 33-60 (27-point range)
- Theoretical: 0-100

### Why Scores Don't Reach 0-100

**The formula is mathematically correct:**
```python
HMVI = 0.35 × Hockey + 0.25 × Replay + 0.20 × Visibility + 
       0.10 × Fit + 0.05 × Demand + 0.05 × Confidence
```

**The issue: Regular season games are inherently similar**

1. **Most games are competitive** (tied/one-goal) → Leverage always moderate
2. **Most games have stars** → Star context always present
3. **Visibility is estimated at ~50-60** → No variation (needs video data)
4. **Fit is hardcoded at 75** → Not sponsor-specific
5. **Demand is hardcoded at 32** → Not market-driven

### What Would Create 0-100 Range

**Score = 0 would require:**
- Blowout game (7+ goal lead)
- Period 1, 20:00 remaining
- No stars on ice
- Defensive zone
- No shots/penalties/hits recently
- Low visibility (0/100)
- No replay potential
- Low confidence

**Score = 100 would require:**
- Overtime, tied, elimination game
- 5-on-3 power play, offensive zone
- Multiple stars on ice, milestone chance
- High danger chances, 5+ recent shots
- Perfect visibility (100/100)
- National broadcast, Saturday night
- High confidence

**Reality:** Regular season games score 30-60 because they're variations of "competitive hockey with moderate context"

## Solutions

### Option A: Accept Reality (CURRENT APPROACH ✅)
- Regular season games ARE similar (30-60 range)
- Adjust tier thresholds to match: Standard (0-42), Premium (42-50), Clutch (50+)
- Works for pilot, honest about limitations
- **Pros:** Truthful, works with current data
- **Cons:** "HMVI score 45" sounds mediocre even if it's premium

### Option B: Normalize Components (RECOMMENDED FOR V2)
Stretch each component to use full 0-100 range based on observed data:

```python
def normalize_to_range(score, observed_min, observed_max, target_min=0, target_max=100):
    """Stretch observed range to target range"""
    if observed_max == observed_min:
        return 50  # Constant scores map to midpoint
    normalized = (score - observed_min) / (observed_max - observed_min)
    return target_min + (normalized * (target_max - target_min))

# Apply to each component
hockey_normalized = normalize(hockey_raw, min=20, max=50, target_max=100)
replay_normalized = normalize(replay_raw, min=35, max=65, target_max=100)
# etc.
```

**Pros:**
- Uses full 0-100 range
- Better tier separation
- Scores "feel" more dramatic

**Cons:**
- Loses absolute meaning (45 today ≠ 45 tomorrow)
- Need to recalibrate thresholds
- Requires ongoing monitoring of min/max values

### Option C: Add Extreme Events (LONG-TERM)
Expand data to include:
- Playoff elimination games (would score 80-100)
- Blowout games in period 1 (would score 0-20)
- Overtime goals (would score 90+)

**Pros:** Natural 0-100 distribution
**Cons:** MLSE doesn't control playoff inventory (NHL owns 100%)

### Option D: Fix Constant Components (QUICK WIN 🎯)

**Sponsor Fit (currently constant 75):**
- Make sponsor-specific: Beer brand scores higher during celebrations
- Tech brand scores higher during analytics segments
- Youth brand scores higher when young stars are on ice

**Demand/Scarcity (currently constant 32):**
- Use real market data: rivalry games +20, Saturday night +15
- Late-season playoff race +25
- Opening night +20

**Visibility (currently estimated 50-60):**
- Video-verify 200 windows to get actual visibility scores
- Camera angle affects visibility: offensive zone = higher
- This alone would add 20+ points of range

## Recommendation

**For Pilot (Next 6 Weeks):**
1. ✅ Keep current thresholds (0-42, 42-50, 50+) - already done
2. ✅ Document that scores reflect "regular season similarity"
3. 🎯 **Quick win:** Fix Demand/Scarcity to use game context (rivalry, day of week, playoff race)
   - Would expand range from 33-60 to ~25-70
   - 2 hours of work
4. 🎯 **Medium win:** Add sponsor-specific fit scoring
   - Would make Fit component vary by sponsor
   - 4 hours of work

**For Production (After Video Validation):**
1. Video-verify visibility scores (200 windows)
2. Implement Option B normalization
3. Retrain tier thresholds on normalized 0-100 scale
4. Target distribution: Standard (0-40), Premium (40-70), Clutch (70-100)

## Current vs. Target

| Component | Current Range | Target Range | How to Get There |
|-----------|---------------|--------------|------------------|
| Hockey Moment | 26-44 | 15-85 | Add playoff/blowout games OR normalize |
| Replay Value | 40-59 | 10-95 | Video verification of actual replays |
| Visibility | 36-58 | 5-95 | Video verification of camera angles |
| Sponsor Fit | 75 (constant) | 40-100 | Sponsor-specific scoring |
| Demand | 32 (constant) | 20-90 | Real market data (rivalry, time, playoff race) |
| Confidence | 60-79 | 30-95 | Model uncertainty quantification |

## Next Steps

1. **Immediate (2 hours):** Implement dynamic Demand scoring based on game context
2. **This week (4 hours):** Implement sponsor-specific Fit scoring
3. **Next 2 weeks:** Video-verify 50 windows to test Visibility variation
4. **Next 6 weeks:** Full video verification (200 windows) + normalization

This would expand range from 33-60 to approximately 20-80, making tiers more meaningful.
