"""Backtest visualization — lift charts, calibration plots, tier distributions."""

import pandas as pd
import numpy as np
from pathlib import Path


def plot_lift_chart(df, output_path="outputs/lift_chart.png"):
    """Event rate by HMVI decile — shows predictive lift."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping visualization")
        return None

    if "hmvi_score" not in df.columns or "high_value_event_next_30_sec" not in df.columns:
        return None

    df = df.copy()
    df["decile"] = pd.qcut(df["hmvi_score"], q=10, labels=False, duplicates='drop')

    lift_data = df.groupby("decile").agg({
        "high_value_event_next_30_sec": ["mean", "count"]
    }).reset_index()
    lift_data.columns = ["decile", "event_rate", "count"]

    baseline = df["high_value_event_next_30_sec"].mean()
    lift_data["lift"] = lift_data["event_rate"] / baseline

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Event rate by decile
    ax1.bar(lift_data["decile"], lift_data["event_rate"], color='steelblue', alpha=0.8)
    ax1.axhline(baseline, color='red', linestyle='--', label=f'Baseline ({baseline:.1%})')
    ax1.set_xlabel("HMVI Decile (0=lowest, 9=highest)")
    ax1.set_ylabel("High-Value Event Rate")
    ax1.set_title("Event Rate by HMVI Decile")
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3)

    # Lift vs baseline
    ax2.bar(lift_data["decile"], lift_data["lift"], color='green', alpha=0.8)
    ax2.axhline(1.0, color='red', linestyle='--', label='1.0× (baseline)')
    ax2.set_xlabel("HMVI Decile")
    ax2.set_ylabel("Lift vs Baseline")
    ax2.set_title("Predictive Lift by Decile")
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_tier_distribution(df, output_path="outputs/tier_distribution.png"):
    """Tier counts + avg event rate per tier."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    if "tier" not in df.columns or "high_value_event_next_30_sec" not in df.columns:
        return None

    tier_order = ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]

    tier_stats = df.groupby("tier").agg({
        "hmvi_score": "count",
        "high_value_event_next_30_sec": "mean"
    }).reindex(tier_order).fillna(0)
    tier_stats.columns = ["count", "event_rate"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Tier inventory
    ax1.bar(range(len(tier_stats)), tier_stats["count"], color='steelblue', alpha=0.8)
    ax1.set_xticks(range(len(tier_stats)))
    ax1.set_xticklabels(tier_stats.index, rotation=45, ha='right')
    ax1.set_ylabel("Window Count")
    ax1.set_title("Inventory by Tier")
    ax1.grid(axis='y', alpha=0.3)

    # Event rate by tier
    ax2.bar(range(len(tier_stats)), tier_stats["event_rate"], color='green', alpha=0.8)
    ax2.set_xticks(range(len(tier_stats)))
    ax2.set_xticklabels(tier_stats.index, rotation=45, ha='right')
    ax2.set_ylabel("High-Value Event Rate")
    ax2.set_title("Event Rate by Tier")
    ax2.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_calibration_curve(df, output_path="outputs/calibration.png"):
    """Predicted vs actual event rates — shows model calibration."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    if "hmvi_score" not in df.columns or "high_value_event_next_30_sec" not in df.columns:
        return None

    df = df.copy()
    df["predicted_prob"] = df["hmvi_score"] / 100
    df["bin"] = pd.cut(df["predicted_prob"], bins=10, labels=False)

    cal_data = df.groupby("bin").agg({
        "predicted_prob": "mean",
        "high_value_event_next_30_sec": "mean"
    }).dropna()

    plt.figure(figsize=(8, 6))
    plt.scatter(cal_data["predicted_prob"], cal_data["high_value_event_next_30_sec"],
                s=100, alpha=0.7, color='steelblue')
    plt.plot([0, 1], [0, 1], 'r--', label='Perfect calibration')
    plt.xlabel("Predicted Probability (HMVI/100)")
    plt.ylabel("Observed Event Rate")
    plt.title("Model Calibration Curve")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def generate_all_plots(df, output_dir="outputs"):
    """Generate all backtest visualizations."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    plots = {}
    plots["lift_chart"] = plot_lift_chart(df, output_dir / "lift_chart.png")
    plots["tier_dist"] = plot_tier_distribution(df, output_dir / "tier_distribution.png")
    plots["calibration"] = plot_calibration_curve(df, output_dir / "calibration.png")

    return {k: v for k, v in plots.items() if v is not None}
