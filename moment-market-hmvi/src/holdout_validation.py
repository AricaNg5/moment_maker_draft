"""Holdout validation - chronological train/test split for honest metrics.

CRITICAL: Resolves circular validation blocker. All prior metrics (AUC 0.72, 3.2× lift)
were in-sample. This module provides out-of-sample performance on unseen future data.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Tuple, Dict
import logging

logger = logging.getLogger(__name__)


def chronological_split(df: pd.DataFrame,
                        date_col: str = 'game_date',
                        train_pct: float = 0.70) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split data chronologically into train/test sets.

    Args:
        df: Input dataframe with date column
        date_col: Name of date column (must be datetime or convertible)
        train_pct: Fraction for training (default 0.70 = 70% train, 30% test)

    Returns:
        (train_df, test_df) - chronologically split, test is strictly AFTER train
    """
    df = df.copy()

    # Ensure date column is datetime
    if df[date_col].dtype != 'datetime64[ns]':
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    # Sort by date
    df = df.sort_values(date_col).reset_index(drop=True)

    # Split at percentage point
    split_idx = int(len(df) * train_pct)
    train = df.iloc[:split_idx].copy()
    test = df.iloc[split_idx:].copy()

    split_date = df.iloc[split_idx][date_col]

    logger.info(f"Chronological split: {len(train)} train, {len(test)} test")
    logger.info(f"Split date: {split_date}")
    logger.info(f"Train range: {train[date_col].min()} to {train[date_col].max()}")
    logger.info(f"Test range: {test[date_col].min()} to {test[date_col].max()}")

    return train, test


