# Roadmap to Launch

## Week 1: Quick Validation (50 min)
- Label 10 windows from 1 recent TOR home game
- Check if high-leverage → higher `sponsor_value_delivered`
- **Decision point**: If NO correlation, pivot to simpler model

## Week 2-3: Core Data Collection (16 hours)
- Label 190 more windows (stratified sampling)
- 60 from Period 3, 30 OT, 40 each P1/P2, 30 blowouts
- CSV with: visibility_sec, replay_occurred, brand_safety, camera_quality

## Week 4: Retrain Model
- Create target: `sponsor_value_delivered` 
- Logistic regression to learn weights
- Holdout test: 140 train, 60 test
- **Target**: AUC 0.65-0.72, Lift 2.0-2.8×

## Week 5: Validate & Document
- Run new holdout on full dataset
- Update all docs with real metrics
- Generate proof artifacts (charts, Excel)
- **Proof**: 8/10 ready

## Week 6: Market Validation
- Get 3-5 actual MLSE DED contract prices
- Confirm/adjust $10K base price
- Validate NHL split on national games

## Week 7-8: Pilot Prep
- Package builder for 3 sponsors
- Sales materials with video-verified proof
- Make-good policy finalized

## Week 9-12: Pilot (3-5 sponsors)
- Sell packages, measure actual delivery
- Video-verify post-game
- Collect sponsor feedback

## Week 13+: Scale or Iterate
- If pilot works: Full rollout 2026-27
- If issues: Adjust tiers/pricing, repeat

---

**Critical path**: Weeks 1-4 (labeling + retrain) unlock everything else
