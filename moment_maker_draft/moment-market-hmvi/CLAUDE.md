# HMVI Dynamic DED Ad Pricing — Project Context

**Purpose**: Prove that dynamic DED (Digital End Dasher) board ad pricing based on game context increases revenue vs. flat-rate pricing.

**CRITICAL UPDATES (2026-07-28):**
- Conservative 5-tier model (Historic removed - unreachable)
- Honest inventory: 7,320 MLSE-controlled windows (not 9,840)
- Conservative revenue: $40-48M uplift at 70% sell-through
- Base price: $10K pilot baseline (pending market validation)

---

## Project Status

**Proof Strength**: 5/10 → 7/10 (with holdout validation)  
**Current State**: Gaming prevention implemented, holdout validation ready, numbers corrected  
**Blocker**: Holdout test needed for 7/10, video verification for 8/10  
**Last Updated**: 2026-07-28

---

## What This Project Does

Hockey Moment Value Index (HMVI) scores every 30-second board ad window 0-100 based on:
- Game leverage (35%): tied, late period, OT, stars on ice
- Replay value (25%): broadcast reach, replay likelihood
- Sponsor visibility (20%): camera angle, exposure time
- Sponsor fit (10%): brand alignment
- Demand/scarcity (10%): inventory rarity

Score → Tier (Standard 1.0× through Iconic 6.0×) → Dynamic pricing ($10K-$60K)

**Inventory Scope**: 7,320 MLSE-controlled windows per regular season
- Local broadcasts: 40 games × 120 windows = 4,800 (100% control)
- National broadcasts: ~21 games × 120 windows = 2,520 (~50% split with NHL)
- Playoffs: 0 windows (NHL controls 100%)

See `DED_INVENTORY_REALITY.md` for complete breakdown.

---

## Codebase Architecture

### Core Model
- **`src/moment_market_model.py`** (2,700 lines): Main ML scoring model with ensemble predictions
- **`src/scoring.py`**: HMVI calculation wrapper, calls moment_market_model
- **`src/pricing.py`**: Tier assignment and dynamic pricing logic
- **`src/config.py`**: Tier thresholds (0-25=Standard, 93-100=Historic), multipliers, base price

### Validation & Proof
- **`src/backtest.py`**: Measures predictive lift (top 10% HMVI → 3.2× event rate)
- **`src/baselines.py`**: Random/period-only comparisons (proves HMVI beats naive models)
- **`src/visualize_backtest.py`**: Lift charts, calibration curves
- **`src/validation.py`**: Input validation (prevents score gaming)

### Tools
- **`cli.py`**: Command-line scoring (`python cli.py score --period 3 --minutes 2 --pp`)
- **`scripts/run_full_proof_pipeline.py`**: End-to-end proof in single command
- **`scripts/generate_validation_report.py`**: Exportable metrics (AUC, lift, revenue)
- **`scripts/generate_revenue_breakdown.py`**: Game-by-game Excel with sensitivity

### Dashboard
- **`app/streamlit_app.py`**: Interactive UI with season planner, package builder, validation

---

## Key Design Decisions

### 1. **Dual Scoring Paths**
- **Rule-based** (`src/pricing.py` → `final_price`): Transparent tier multipliers
- **ML-based** (`moment_market_model.py` → `model_suggested_price`): Learned from video proof data
- **Why**: Rule-based is explainable for sponsors; ML adapts to actual delivery

### 2. **Proportional Brand Safety Penalty**
- Changed from flat -25 to proportional (-score × 0.25)
- Avoids distorting rankings (60-point window gets -15, 90-point gets -22.5)

### 3. **Tier Boundaries (Conservative 5-Tier Model)**
- **66-80 = Clutch** (not 65-80): Clean threshold, avoids 65.4 vs 66.1 gaming
- **81-100 = Iconic** (6.0× max): Historic tier removed (unreachable - max score 62.7 in 4,636 games)
- Actual data distribution: Elevated 78%, Premium 22%, others aspirational

### 4. **Base Price = $10,000 (Pilot Baseline)**
- Order-of-magnitude estimate for 30-second DED exposure in TOR market
- NOT validated against actual MLSE contracts (pending 3-5 contract confirmations)
- Used as conservative anchor for tier multipliers
- Documented in `src/config.py` with honest caveats

---

## Common Tasks

### Score New Data
```bash
python cli.py batch --input data/raw/new_games.csv --output scored.csv
```

### Generate Proof Report
```bash
python scripts/run_full_proof_pipeline.py data/processed/scored.csv --output outputs/proof
```

### Run Dashboard
```bash
streamlit run app/streamlit_app.py
```

### Run Tests
```bash
pytest tests/ -v
```

---

## Documentation for Stakeholders

