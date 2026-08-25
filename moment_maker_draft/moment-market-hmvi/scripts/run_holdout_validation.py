#!/usr/bin/env python3
"""Run complete holdout validation pipeline.

This script:
1. Splits data chronologically (70% train, 30% test)
2. Scores both sets with calculate_hmvi()
3. Compares in-sample vs holdout metrics
4. Generates report with honest out-of-sample performance

Run: python scripts/run_holdout_validation.py data/processed/scored_windows.csv
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import argparse
from src.holdout_validation import (
    chronological_split,
    calculate_holdout_metrics,
    compare_insample_vs_holdout,
    generate_holdout_report
)
from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing


def main():
    parser = argparse.ArgumentParser(description='Run holdout validation')
    parser.add_argument('input', help='Path to scored windows CSV')
    parser.add_argument('--output-dir', default='outputs/holdout_validation',
                        help='Output directory for reports')
    parser.add_argument('--train-pct', type=float, default=0.70,
                        help='Training set percentage (default 0.70)')
    parser.add_argument('--date-col', default='game_date',
                        help='Date column name')
    parser.add_argument('--target', default='high_value_event_next_30_sec',
                        help='Target column name')
    args = parser.parse_args()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("HOLDOUT VALIDATION PIPELINE")
    print("=" * 70)
    print()

    # Load data
    print(f"Loading data from {args.input}...")
    df = pd.read_csv(args.input)
    print(f"✓ Loaded {len(df):,} windows")
    print()

    # Split chronologically
    print(f"Splitting chronologically ({args.train_pct:.0%} train, {1-args.train_pct:.0%} test)...")
    train_df, test_df = chronological_split(df, date_col=args.date_col, train_pct=args.train_pct)
    print(f"✓ Train: {len(train_df):,} windows")
    print(f"✓ Test: {len(test_df):,} windows (HOLDOUT - never seen during training)")
    print()

    # Score both sets
    print("Scoring train set...")
    train_df = calculate_hmvi(train_df, validate_inputs=True, data_source='computed')
    train_df = calculate_pricing(train_df)

    print("Scoring test set (holdout)...")
    test_df = calculate_hmvi(test_df, validate_inputs=True, data_source='computed')
    test_df = calculate_pricing(test_df)
    print()

    # Calculate metrics
    print("Calculating in-sample metrics (train set)...")
    train_metrics = calculate_holdout_metrics(train_df, train_df, target_col=args.target)

    print("Calculating holdout metrics (test set)...")
    holdout_metrics = calculate_holdout_metrics(train_df, test_df, target_col=args.target)
    print()

    # Compare
    comparison = compare_insample_vs_holdout(train_metrics, holdout_metrics)

    # Generate report
    report_path = output_dir / 'holdout_validation_report.md'
    print(f"Generating report: {report_path}...")
    report = generate_holdout_report(comparison, output_path=str(report_path))
    print()

    # Print summary
    print("=" * 70)
    print("HOLDOUT VALIDATION RESULTS")
    print("=" * 70)
    print()
    print(f"In-Sample AUC:  {train_metrics.get('auc', 0):.3f}")
    print(f"Holdout AUC:    {holdout_metrics.get('auc', 0):.3f}")
    print()
    print(f"In-Sample Top 10% Lift:  {train_metrics.get('top_10_pct_lift', 0):.2f}×")
    print(f"Holdout Top 10% Lift:    {holdout_metrics.get('top_10_pct_lift', 0):.2f}×")
    print()

    deg = comparison['degradation']
    if deg:
        avg_deg = sum(v['degradation_pct'] for v in deg.values()) / len(deg)
        print(f"Average Degradation: {avg_deg:.1f}%")
        if avg_deg < 15:
            print("✓ Healthy generalization (expected 10-20%)")
        elif avg_deg < 25:
            print("⚠️ Moderate overfitting")
        else:
            print("❌ Severe overfitting - model memorized training data")

    print()
    print(f"Full report saved to: {report_path}")
    print()

    # Save scored sets
    train_output = output_dir / 'train_scored.csv'
    test_output = output_dir / 'test_scored_holdout.csv'

    train_df.to_csv(train_output, index=False)
    test_df.to_csv(test_output, index=False)

    print(f"Train set saved: {train_output}")
    print(f"Test set saved: {test_output}")
    print()


if __name__ == '__main__':
    main()
