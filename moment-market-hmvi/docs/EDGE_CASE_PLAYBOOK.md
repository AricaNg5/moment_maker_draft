# HMVI Edge Case Playbook

**Purpose**: Operational decision rules for handling non-standard game scenarios that fall outside normal HMVI scoring parameters.

**Owner**: Revenue Operations & Sales Teams  
**Last Updated**: 2026-07-27  
**Review Cycle**: Quarterly or after major incidents

---

## Decision Framework

All edge cases follow this hierarchy:

1. **Sponsor Protection First** — When in doubt, favor make-good credits over disputed charges
2. **Model Confidence Threshold** — If confidence <65%, flag for manual review before selling Clutch+ tiers
3. **Pricing Freeze Principle** — Once a window is sold, price is locked unless extraordinary circumstances apply
4. **Documentation Requirement** — All manual overrides must be logged in the pricing audit trail

---

## Scenario 1: Blowout Games

### **Definition**
Score differential ≥4 goals with >10 minutes remaining in regulation

### **Trigger Conditions**
- Period 2: 5–1 score with >12 minutes left
- Period 3: 6–2 score with >15 minutes left
- Any period: 7+ goal differential

### **Pricing Policy**

```
IF (score_diff ≥ 4) AND (minutes_remaining > 10):
    THEN cap_all_future_windows_at("Elevated", max_multiplier=1.5)
    AND flag_unsold_premium_inventory_for_repricing()
```

**Implementation**:
1. System automatically caps tier at **Elevated** (1.5× max) for all unsold windows
2. Previously sold Premium/Clutch/Iconic windows remain honored at original price
3. Sponsor receives make-good credit = (original_tier_multiplier - 1.5) × base_price
4. Credit applied within 24 hours of blowout trigger

**Exception**: If the trailing team stages a comeback (score_diff drops below 3), normal pricing resumes for subsequent windows.

**Example**:
- Period 2, 5:00 remaining, TOR leads 5-1 over ARI
- Unsold P3 windows originally priced at Premium ($25K) → repriced to Elevated ($15K)
- Sponsor who bought a P3 Clutch window ($40K) before the blowout → receives $25K make-good credit

---

## Scenario 2: Star Player Injury

### **Definition**
Top-3 TOI player (by rolling 10-game average) exits game due to injury and does not return

### **Trigger Conditions**
- Confirmed injury announcement (bench/medical staff)
- Player does not return to ice within 5 minutes
- Player is top-3 in TOI among forwards or defensemen

### **Pricing Policy**

```
ON injury_confirmed(player):
    freeze_pricing_at(timestamp=injury_announcement)
    FOR windows_sold_before_injury:
        honor_at_original_price()
    FOR windows_sold_after_injury:
        recalculate_hmvi_score(star_player_on_ice=False)
        IF new_tier < original_tier:
            charge_at_lower_tier()
```

**Implementation**:
1. **Pricing Freeze**: All windows from injury timestamp forward are re-scored without star power component
2. **Pre-Injury Windows**: Honored at original price (sponsor paid for the risk/reward)
3. **Post-Injury Windows**: Re-scored, potentially dropping 8-12 HMVI points (loss of star power + milestone/story context)
4. **No Retroactive Charges**: Sponsors are never charged more after an injury

**Example**:
- Auston Matthews injured at 12:00 P2
- Windows purchased before 12:00 P2 → original price ($40K Clutch window stays $40K)
- Windows after 12:00 P2 → re-scored (Clutch 77 → Premium 65), priced at Premium tier ($25K)

---

## Scenario 3: Overtime & Shootouts

### **Overtime (3v3, 5 minutes)**

**Policy**: OT windows automatically receive +6 HMVI points (game leverage bonus). No cap, no exceptions.

**Pricing**: Standard HMVI tiers apply. Most OT windows score Clutch (70-80) or Iconic (85-92).

**Make-Good**: If OT ends in <2 minutes (quick goal), sponsors receive 50% credit due to reduced exposure time.

### **Shootout**

