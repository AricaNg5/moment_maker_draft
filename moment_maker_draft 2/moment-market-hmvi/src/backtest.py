"""Back-test framework — measures HMVI model predictive lift."""

import pandas as pd
import numpy as np


def compute_prediction_metrics(df, target="high_value_event_next_30_sec"):
    """Return the same metrics train_predictive_layer computes, in a plain dict
    suitable for UI consumption. Runs the current trainable layer over the scored
    dataframe. Returns None when the target column is missing or too few rows.
    """
    try:
        from src.moment_market_model import train_predictive_layer
    except Exception:
        try:
            from moment_market_model import train_predictive_layer
        except Exception:
            return None
    if df is None or target not in df.columns:
        return None
    pred = train_predictive_layer(df, target=target)
    if pred is None:
        return None
    keys = ("auc", "brier", "ece", "precision", "recall", "fpr",
            "top10_event_lift", "missed_upside_recovery", "n_rows")
    return {k: pred.get(k) for k in keys}


def compare_prediction_metrics(before, after):
    """Return a display-friendly dict of before/after deltas."""
    out = {}
    for k in ("auc", "brier", "ece", "precision", "recall", "fpr",
             "top10_event_lift", "missed_upside_recovery"):
        b = (before or {}).get(k)
        a = (after or {}).get(k)
        delta = (a - b) if (isinstance(a, (int, float)) and isinstance(b, (int, float))) else None
        out[k] = {"before": b, "after": a, "delta": delta}
    return out


def run_backtest(df: pd.DataFrame, holdout_mask=None, price_col=None) -> dict:
    """Run back-test comparing top HMVI windows vs all windows.

    When ``holdout_mask`` is supplied (boolean iterable aligned to df.index,
    True = held out), every metric — top-N lift, event rates, revenue-vs-flat —
    is computed on held-out rows only. This is the chronological
    "trained-on-past, tested-on-future" evaluation surface.

    ``price_col`` — if given and present, adds a per-segment revenue-vs-flat
    comparison ($10K flat baseline × hit count vs Σ price on hits).
    Falls back gracefully when absent.

    Returns dict with `mode` ∈ {"in_sample","holdout"}, base rates, per-segment
    lifts, and revenue block when price is available.
    """
    if "hmvi_score" not in df.columns:
        raise ValueError("DataFrame must have 'hmvi_score' column. Run calculate_hmvi first.")

    mode = "in_sample"
    eval_df = df
    if holdout_mask is not None:
        try:
            mask = pd.Series(holdout_mask).astype(bool).values
            if len(mask) == len(df) and mask.sum() >= 5:
                eval_df = df.loc[mask]
                mode = "holdout"
        except Exception:
            eval_df = df

    total = len(eval_df)
    overall_hve_rate = eval_df["high_value_event_next_30_sec"].mean() if "high_value_event_next_30_sec" in eval_df.columns else float("nan")
    overall_goal_rate = eval_df["goal_next_30_sec"].mean() if "goal_next_30_sec" in eval_df.columns else float("nan")

    # Pick a price column if not explicitly passed.
    if price_col is None:
        for candidate in ("final_price", "recommended_price", "model_suggested_price"):
            if candidate in eval_df.columns:
                price_col = candidate
                break

    results = {
        "mode": mode,
        "total_windows": total,
        "total_windows_scored": len(df),
        "overall_high_value_event_rate": round(overall_hve_rate, 4) if not np.isnan(overall_hve_rate) else None,
        "overall_goal_rate": round(overall_goal_rate, 4) if not np.isnan(overall_goal_rate) else None,
        "segments": {},
    }

    for pct in [10, 20, 30]:
        threshold = eval_df["hmvi_score"].quantile(1 - pct / 100)
        top_df = eval_df[eval_df["hmvi_score"] >= threshold]

        segment_hve_rate = top_df["high_value_event_next_30_sec"].mean() if "high_value_event_next_30_sec" in top_df.columns else float("nan")
        segment_goal_rate = top_df["goal_next_30_sec"].mean() if "goal_next_30_sec" in top_df.columns else float("nan")

        hve_lift = segment_hve_rate / overall_hve_rate if overall_hve_rate and not np.isnan(overall_hve_rate) else 0
        goal_lift = segment_goal_rate / overall_goal_rate if overall_goal_rate and not np.isnan(overall_goal_rate) else 0

        seg = {
            "threshold": round(threshold, 2),
            "count": len(top_df),
            "high_value_event_rate": round(segment_hve_rate, 4) if not np.isnan(segment_hve_rate) else None,
            "goal_rate": round(segment_goal_rate, 4) if not np.isnan(segment_goal_rate) else None,
            "hve_lift_vs_avg": round(hve_lift, 2),
            "goal_lift_vs_avg": round(goal_lift, 2),
        }
        if price_col and price_col in top_df.columns and "high_value_event_next_30_sec" in top_df.columns:
            hit_mask = top_df["high_value_event_next_30_sec"].astype(int) == 1
            n_hits = int(hit_mask.sum())
            if n_hits:
                model_rev = float(top_df.loc[hit_mask, price_col].sum())
                flat_rev = n_hits * 10_000
                seg["revenue_model"] = round(model_rev, 2)
                seg["revenue_flat"] = flat_rev
                seg["revenue_delta_pct"] = round((model_rev - flat_rev) / flat_rev, 4) if flat_rev else None
        results["segments"][f"top_{pct}_pct"] = seg

    if price_col and price_col in eval_df.columns and "high_value_event_next_30_sec" in eval_df.columns:
        hit_mask_all = eval_df["high_value_event_next_30_sec"].astype(int) == 1
        n_hits_all = int(hit_mask_all.sum())
        if n_hits_all:
            model_rev_all = float(eval_df.loc[hit_mask_all, price_col].sum())
            flat_rev_all = n_hits_all * 10_000
            results["revenue_summary"] = {
                "price_col": price_col,
                "n_hits": n_hits_all,
                "revenue_model": round(model_rev_all, 2),
                "revenue_flat": flat_rev_all,
                "revenue_delta_pct": round((model_rev_all - flat_rev_all) / flat_rev_all, 4) if flat_rev_all else None,
            }

    return results


def backtest_to_dataframe(results: dict) -> pd.DataFrame:
    """Convert back-test results to a display-friendly DataFrame."""
    rows = []

    rows.append({
        "Segment": "All Windows",
        "Count": results["total_windows"],
        "HVE Rate": f"{results['overall_high_value_event_rate']:.1%}",
        "Goal Rate": f"{results['overall_goal_rate']:.1%}",
        "HVE Lift": "1.00×",
        "Goal Lift": "1.00×",
    })

    for key, seg in results["segments"].items():
        label = key.replace("_", " ").replace("pct", "%").title()
        rows.append({
            "Segment": label,
            "Count": seg["count"],
            "HVE Rate": f"{seg['high_value_event_rate']:.1%}",
            "Goal Rate": f"{seg['goal_rate']:.1%}",
            "HVE Lift": f"{seg['hve_lift_vs_avg']:.2f}×",
            "Goal Lift": f"{seg['goal_lift_vs_avg']:.2f}×",
        })

    return pd.DataFrame(rows)
