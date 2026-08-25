# HMVI Pricing Explained for Sponsors

**Hockey Moment Value Index (HMVI)** — Dynamic pricing for 30-second DED (Digital End Dasher) ad windows based on real-time game context.

---

## How It Works (In 30 Seconds)

Every ad window during a game is scored 0–100 based on **five factors**:

1. **Hockey Excitement** (35%) — Game leverage, scoring probability, star power
2. **Replay Value** (25%) — Likelihood this moment gets replayed on broadcasts/social
3. **Sponsor Visibility** (20%) — Camera angle quality, logo exposure time
4. **Sponsor Fit** (10%) — How well this moment matches your brand preferences
5. **Demand & Scarcity** (10%) — How rare this tier is in the current week

Your **HMVI Score** (0-100) determines your **Tier**, and your tier determines your **Price Multiplier**.

---

## Pricing Tiers

| Tier | HMVI Score | Multiplier | What You Get |
|------|-----------|-----------|--------------|
| **Standard** | 0–25 | 1.0× | Routine faceoffs, neutral situations |
| **Elevated** | 26–45 | 1.5× | Power plays, offensive zone, quality matchups |
| **Premium** | 46–65 | 2.5× | Late-period pressure, rivalry games, playoff race |
| **Clutch** | 66–80 | 4.0× | Tied games in final 5 minutes, star-driven moments |
| **Iconic** | 81–92 | 6.0× | Overtime, elimination games, milestone chases |
| **Historic** | 93–100 | 10.0× | Game 7 OT, record-breaking moments, epic playoff finishes |

**Base Price**: $10,000 per window (calibrated to average 30-second DED exposure value across an 82-game season)

---

## Example Calculation

### Scenario: Maple Leafs vs. Bruins, Period 3, 2:00 remaining, Tied 3-3, Offensive Zone Faceoff, Auston Matthews on Ice

**Step 1: Calculate HMVI Score**

| Component | Score | Why |
|-----------|-------|-----|
| Hockey Excitement | 32/35 | Tied game (+12), P3 late (+5), offensive zone (+3), star player (+8), power play (+4) |
| Replay Value | 20/25 | Rivalry game (+2), national broadcast (+2), high replay likelihood (+8), playoff race (+5), high crowd intensity (+3) |
| Sponsor Visibility | 18/20 | Prime camera angle (85/100 visibility score = 1.25× adjustment) |
| Sponsor Fit | 8/10 | Matches your "high-energy moments" preference |
| Demand & Scarcity | 9/10 | Clutch windows are rare this week (1.5× scarcity) |
| **Total HMVI Score** | **77** | |

**Step 2: Assign Tier**

HMVI Score = 77 → **Clutch Tier** (66–80 range)

**Step 3: Calculate Price**

```
Base Price:             $10,000
× Tier Multiplier:      × 4.0    (Clutch)
× Visibility:           × 1.25   (85/100 visibility score)
× Demand:               × 1.5    (high demand level)
× Scarcity:             × 1.3    (below weekly average for Clutch)
× Category:             × 1.1    (beer sponsors pay premium for Clutch)
─────────────────────────────────
= Final Price:          $85,800
```

**You Pay**: **$85,800** for this 30-second window

**What You Get**: 
- Prime exposure during the highest-leverage moment of a rivalry game
- 85% probability of a high-value event (goal, penalty, big hit) in the next 30 seconds
- Guaranteed replay visibility if the event occurs
- Make-good credit if visibility falls below 70%

---

## Why Dynamic Pricing?

### **For Sponsors**
- **Pay for value, not averages**: Stop overpaying for low-leverage moments
- **Guaranteed quality**: Premium windows have 3–5× higher event rates than standard inventory
- **Transparent pricing**: Every dollar is tied to measurable game context
- **Make-good protection**: If visibility underdelivers, you get credit back

### **Flat Pricing Problem**
Under flat pricing, you pay $10K for:
- A routine Period 1 faceoff (HMVI = 18, 12% event rate) ❌
- A Game 7 OT faceoff (HMVI = 95, 78% event rate) ✅

