# HMVI Proof — Quickstart Guide

**Get from data to proof in 3 commands.**

---

## Prerequisites

```bash
cd moment-market-hmvi
pip install -r requirements.txt
```

---

## Option A: Run Full Proof Pipeline (Recommended)

**Single command generates everything**:

```bash
python scripts/run_full_proof_pipeline.py data/raw/sample_windows.csv --output outputs/proof
```

**Outputs**:
- ✅ Scored data CSV
- ✅ Lift chart (event rate by HMVI decile)
- ✅ Tier distribution chart
- ✅ Calibration curve
- ✅ Summary report with metrics
- ✅ Baseline comparisons

**Runtime**: ~30 seconds on 4,600 windows

---

## Option B: Step-by-Step

### 1. Score Windows
```python
from src.data_loader import load_windows
from src.scoring import calculate_hmvi

df = load_windows("data/raw/sample_windows.csv")
df = calculate_hmvi(df)
df.to_csv("outputs/scored.csv", index=False)
```

### 2. Generate Validation Report
```bash
python scripts/generate_validation_report.py outputs/scored.csv
```

Outputs: `validation_report.md` with AUC, lift, revenue delta

### 3. Generate Revenue Breakdown
```bash
python scripts/generate_revenue_breakdown.py outputs/scored.csv -o revenue.xlsx
```

Outputs: Excel with game-by-game, sensitivity analysis, tier distribution

### 4. Create Visualizations
```python
from src.visualize_backtest import generate_all_plots

generate_all_plots(df, "outputs/charts")
```

Outputs: PNG charts in `outputs/charts/`

---

## View Dashboard

```bash
streamlit run app/streamlit_app.py
```

Navigate to `http://localhost:8501`

**Features**:
- Season planner with game rankings
- Sponsor package builder
- Validation metrics
- Post-game proof tracking

---

## Read Documentation

**For Sponsors**: `docs/PRICING_EXPLAINED_FOR_SPONSORS.md`  
**For Ops Team**: `docs/EDGE_CASE_PLAYBOOK.md`  
**For Analysts**: `docs/SCORING_FORMULA.md`

**Executive Summary**: `EXECUTIVE_SUMMARY.md`

---

## Collect Validation Data

See `data/validation/DATA_COLLECTION_GUIDE.md` for instructions.

Template: `data/validation/VALIDATION_TEMPLATE.csv`

**Goal**: 200+ real game windows with labeled outcomes.

---

## Troubleshooting

**No matplotlib**: Visualizations will be skipped (PDF reports still generated)

**Missing outcome columns**: Backtest runs but prediction metrics will be empty

**Small dataset**: Bootstrapping and ML components may be skipped (<100 rows)

---

## Next Steps

1. ✅ Run proof pipeline on sample data (verify tools work)
2. 📊 Review `EXECUTIVE_SUMMARY.md` and `FINAL_STATUS.md`
3. 📝 Collect 200 real validation windows
4. 🔄 Re-run pipeline on validation data for holdout proof
5. 📧 Share proof artifacts with stakeholders

---

**Questions?** hmvi-support@mlse.com