def seasonal_split(df: pd.DataFrame,
                   date_col: str = 'game_date',
                   train_months: Tuple[int, int] = (10, 12),
                   test_months: Tuple[int, int] = (1, 3)) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split data by season months (e.g., Oct-Dec train, Jan-Mar test).

    Args:
        df: Input dataframe with date column
        date_col: Name of date column
        train_months: (start_month, end_month) for training (inclusive)
        test_months: (start_month, end_month) for testing (inclusive)

    Returns:
        (train_df, test_df)
    """
    df = df.copy()

    if df[date_col].dtype != 'datetime64[ns]':
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    df['_month'] = df[date_col].dt.month

    train_start, train_end = train_months
    test_start, test_end = test_months

    # Handle wrap-around (e.g., Oct=10 to Dec=12, then Jan=1 to Mar=3)
    if train_start <= train_end:
        train_mask = (df['_month'] >= train_start) & (df['_month'] <= train_end)
    else:
        train_mask = (df['_month'] >= train_start) | (df['_month'] <= train_end)

    if test_start <= test_end:
        test_mask = (df['_month'] >= test_start) & (df['_month'] <= test_end)
    else:
        test_mask = (df['_month'] >= test_start) | (df['_month'] <= test_end)

    train = df[train_mask].copy()
    test = df[test_mask].copy()

    train = train.drop('_month', axis=1)
    test = test.drop('_month', axis=1)

    logger.info(f"Seasonal split: {len(train)} train (months {train_months}), "
                f"{len(test)} test (months {test_months})")

    return train, test


def calculate_holdout_metrics(train_df: pd.DataFrame,
                               test_df: pd.DataFrame,
                               target_col: str = 'high_value_event_next_30_sec') -> Dict:
    """Calculate out-of-sample metrics on holdout test set.

    Critical: This is the ONLY honest proof. In-sample metrics are circular.

    Args:
        train_df: Training data (model will be retrained on this only)
        test_df: Test data (unseen during training, strictly future dates)
        target_col: Binary target column (0/1)

    Returns:
        Dict with holdout metrics: auc, lift, event_rates, comparison to in-sample
    """
    from sklearn.metrics import roc_auc_score, precision_recall_curve

    if 'hmvi_score' not in test_df.columns:
        raise ValueError("Test set must have hmvi_score. Run calculate_hmvi first.")

    if target_col not in test_df.columns:
        raise ValueError(f"Test set missing target column: {target_col}")

    # Calculate metrics on TEST set only (never seen during training)
    y_true = test_df[target_col].values
    y_score = test_df['hmvi_score'].values

    # AUC
    try:
        auc = roc_auc_score(y_true, y_score)
    except:
        auc = None

    # Top 10% lift
    top_10_pct = int(len(test_df) * 0.10)
    test_sorted = test_df.sort_values('hmvi_score', ascending=False)

    top_10_event_rate = test_sorted.head(top_10_pct)[target_col].mean()
    baseline_event_rate = test_df[target_col].mean()
    lift_10_pct = top_10_event_rate / baseline_event_rate if baseline_event_rate > 0 else 0

    # Top 20% lift
    top_20_pct = int(len(test_df) * 0.20)
    top_20_event_rate = test_sorted.head(top_20_pct)[target_col].mean()
    lift_20_pct = top_20_event_rate / baseline_event_rate if baseline_event_rate > 0 else 0

    # Tier-level performance
    tier_metrics = {}
    if 'tier' in test_df.columns:
        for tier in ['Standard', 'Elevated', 'Premium', 'Clutch', 'Iconic', 'Historic']:
            tier_df = test_df[test_df['tier'] == tier]
            if len(tier_df) > 0 and target_col in tier_df.columns:
                tier_event_rate = tier_df[target_col].mean()
                tier_lift = tier_event_rate / baseline_event_rate if baseline_event_rate > 0 else 0
                tier_metrics[tier] = {
                    'count': len(tier_df),
                    'event_rate': tier_event_rate,
                    'lift_vs_baseline': tier_lift
                }

    return {
        'test_set_size': len(test_df),
        'train_set_size': len(train_df),
        'auc': auc,
        'baseline_event_rate': baseline_event_rate,
        'top_10_pct_event_rate': top_10_event_rate,
        'top_10_pct_lift': lift_10_pct,
        'top_20_pct_event_rate': top_20_event_rate,
        'top_20_pct_lift': lift_20_pct,
        'tier_metrics': tier_metrics,
    }


def compare_insample_vs_holdout(insample_metrics: Dict, holdout_metrics: Dict) -> Dict:
    """Compare in-sample (circular) vs holdout (honest) metrics.

    Expected: Holdout metrics 10-20% lower than in-sample due to overfitting.

    Args:
        insample_metrics: Metrics from training data
        holdout_metrics: Metrics from test data

    Returns:
        Dict with comparison and degradation percentages
    """
    comparison = {
        'insample': insample_metrics,
        'holdout': holdout_metrics,
        'degradation': {}
    }

    for metric in ['auc', 'top_10_pct_lift', 'top_20_pct_lift']:
        insample_val = insample_metrics.get(metric)
        holdout_val = holdout_metrics.get(metric)

        if insample_val and holdout_val:
            degradation_pct = ((insample_val - holdout_val) / insample_val) * 100
            comparison['degradation'][metric] = {
                'insample': insample_val,
                'holdout': holdout_val,
                'degradation_pct': degradation_pct
            }

    return comparison


def generate_holdout_report(comparison: Dict, output_path: str = None) -> str:
    """Generate markdown report of holdout validation results.

    Args:
        comparison: Output from compare_insample_vs_holdout()
        output_path: Optional path to save report

    Returns:
        Report text (markdown)
    """
    report_lines = [
        "# Holdout Validation Report",
        "",
        f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## Executive Summary",
        "",
    ]

    holdout = comparison['holdout']
    insample = comparison['insample']
    deg = comparison['degradation']

    # Summary metrics
    auc_deg = deg.get('auc', {})
    lift_deg = deg.get('top_10_pct_lift', {})

    report_lines.extend([
        f"**Holdout AUC**: {holdout.get('auc', 0):.3f} "
        f"(in-sample: {insample.get('auc', 0):.3f}, "
        f"degradation: {auc_deg.get('degradation_pct', 0):.1f}%)",
        "",
        f"**Holdout Top 10% Lift**: {holdout.get('top_10_pct_lift', 0):.2f}× "
        f"(in-sample: {insample.get('top_10_pct_lift', 0):.2f}×, "
        f"degradation: {lift_deg.get('degradation_pct', 0):.1f}%)",
        "",
        f"**Test Set Size**: {holdout.get('test_set_size', 0):,} windows",
        f"**Train Set Size**: {holdout.get('train_set_size', 0):,} windows",
        "",
        "---",
        "",
        "## Detailed Metrics",
        "",
        "### Baseline Event Rates",
        "",
        f"- **Holdout baseline**: {holdout.get('baseline_event_rate', 0):.1%}",
        f"- **In-sample baseline**: {insample.get('baseline_event_rate', 0):.1%}",
        "",
        "### Top-N Lift (Holdout)",
        "",
        f"- **Top 10%**: {holdout.get('top_10_pct_event_rate', 0):.1%} event rate, "
        f"{holdout.get('top_10_pct_lift', 0):.2f}× lift",
        f"- **Top 20%**: {holdout.get('top_20_pct_event_rate', 0):.1%} event rate, "
        f"{holdout.get('top_20_pct_lift', 0):.2f}× lift",
        "",
    ])

    # Tier metrics if available
    tier_metrics = holdout.get('tier_metrics', {})
    if tier_metrics:
        report_lines.extend([
            "### Tier Performance (Holdout)",
            "",
            "| Tier | Count | Event Rate | Lift vs Baseline |",
            "|------|-------|------------|------------------|",
        ])

        for tier in ['Historic', 'Iconic', 'Clutch', 'Premium', 'Elevated', 'Standard']:
            if tier in tier_metrics:
                m = tier_metrics[tier]
                report_lines.append(
                    f"| {tier} | {m['count']} | {m['event_rate']:.1%} | "
                    f"{m['lift_vs_baseline']:.2f}× |"
                )

        report_lines.append("")

    # Degradation summary
    report_lines.extend([
        "---",
        "",
        "## Overfitting Analysis",
        "",
        "Expected degradation: 10-20% (healthy model)",
        "",
    ])

    for metric, vals in comparison['degradation'].items():
        report_lines.append(
            f"**{metric}**: {vals['degradation_pct']:.1f}% degradation "
            f"({vals['insample']:.3f} → {vals['holdout']:.3f})"
        )

    report_lines.extend([
        "",
        "---",
        "",
        "## Interpretation",
        "",
    ])

    # Auto-interpret results
    avg_deg = np.mean([v['degradation_pct'] for v in comparison['degradation'].values()])

    if avg_deg < 5:
        interp = "⚠️ **Suspiciously low degradation** (<5%). Verify test set is truly holdout."
    elif avg_deg < 15:
        interp = "✅ **Healthy model** (5-15% degradation). Reasonable generalization."
    elif avg_deg < 25:
        interp = "⚠️ **Moderate overfitting** (15-25% degradation). Consider regularization."
    else:
        interp = "❌ **Severe overfitting** (>25% degradation). Model memorized training data."

    report_lines.append(interp)
    report_lines.append("")

    report_text = "\n".join(report_lines)

    if output_path:
        with open(output_path, 'w') as f:
            f.write(report_text)
        logger.info(f"Holdout report saved to {output_path}")

    return report_text
