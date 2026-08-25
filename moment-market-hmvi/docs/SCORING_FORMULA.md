# HMVI Scoring Formula Reference Card

**Version**: 2.0 (Moment Market Model)  
**Last Updated**: 2026-07-27

---

## Composite Score (0-100)

```
HMVI Score = 0.35 × Hockey Moment (0-100)
           + 0.25 × Replay Value (0-100)
           + 0.20 × Sponsor Visibility (0-100)
           + 0.10 × Sponsor Fit (0-100)
           + 0.05 × Demand/Scarcity (0-100)
           + 0.05 × Confidence (0-100)
           − Brand Safety Penalty (0-25)
```

**Result**: Clamped to [0, 100]

---

## Component 1: Hockey Moment (35% weight, max 100 points)

**Measures**: In-game leverage and event probability

### Game Leverage (max 25)
```
Base score by state:
  • Tied: 12 pts
  • One-goal game: 10 pts
  • Two-goal game: 5 pts
  • Blowout (3+): 1 pt

Modifiers:
  + 5  if Period 3 AND ≤5 min remaining
  + 6  if Overtime
  + 6  if Playoff game
  + 6  if Elimination game
```

### Star Context (max 20)
```
  + 8  if Star player on ice (top-3 TOI)
  + 4  if Top line on ice
  + 3  if Opponent star on ice
  + 4  if Milestone chance active
  + 3  if Hat trick opportunity
  + 6  if Record chase active
```

### Scoring Probability (max 15)
```
Strength state:
  • Power play: 6 pts
  • 5-on-3: 9 pts
  • Even strength: 0 pts

Modifiers:
  + 5  if Goalie pulled
  + 3  if Offensive zone faceoff
  + 2  if Recent pressure = high
  + 2  if Recent HDC (high-danger chances) ≥2
```

### Ice Location (max 15)
```
Zone:
  • Offensive: 10 pts
  • Neutral: 5 pts
  • Defensive: 2 pts

  + 3  if Strong-side faceoff
```

### Momentum (max 10)
```
  + 3  if Recent shots for ≥3
  + 2  if Recent penalties ≥1
  + 2  if Recent hits ≥4
  + 1  if Recent giveaways ≥1
  + 2  if Recent takeaways ≥1
  + 1  if Recent shots against ≥3
```

### Scarcity (max 8)
```
  + 2  if P3 with ≤5 min remaining
  + 4  if Overtime
  + 2  if Elimination game
```

**Total Hockey Moment**: Sum of above, clamped to 100, scaled to 0-100 range

---

## Component 2: Replay Value (25% weight, max 100 points)

**Measures**: Broadcast reach and replay likelihood

```
  + 2  if National broadcast
  + 1  if Saturday night game
  + 2  if Rivalry game
  + 2  if Playoff game
  + 2  if Social velocity = high
  + 1  if Crowd intensity = high
  + (replay_likelihood / 100) × 30 pts
  + Audience size multiplier (1.0-2.5×)
```

**Replay Likelihood** (0-100 input): Model-predicted probability this moment gets replayed on broadcast/social based on:
- Goal in next 30 sec
- Penalty/fight in next 30 sec
- Big hit/save in next 30 sec

**Audience Size**: Based on broadcast tier (regional=1.0×, national=1.8×, playoff=2.5×)

---

## Component 3: Sponsor Visibility (20% weight, max 100 points)

**Measures**: Board ad visibility quality

```
Visibility Score (0-100 input) adjusted by:
  • Camera angle quality (front boards = 100, side boards = 70, corners = 40)
  • Obstruction likelihood (players/refs blocking = -20)
  • Typical exposure seconds (8-12 sec = 100, <5 sec = 50)

Converted to 0-100 scale:
  visibility_score × 1.0
```

**Note**: Visibility score is typically provided by video analysis (actual) or predicted by camera position model.

---

## Component 4: Sponsor Fit (10% weight, max 100 points)

**Measures**: Brand alignment with moment context

```
Base: sponsor_fit_score (0-100 input)

Preferred contexts match: +8 per match (max +25)
Excluded contexts match: -20 per match

Example:
  • Beer sponsor + "goal celebration" context: +8
  • Insurance sponsor + "fight" context: -20
```

**Default**: 75 (neutral fit) when sponsor category unknown

---

## Component 5: Demand/Scarcity (10% weight, max 100 points)

**Measures**: Market demand and inventory scarcity

```
Demand Level:
  • High: 80 pts
  • Medium: 50 pts
  • Low: 20 pts

Scarcity Multiplier (0.8-1.6×):
  • Based on tier rarity this week vs. season baseline
  • Historic windows in April: 1.6× (scarce)
  • Historic windows in October: 0.8× (plentiful)

Final: demand_level × scarcity_multiplier
```