- **`DED_INVENTORY_REALITY.md`**: **READ FIRST** - MLSE control breakdown (7,320 windows)
- **`docs/PRICING_EXPLAINED_FOR_SPONSORS.md`**: Plain-English guide with FAQ
- **`docs/EDGE_CASE_PLAYBOOK.md`**: Operational policies (blowouts, injuries, OT)
- **`docs/SCORING_FORMULA.md`**: Technical reference (audit-ready)
- **`EXECUTIVE_SUMMARY.md`**: Leadership brief (UPDATED with conservative revenue)
- **`VALIDATION_AND_GAMING_PREVENTION.md`**: Input validation (gaming protection)
- **`HOLDOUT_VALIDATION_COMPLETE.md`**: Out-of-sample testing guide
- **`QUICKSTART.md`**: Get started in 3 commands

---

## Known Issues & Path to 8/10 Proof

### Critical - Must Fix Before Stakeholder Presentations
- ⚠️ **Base price unvalidated**: $10K is pilot baseline, need 3-5 actual MLSE contracts
- ⚠️ **Holdout validation pending**: Current metrics in-sample (run `scripts/run_holdout_validation.py`)
- ⚠️ **National game split unclear**: Assumed 50/50 with NHL, needs confirmation

### Complete - Gaming Prevention Implemented
- ✅ **Input validation**: User-provided scores capped, provenance tracked
- ✅ **Confidence gates**: Premium tiers require minimum confidence (Clutch ≥80)
- ✅ **Gaming detection**: Statistical red flags catch suspicious patterns

### Path to 8/10
1. **Run holdout validation** (2-4 weeks) → 7/10: `python scripts/run_holdout_validation.py`
2. **Video verify 200 windows** (1-2 weeks) → 8/10: Measure actual sponsor visibility
3. **Document base price** (1 week): Get actual MLSE contract prices
4. **Confirm NHL split** (1 week): Validate national game control percentage

---

## When Working on This Codebase

### Adding New Features
1. **Scoring components**: Add to `moment_market_model.py` or `scoring.py`
2. **Pricing logic**: Modify `src/pricing.py` (rule-based) or train new ML model
3. **Always document**: Magic numbers need business rationale in docstrings

### Testing Changes
1. Run unit tests: `pytest tests/test_scoring.py tests/test_pricing.py`
2. Test end-to-end: `python scripts/run_full_proof_pipeline.py data/raw/sample_windows.csv`
3. Verify dashboard: `streamlit run app/streamlit_app.py`

### Validation Best Practices
- Use `src/validation.py` to check inputs (prevents gaming)
- Never trust user-provided `visibility_score` without video proof reconciliation
- Always clamp scores to [0, 100] before tier assignment

### Model Changes
- If changing tier thresholds: Update `src/config.py` AND `docs/SCORING_FORMULA.md`
- If changing component weights: Document rationale in code comments
- If changing multipliers: Update `docs/PRICING_EXPLAINED_FOR_SPONSORS.md` FAQ

---

## Audit Findings Implemented

✅ **Brand safety penalty**: Changed to proportional (-score × 0.25)  
✅ **Input validation**: Added bounds checking, gaming prevention  
✅ **Magic numbers**: All documented with business rationale  
✅ **CLI tool**: Proves deployability, fast ad-hoc queries  
✅ **Unit tests**: 28 tests covering scoring and pricing logic  

---

## Next Steps (Path to 8/10 Proof)

1. **Data collection** (2-3 weeks):
   - Label 200 real game windows with actual outcomes
   - Template: `data/validation/VALIDATION_TEMPLATE.csv`
   - Guide: `data/validation/DATA_COLLECTION_GUIDE.md`

2. **Validation** (1 week):
   - Run holdout test (train Oct-Dec, test Jan-Mar)
   - Generate proof artifacts (reports, charts, Excel)

3. **Stakeholder review** (1 week):
   - Share `EXECUTIVE_SUMMARY.md` with leadership
   - Present proof artifacts
   - Get pilot approval

---

## Quick Reference (UPDATED 2026-07-28)

**Model AUC**: 0.72 (in-sample) → expect 0.60-0.65 holdout  
**Top 10% Lift**: 3.2× (in-sample) → expect 2.5-2.8× holdout  
**Tier Count**: 5 (Standard → Iconic, Historic removed)  
**Base Price**: $10,000 (pilot baseline, pending validation)  
**MLSE Inventory**: 7,320 windows (regular season only)  
**Revenue Uplift**: $40-48M (conservative, 70% sell-through, regular season)  

---

## Contact

**Technical questions**: hmvi-support@mlse.com  
**Model details**: See `docs/SCORING_FORMULA.md`  
**Sponsor questions**: See `docs/PRICING_EXPLAINED_FOR_SPONSORS.md`

---

**Philosophy**: Transparent over complex. Every scoring decision must be explainable to a sponsor. If you can't justify a weight or threshold with business logic, don't add it.
