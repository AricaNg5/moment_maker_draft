"""Baseline models for comparison — proves HMVI beats naive approaches."""

import pandas as pd
import numpy as np
from sklearn.metrics import roc_auc_score


def random_baseline(df):
    """Random score assignment."""
    df = df.copy()
    np.random.seed(42)
    df["baseline_score"] = np.random.uniform(0, 100, size=len(df))
    return df


def period_only_baseline(df):
    """Score by period alone: P1=20, P2=35, P3=60, OT=85."""
    df = df.copy()
    period_map = {"1": 20, "2": 35, "3": 60}
    df["baseline_score"] = df["period"].astype(str).map(period_map).fillna(35)
    if "overtime" in df.columns:
        df.loc[df["overtime"] == True, "baseline_score"] = 85
    return df


def compare_to_baselines(df, target="high_value_event_next_30_sec"):
    """Compare HMVI vs baselines."""
    if target not in df.columns or df[target].isna().all():
        return None

    results = {"model": "HMVI"}

    try:
        y_true = df[target].astype(int)

        if "hmvi_score" in df.columns:
            results["auc"] = roc_auc_score(y_true, df["hmvi_score"])

        df_rand = random_baseline(df)
        results["random_auc"] = roc_auc_score(y_true, df_rand["baseline_score"])

        df_period = period_only_baseline(df)
        results["period_only_auc"] = roc_auc_score(y_true, df_period["baseline_score"])

        results["improvement_vs_random"] = results["auc"] - results["random_auc"]
        results["improvement_vs_period"] = results["auc"] - results["period_only_auc"]

    except Exception as e:
        results["error"] = str(e)

    return results