---

## Component 6: Confidence (5% weight, max 100 points)

**Measures**: Model certainty in the score

```
Confidence factors:
  • Data completeness (missing features = penalty)
  • Prediction variance (high variance = penalty)
  • Historical calibration (early season = penalty)

Ranges:
  • 85-100: High confidence
  • 65-84: Medium confidence
  • <65: Low confidence (flag for review)
```

**Low confidence triggers manual review for Clutch+ tiers**

---

## Brand Safety Penalty (0 to -25 points)

**Deducted from final composite score**

```
Risk Level:
  • Low: 0 pts
  • Medium: -8 pts
  • High: -25 pts

Triggers:
  • Fight on ice
  • Player injury visible
  • Controversial penalty
  • Obscenity caught on mic
```

**Note**: Analysis team flags these during post-game review. Automated detection in development.

---

## Tier Assignment

| HMVI Score | Tier | Multiplier |
|-----------|------|-----------|
| 0-25 | Standard | 1.0× |
| 26-45 | Elevated | 1.5× |
| 46-65 | Premium | 2.5× |
| 66-80 | Clutch | 4.0× |
| 81-92 | Iconic | 6.0× |
| 93-100 | Historic | 10.0× |

---

## Price Calculation (Rule-Based Path)

```
Final Price = Base Price ($10,000)
            × Tier Multiplier (1.0-10.0×)
            × Visibility Adjustment (0.5-1.5×)
            × Demand Adjustment (1.0-1.5×)
            × Scarcity Multiplier (0.8-1.6×)
            × Category Elasticity (0.9-1.35×)
```

### Visibility Adjustment
```
visibility_score ≤30: 0.5×
30 < visibility ≤50: 0.75×
50 < visibility ≤70: 1.0×
70 < visibility ≤85: 1.25×
visibility >85: 1.5×
```

### Category Elasticity (Examples)
```
Beer sponsors:
  • Historic: 1.35×
  • Clutch: 1.10×
  • Standard: 0.90×

Banking sponsors:
  • Premium: 1.20×
  • Clutch: 1.05×
  • Historic: 1.00×
```

---

## Example Calculation

**Scenario**: TOR vs BOS, P3, 2:00 remaining, tied 3-3, PP, offensive zone, Matthews on ice

### Component Scores:
```
Hockey Moment:
  Game Leverage: 12 (tied) +5 (late P3) = 17
  Star Context: 8 (star) +4 (top line) = 12
  Scoring Prob: 6 (PP) +3 (offensive) = 9
  Ice Location: 10 (offensive) +3 (strong side) = 13
  Momentum: 3 (shots) +2 (pressure) = 5
  Scarcity: 2 (late P3) = 2
  TOTAL: 58/100 → scaled to 58

Replay Value:
  National broadcast: 2
  Rivalry game: 2
  Replay likelihood (85): 25.5
  Crowd high: 1
  TOTAL: 30.5/100 → scaled to 76

Sponsor Visibility:
  Visibility score: 85/100 → 85

Sponsor Fit:
  Base: 75
  Preferred "goal scoring": +8
  TOTAL: 83/100

Demand/Scarcity:
  Demand: high (80)
  Scarcity: 1.3× (Clutch windows rare)
  TOTAL: 80/100

Confidence:
  Complete data: 92/100

Brand Safety:
  Clean play: 0 penalty
```

### Composite HMVI:
```
= 0.35×58 + 0.25×76 + 0.20×85 + 0.10×83 + 0.05×80 + 0.05×92 - 0
= 20.3 + 19.0 + 17.0 + 8.3 + 4.0 + 4.6
= 73.2 → rounds to 73
```

**Tier**: Clutch (66-80 range)

### Price:
```
Base: $10,000
× Tier: 4.0
× Visibility (85): 1.25
× Demand (high): 1.5
× Scarcity: 1.3
× Category (beer): 1.10

= $10,000 × 4.0 × 1.25 × 1.5 × 1.3 × 1.10
= $143,550
```

**Final Price**: **$143,550** for this 30-second window

---

## Notes

1. **Legacy components** (`comp_game_leverage`, etc.) are retained for backward compatibility but not used in the main scoring path.

2. **Model-suggested price** may differ from rule-based price. The model path uses ML-predicted sponsor value instead of fixed tier multipliers.

3. **Confidence <65%** triggers manual review before selling Clutch+ inventory.

4. **All scores are deterministic** given the same inputs (same seed for any random components).

---

**For Questions**: hmvi-support@mlse.com
