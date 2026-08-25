# Next Steps to 8/10 Proof

## Immediate (Week 1)

1. **Collect real validation data** (200+ labeled game windows)
   - Hand-label: goal_next_30_sec, high_value_event_next_30_sec
   - Script: `scripts/label_validation_set.py` (TODO)

2. **Run holdout test**
   ```bash
   python scripts/generate_validation_report.py data/validation/holdout.csv -o validation_holdout.md
   ```

3. **Generate visualizations**
   ```python
   from src.visualize_backtest import generate_all_plots
   generate_all_plots(scored_df, "outputs/proof")
   ```

## Medium Priority (Week 2)

4. **Revenue Excel** — game-by-game breakdown with sensitivity
5. **Baseline comparison report** — show HMVI beats random/period-only
6. **Update README** — fix documentation drift

## Files Ready to Use

- `src/visualize_backtest.py` — lift charts, calibration plots
- `src/baselines.py` — random/period baseline comparison
- `scripts/generate_validation_report.py` — metrics exporter
- `docs/*` — all stakeholder documentation complete

## Current Status: 6/10 → Target: 8/10