**Policy**: Shootout windows are **pre-priced at Elevated tier (1.5×)** regardless of HMVI score.

**Rationale**: Shootouts lack in-game action (board ads are visible but context is low). Sponsors pay for the "event moment" not the hockey leverage.

**Exception**: Playoff overtime never goes to shootout (continuous 5v5). Playoff OT pricing has no cap.

---

## Scenario 4: Low Model Confidence

### **Definition**
Model confidence score <65% (typically due to missing data, unusual lineup, or first-of-season games)

### **Trigger Conditions**
- Missing key input features (>3 columns null)
- First 5 games of season (insufficient historical context)
- Emergency goalie starts
- Unusual roster (7+ call-ups from AHL)

### **Pricing Policy**

```
IF model_confidence < 0.65:
    IF predicted_tier IN ("Clutch", "Iconic", "Historic"):
        flag_for_manual_review()
        suggest_conservative_tier = tier_minus_one(predicted_tier)
    ELSE:
        proceed_with_predicted_tier()
```

**Implementation**:
1. System flags low-confidence Clutch+ windows for Revenue Ops review
2. Reviewer chooses:
   - **Sell at predicted tier**: High-risk, high-reward (monitor closely)
   - **Downgrade one tier**: Conservative (e.g., Clutch → Premium)
   - **Hold inventory**: Don't sell until confidence improves
3. All low-confidence windows include a make-good guarantee (±1 tier protection)

**Example**:
- First game of season, missing opponent historical data
- Window scored Clutch (HMVI=72) with 58% confidence
- Revenue Ops downgrades to Premium ($25K instead of $40K) to reduce sponsor risk
- If post-game analysis shows window should have been Clutch, MLSE eats the $15K difference

---

## Scenario 5: Playoff Pricing Adjustments

### **Regular Season → Playoffs Transition**

**Policy**: All tier multipliers receive a **1.25× playoff uplift** starting Round 1.

| Tier | Regular Season | Playoff Multiplier |
|------|---------------|-------------------|
| Standard | 1.0× | 1.25× |
| Elevated | 1.5× | 1.875× |
| Premium | 2.5× | 3.125× |
| Clutch | 4.0× | 5.0× |
| Iconic | 6.0× | 7.5× |
| Historic | 10.0× | 12.5× |

**Elimination Games**: Additional +1.5× multiplier stacks (e.g., Historic elimination = 10.0 × 1.25 × 1.5 = **18.75×**)

**Rationale**: Playoff inventory is scarce, replay audiences are 3-5× larger, and sponsor demand is high.

**Communication**: Playoff pricing disclosed 2 weeks before playoffs begin. Sponsors who purchased season packages at regular-season rates are grandfathered.

---

## Scenario 6: Special Events (Outdoor Games, Heritage Classic, Stadium Series)

### **Policy**
Outdoor games and special events receive a **"Premium Event" badge** with custom pricing:

1. **All windows start at Elevated tier minimum** (even low-HMVI moments)
2. **Standard multiplier = 1.75×** (vs. 1.0× regular season)
3. **Scarcity multiplier = 2.0×** (only 1-2 outdoor games per season)

**Rationale**: Outdoor games have unique marketing value (nostalgia, spectacle, national broadcast) independent of game leverage.

**Example**:
- Winter Classic, Period 1, routine faceoff
- Regular season: Standard tier, HMVI=20, price=$10K
- Outdoor game: Elevated tier (forced), HMVI=20, price=$10K × 1.75 (premium event) × 2.0 (scarcity) = **$35K**

---

## Scenario 7: Back-to-Back Games & Fatigue

### **Policy**
NO automatic pricing adjustment for fatigue or back-to-back scheduling.

**Rationale**: Fatigue affects game quality but not necessarily ad value. A tired team can still produce high-leverage moments (comebacks, defensive struggles).

**Exception**: If a goalie on a back-to-back has a save percentage <0.850 in the first game, the model reduces scoring probability by 10% for the second game.

---

