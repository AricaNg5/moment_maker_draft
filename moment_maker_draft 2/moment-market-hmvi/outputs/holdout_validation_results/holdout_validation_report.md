# Holdout Validation Report

**Generated**: 2026-07-28 11:30

## Executive Summary

**Holdout AUC**: 0.516 (in-sample: 0.499, degradation: -3.3%)

**Holdout Top 10% Lift**: 1.16× (in-sample: 1.12×, degradation: -3.9%)

**Test Set Size**: 3,605 windows
**Train Set Size**: 8,411 windows

---

## Detailed Metrics

### Baseline Event Rates

- **Holdout baseline**: 23.5%
- **In-sample baseline**: 23.8%

### Top-N Lift (Holdout)

- **Top 10%**: 27.2% event rate, 1.16× lift
- **Top 20%**: 26.1% event rate, 1.11× lift

### Tier Performance (Holdout)

| Tier | Count | Event Rate | Lift vs Baseline |
|------|-------|------------|------------------|
| Elevated | 3605 | 23.5% | 1.00× |

---

## Overfitting Analysis

Expected degradation: 10-20% (healthy model)

**auc**: -3.3% degradation (0.499 → 0.516)
**top_10_pct_lift**: -3.9% degradation (1.115 → 1.159)
**top_20_pct_lift**: -5.2% degradation (1.055 → 1.110)

---

## Interpretation

⚠️ **Suspiciously low degradation** (<5%). Verify test set is truly holdout.