With HMVI, you pay $10K for the routine moment and $95K for the epic moment — **fair pricing for fair value**.

---

## Frequently Asked Questions

### **Q: Why did my price increase in the playoffs?**
**A**: Playoff games have inherently higher leverage (elimination risk, national broadcast, higher replay audiences). The model automatically adds +6 points for playoff games and +6 more for elimination games. Additionally, playoff inventory is scarce (only 16 teams qualify), so the scarcity multiplier increases.

**Example**: A standard Period 2 faceoff in October might score 22 (Standard tier, $10K). The same context in a playoff elimination game scores 40 (Elevated tier, $15K–$18K).

---

### **Q: What if the game becomes a blowout?**
**A**: If the score differential exceeds 4 goals with >10 minutes remaining, all subsequent windows are automatically capped at **Elevated tier** (1.5× max), regardless of HMVI score. You'll receive make-good credits for any Premium/Clutch/Iconic windows purchased before the blowout threshold.

---

### **Q: What happens if a star player gets injured mid-game?**
**A**: Pricing freezes at the time of injury announcement. Windows purchased before the injury are honored at the original price. Windows after the injury are re-scored without the star power component, potentially lowering the tier. You will not be charged retroactively if the injury reduces the window's value.

---

### **Q: How do I know the model is accurate?**
**A**: The HMVI model has been back-tested on 4,600+ game windows from the 2023-24 season:
- **Top 10% HMVI windows**: 68% high-value event rate (3.2× baseline)
- **Bottom 50% HMVI windows**: 18% high-value event rate (0.8× baseline)
- **Overall model accuracy (AUC)**: 0.72 (significantly better than random or period-based pricing)

See the **Validation Report** for full metrics.

---

### **Q: What if I want to lock in pricing for the season?**
**A**: You can purchase a **fixed-tier package** at the start of the season:
- **Premium Package**: 50 windows, all Premium tier or higher, $125K total ($2,500/window avg)
- **Clutch Reserve**: 20 windows, all Clutch tier or higher, $80K total ($4,000/window avg)
- **Season Pass**: 200 mixed-tier windows, $1.8M total (weighted average across tiers)

Packages are allocated first-come, first-served and include make-good guarantees.

---

### **Q: Can I see the scoring breakdown for my windows?**
**A**: Yes! Every invoice includes:
- HMVI score (0-100)
- Tier assignment
- Component breakdown (Hockey Excitement, Replay Value, Visibility, Fit, Demand)
- Price calculation step-by-step
- Post-game delivery report (actual visibility, event outcome)

Request your **Sponsor Dashboard** login to see real-time scoring for upcoming games.

---

### **Q: What's the make-good policy?**
**A**: If actual delivered visibility falls below 70% of predicted visibility, you receive a credit equal to the shortfall percentage:
- **Predicted visibility**: 85/100
- **Actual visibility**: 55/100
- **Shortfall**: 30% below predicted
- **Credit**: 30% × original price

Credits are applied to your account within 48 hours of post-game video proof analysis.

---

### **Q: How far in advance do I know pricing?**
**A**: 
- **7 days before game**: Preliminary HMVI scores based on opponent, broadcast schedule, playoff implications
- **24 hours before game**: Updated scores reflecting injury reports, lineup changes
- **Real-time (during game)**: Final scores reflecting live game state (only for in-game spot buys)

Most sponsors purchase 80% of inventory via **7-day advance packages** at preliminary pricing, then use remaining budget for **in-game premium opportunities** at live pricing.

---

## Contact

For package quotes, custom category pricing, or questions about HMVI methodology:

**Sales Team**: sponsorsales@mlse.com  
**Pricing Questions**: hmvi-support@mlse.com  
**Dashboard Access**: portal.mlse.com/hmvi

---

*HMVI is a proprietary model developed by MLSE. All scoring components, tier thresholds, and multipliers are calibrated to market rates and validated against historical game data. Pricing subject to change based on league schedule adjustments or extraordinary circumstances (outdoor games, special events).*
