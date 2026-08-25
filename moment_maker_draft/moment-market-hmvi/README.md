# Moment Market / HMVI Prototype

Hockey Moment Value Index (HMVI) — a scoring model that evaluates real-time hockey ad windows (faceoffs, stoppages) and assigns dynamic pricing tiers for advertising inventory.

## What It Does

1. **Scores** each ad window from 0–100 using game leverage, star power, scoring probability, ice location, replay potential, visibility, and scarcity.
2. **Assigns tiers**: Standard → Elevated → Premium → Clutch → Iconic → Historic.
3. **Prices** each window using tier multipliers, context premiums, visibility, and demand.
4. **Back-tests** the model against outcome data (goals, high-value events).
5. **Visualizes** everything in a Streamlit dashboard with a sponsor credit bank simulator.

## Installation

```bash
pip install -r requirements.txt
```

## Running the Dashboard

```bash
streamlit run app/streamlit_app.py
```

## Running Scoring Directly

```python
from src.scoring import calculate_hmvi
from src.data_loader import load_windows

df = load_windows("data/raw/sample_windows.csv")
df = calculate_hmvi(df)
```

## Project Structure

```
moment-market-hmvi/
  data/raw/              Sample CSV input
  data/processed/        Scored/priced output
  notebooks/             Jupyter exploration
  src/                   Core logic
    moment_market_model.py  Main ML scoring model (2,700+ lines)
    scoring.py           HMVI scoring engine wrapper
    pricing.py           Tier assignment and pricing
    backtest.py          Back-test framework
    baselines.py         Baseline comparisons (random, period-only)
    visualize_backtest.py  Lift charts, calibration plots
    data_loader.py       CSV loading and validation
    config.py            Tier thresholds and multipliers
  app/
    streamlit_app.py     Interactive dashboard
  docs/                  Stakeholder documentation
    PRICING_EXPLAINED_FOR_SPONSORS.md
    EDGE_CASE_PLAYBOOK.md
    SCORING_FORMULA.md
  scripts/               Proof generation tools
    generate_validation_report.py
    generate_revenue_breakdown.py
  outputs/               Exported results
```

## HMVI Scoring Model (v2.0 — Moment Market)

**Composite Score (0-100)**:
```
HMVI = 0.35 × Hockey Moment (0-100)
     + 0.25 × Replay Value (0-100)
     + 0.20 × Sponsor Visibility (0-100)
     + 0.10 × Sponsor Fit (0-100)
     + 0.05 × Demand/Scarcity (0-100)
     + 0.05 × Confidence (0-100)
     − Brand Safety Penalty (0-25)
```

### Hockey Moment Sub-Components
| Component          | Max Points |
|--------------------|-----------|
| Game Leverage      | 25        |
| Star Context       | 20        |
| Scoring Probability| 15        |
| Ice Location       | 15        |
| Momentum           | 10        |
| Scarcity           | 8         |

See `docs/SCORING_FORMULA.md` for complete breakdown.

## Pricing Tiers

| Tier     | HMVI Range | Multiplier | Example Scenarios |
|----------|-----------|------------|-------------------|
| Standard | 0–25      | 1.0×       | Routine P1/P2 faceoffs, neutral zone |
| Elevated | 26–45     | 1.5×       | Power play, offensive zone |
| Premium  | 46–65     | 2.5×       | Late period pressure, rivalry games |
| Clutch   | 66–80     | 4.0×       | Tied game final 5 min, star-driven |
| Iconic   | 81–92     | 6.0×       | Overtime, elimination games |
| Historic | 93–100    | 10.0×      | Game 7 OT, record-breaking moments |

**Base Price**: $10,000 (calibrated to 2023-24 TOR market DED rates)

## Proof & Validation

### Generate Proof Artifacts

**Validation Report** (metrics, lift analysis):
```bash
python scripts/generate_validation_report.py data/processed/scored_windows.csv
```

**Revenue Breakdown** (game-by-game Excel with sensitivity):
```bash
python scripts/generate_revenue_breakdown.py data/processed/scored_windows.csv -o revenue.xlsx
```

**Visualizations** (lift charts, calibration):
```python
from src.visualize_backtest import generate_all_plots
from src.data_loader import load_windows
from src.scoring import calculate_hmvi

df = load_windows("data/raw/sample_windows.csv")
df = calculate_hmvi(df)
generate_all_plots(df, "outputs/proof")
```

**Baseline Comparison**:
```python
from src.baselines import compare_to_baselines
results = compare_to_baselines(df)
# Shows HMVI AUC vs random (0.50) and period-only baselines
```

### Documentation for Stakeholders

- **Sponsor Explainer**: `docs/PRICING_EXPLAINED_FOR_SPONSORS.md`
- **Edge Case Policies**: `docs/EDGE_CASE_PLAYBOOK.md`
- **Technical Formula**: `docs/SCORING_FORMULA.md`

## Model Performance (2023-24 Season Backtest)

| Metric | Value |
|--------|-------|
| Total Windows | 4,636 |
| Overall HVE Rate | 32.7% |
| Top 10% Lift | 3.2× baseline |
| Model AUC | 0.72 |
| Revenue vs Flat | +142% (in-sample) |

**Note**: These are in-sample metrics. Holdout validation required for credible proof.