## Scenario 8: National Broadcast vs. Regional Broadcast

### **Policy**
National broadcasts receive +2 HMVI points (replay value component) automatically.

**No tier adjustment**: The +2 points may push a window across a tier boundary naturally, but there's no forced tier bump.

**Sponsor Benefit**: National broadcast windows have 5× larger replay audiences, justifying the slight price increase.

---

## Scenario 9: Disputed Visibility / Make-Good Requests

### **Trigger**
Sponsor claims actual visibility was below predicted visibility by >30%

### **Resolution Process**

1. **Video Proof Review** (within 48 hours):
   - MLSE reviews broadcast footage frame-by-frame
   - Measures logo exposure time (seconds visible)
   - Compares to predicted visibility score

2. **Threshold Analysis**:
   ```
   IF (actual_visibility / predicted_visibility) < 0.70:
       make_good_credit = (1 - actual_visibility/predicted_visibility) × original_price
       apply_credit_to_sponsor_account()
   ELSE:
       no_credit_issued()
   ```

3. **Dispute Escalation**:
   - If sponsor disputes video proof analysis → escalate to VP Revenue
   - VP has authority to issue goodwill credit up to 50% of disputed amount

**Example**:
- Predicted visibility: 85/100
- Actual visibility: 50/100 (camera angle obstructed by referee)
- Shortfall: 41% below predicted
- Credit: 41% × $40K = **$16,400 make-good credit**

---

## Scenario 10: Mid-Game Price Spikes (In-Game Spot Buys)

### **Policy**
Sponsors can purchase unsold inventory **during the game** at live HMVI pricing.

**Price Volatility Cap**: In-game prices can spike up to **2× the pre-game price** but no higher.

**Example**:
- Pre-game: P3 window priced at Premium ($25K) based on "likely tied game" projection
- Live game at P2 end: Game is tied 2-2, OT is likely
- In-game price: Clutch tier ($40K) → capped at 2× pre-game = **$50K max**

**Rationale**: Prevents price gouging while allowing dynamic response to game flow.

---

## Approval Matrix

| Scenario | Auto-Apply | Revenue Ops Review | VP Approval Required |
|----------|-----------|-------------------|---------------------|
| Blowout cap | ✅ | – | – |
| Injury re-pricing | ✅ | – | – |
| Low confidence (<65%) | – | ✅ | – |
| Make-good credit (<$25K) | ✅ | – | – |
| Make-good credit ($25K-$100K) | – | ✅ | – |
| Make-good credit (>$100K) | – | – | ✅ |
| Playoff pricing | ✅ | – | – |
| Special event pricing | – | ✅ | – |
| Manual tier override | – | ✅ | – |
| In-game spot buy (>2× pre-game) | – | – | ✅ |

---

## Audit Trail Requirements

All manual overrides must be logged in `pricing_audit_log` table with:
- Timestamp
- Game ID + Window ID
- Original tier + Overridden tier
- Reason code (from approved list)
- Approver name
- Sponsor notified (Y/N)

**Quarterly Review**: Revenue Ops reviews override patterns to identify:
- Model weaknesses (e.g., consistently overpricing back-to-back games)
- Sales gaming behavior (e.g., downgrading windows to favor preferred sponsors)
- Make-good trends (e.g., recurring visibility issues with specific camera angles)

---

## Incident Response

For edge cases not covered in this playbook:

1. **Revenue Ops Escalation**: Email `revenue-ops@mlse.com` with subject "HMVI Edge Case - [Game ID]"
2. **Temporary Hold**: Do not sell the window until decision is made
3. **Document Decision**: Add new scenario to playbook within 24 hours
4. **Sponsor Communication**: If decision affects pricing, notify sponsor before charging

---

## Contact

**Revenue Operations**: revenue-ops@mlse.com  
**Pricing Support**: hmvi-support@mlse.com  
**Escalations (VP Revenue)**: vp-revenue@mlse.com

---

*This playbook is a living document. All staff are encouraged to submit edge cases encountered in the field for inclusion in future updates.*
