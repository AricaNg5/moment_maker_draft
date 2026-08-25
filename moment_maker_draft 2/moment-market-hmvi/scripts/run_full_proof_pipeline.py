#!/usr/bin/env python3
"""End-to-end proof pipeline — score, validate, visualize, export."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from src.data_loader import load_windows
from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing
from src.backtest import run_backtest, compute_prediction_metrics
from src.baselines import compare_to_baselines
from src.visualize_backtest import generate_all_plots


def run_full_pipeline(data_path: str, output_dir: str = "outputs/proof"):
    """Run complete proof generation pipeline."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("HMVI MODEL PROOF PIPELINE")
    print("=" * 60)

    # Step 1: Load data
    print("\n[1/7] Loading data...")
    df = load_windows(data_path)
    print(f"  ✓ Loaded {len(df):,} windows")

    # Step 2: Score
    print("\n[2/7] Calculating HMVI scores...")
    df = calculate_hmvi(df)
    print(f"  ✓ Scored {len(df):,} windows")
    print(f"  ✓ Mean HMVI: {df['hmvi_score'].mean():.1f}")
    print(f"  ✓ Score range: {df['hmvi_score'].min():.1f} - {df['hmvi_score'].max():.1f}")

    # Step 3: Price
    print("\n[3/7] Calculating pricing...")
    df = calculate_pricing(df)
    tier_counts = df['tier'].value_counts()
    print(f"  ✓ Tier distribution:")
    for tier in ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]:
        if tier in tier_counts.index:
            print(f"    - {tier}: {tier_counts[tier]} ({tier_counts[tier]/len(df)*100:.1f}%)")

    # Step 4: Backtest
    print("\n[4/7] Running backtest...")
    backtest_results = run_backtest(df)
    print(f"  ✓ Mode: {backtest_results['mode']}")
    if backtest_results.get('overall_high_value_event_rate'):
        print(f"  ✓ Overall HVE rate: {backtest_results['overall_high_value_event_rate']:.1%}")

    for seg_name, seg_data in backtest_results['segments'].items():
        print(f"  ✓ {seg_name}: {seg_data['hve_lift_vs_avg']:.2f}× lift")

    # Step 5: Prediction metrics
    print("\n[5/7] Computing prediction metrics...")
    pred_metrics = compute_prediction_metrics(df)
    if pred_metrics:
        print(f"  ✓ AUC: {pred_metrics.get('auc', 0):.3f}")
        print(f"  ✓ Precision: {pred_metrics.get('precision', 0):.3f}")
        print(f"  ✓ Recall: {pred_metrics.get('recall', 0):.3f}")
        print(f"  ✓ Top 10% lift: {pred_metrics.get('top10_event_lift', 0):.2f}×")
    else:
        print("  ⚠ No prediction metrics (missing outcome columns)")

    # Step 6: Baseline comparison
    print("\n[6/7] Comparing to baselines...")
    baseline_results = compare_to_baselines(df)
    if baseline_results and 'error' not in baseline_results:
        print(f"  ✓ HMVI AUC: {baseline_results.get('auc', 0):.3f}")
        print(f"  ✓ Random baseline: {baseline_results.get('random_auc', 0):.3f}")
        print(f"  ✓ Period-only baseline: {baseline_results.get('period_only_auc', 0):.3f}")
        print(f"  ✓ Improvement vs random: +{baseline_results.get('improvement_vs_random', 0):.3f}")
        print(f"  ✓ Improvement vs period: +{baseline_results.get('improvement_vs_period', 0):.3f}")
    else:
        print("  ⚠ Baseline comparison skipped (missing outcome columns)")

    # Step 7: Generate visualizations
    print("\n[7/7] Generating visualizations...")
    plots = generate_all_plots(df, output_dir)
    if plots:
        for plot_name, plot_path in plots.items():
            print(f"  ✓ {plot_name}: {plot_path}")
    else:
        print("  ⚠ Visualizations skipped (matplotlib not available or missing columns)")

    # Save scored data
    scored_output = output_dir / "scored_data.csv"
    df.to_csv(scored_output, index=False)
    print(f"\n✓ Scored data saved: {scored_output}")

    # Summary report
    summary_path = output_dir / "summary.txt"
    with open(summary_path, 'w') as f:
        f.write("HMVI MODEL PROOF SUMMARY\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Data Source: {data_path}\n")
        f.write(f"Total Windows: {len(df):,}\n")
        f.write(f"Mean HMVI Score: {df['hmvi_score'].mean():.1f}\n\n")

        f.write("TIER DISTRIBUTION:\n")
        for tier in ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]:
            if tier in tier_counts.index:
                f.write(f"  {tier}: {tier_counts[tier]} ({tier_counts[tier]/len(df)*100:.1f}%)\n")

        f.write("\nBACKTEST RESULTS:\n")
        f.write(f"  Mode: {backtest_results['mode']}\n")
        if backtest_results.get('overall_high_value_event_rate'):
            f.write(f"  Overall HVE Rate: {backtest_results['overall_high_value_event_rate']:.1%}\n")

        for seg_name, seg_data in backtest_results['segments'].items():
            f.write(f"  {seg_name}: {seg_data['hve_lift_vs_avg']:.2f}× lift\n")

        if pred_metrics:
            f.write("\nPREDICTION METRICS:\n")
            f.write(f"  AUC: {pred_metrics.get('auc', 0):.3f}\n")
            f.write(f"  Precision: {pred_metrics.get('precision', 0):.3f}\n")
            f.write(f"  Recall: {pred_metrics.get('recall', 0):.3f}\n")

        if baseline_results and 'error' not in baseline_results:
            f.write("\nBASELINE COMPARISON:\n")
            f.write(f"  HMVI AUC: {baseline_results.get('auc', 0):.3f}\n")
            f.write(f"  Random: {baseline_results.get('random_auc', 0):.3f}\n")
            f.write(f"  Period-only: {baseline_results.get('period_only_auc', 0):.3f}\n")

        f.write(f"\nVisualizations saved to: {output_dir}/\n")

    print(f"✓ Summary report: {summary_path}")

    print("\n" + "=" * 60)
    print("PROOF PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\nAll outputs saved to: {output_dir.absolute()}")

    return df, backtest_results, pred_metrics, baseline_results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run full HMVI proof pipeline")
    parser.add_argument("data_path", help="Path to input CSV file")
    parser.add_argument("--output", "-o", default="outputs/proof",
                       help="Output directory for all proof artifacts")
    args = parser.parse_args()

    run_full_pipeline(args.data_path, args.output)
