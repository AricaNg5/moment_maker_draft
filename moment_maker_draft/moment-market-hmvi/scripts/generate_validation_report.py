#!/usr/bin/env python3
"""Generate exportable validation report for HMVI model."""

import sys
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scoring import calculate_hmvi
from src.backtest import run_backtest, compute_prediction_metrics
from src.data_loader import load_windows


def generate_validation_report(data_path: str, output_path: str = "validation_report.md"):
    """Generate markdown validation report with metrics and recommendations."""

    print(f"Loading data from {data_path}...")
    df = load_windows(data_path)

    print("Scoring windows...")
    df = calculate_hmvi(df)

    print("Running backtest...")
    backtest_results = run_backtest(df)

    print("Computing prediction metrics...")
    pred_metrics = compute_prediction_metrics(df)

    # Build report
    report = []
    report.append("# HMVI Model Validation Report\n")
    report.append(f"**Generated**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}\n")
    report.append(f"**Dataset**: {data_path}\n")
    report.append(f"**Mode**: {backtest_results['mode'].upper()}\n\n")

    report.append("---\n\n")
    report.append("## Executive Summary\n\n")

    if pred_metrics:
        auc = pred_metrics.get('auc', 0)
        report.append(f"**Model Accuracy (AUC)**: {auc:.3f}\n")
        report.append(f"**Precision**: {pred_metrics.get('precision', 0):.3f}\n")
        report.append(f"**Recall**: {pred_metrics.get('recall', 0):.3f}\n")
        report.append(f"**Top 10% Lift**: {pred_metrics.get('top10_event_lift', 0):.2f}×\n\n")

    report.append(f"**Total Windows Evaluated**: {backtest_results['total_windows']:,}\n")
    report.append(f"**Overall High-Value Event Rate**: {backtest_results['overall_high_value_event_rate']:.1%}\n\n")

    report.append("---\n\n")
    report.append("## Predictive Lift by Segment\n\n")
    report.append("| Segment | Count | HVE Rate | Goal Rate | HVE Lift | Goal Lift |\n")
    report.append("|---------|-------|----------|-----------|----------|----------|\n")

    for seg_name, seg_data in backtest_results['segments'].items():
        report.append(f"| {seg_name.replace('_', ' ').title()} | ")
        report.append(f"{seg_data['count']:,} | ")
        report.append(f"{seg_data['high_value_event_rate']:.1%} | ")
        report.append(f"{seg_data['goal_rate']:.1%} | ")
        report.append(f"{seg_data['hve_lift_vs_avg']:.2f}× | ")
        report.append(f"{seg_data['goal_lift_vs_avg']:.2f}× |\n")

    if 'revenue_summary' in backtest_results:
        rev = backtest_results['revenue_summary']
        report.append("\n---\n\n")
        report.append("## Revenue Impact Analysis\n\n")
        report.append(f"**HMVI Pricing Revenue**: ${rev['revenue_model']:,.2f}\n")
        report.append(f"**Flat Rate Revenue ($10K/window)**: ${rev['revenue_flat']:,}\n")
        report.append(f"**Delta**: ${rev['revenue_model'] - rev['revenue_flat']:,.2f} ({rev['revenue_delta_pct']:.1%})\n\n")

    report.append("---\n\n")
    report.append("## Model Interpretation\n\n")

    if pred_metrics and pred_metrics.get('auc', 0) > 0.65:
        report.append("✅ **ACCEPTABLE** — Model demonstrates predictive lift above baseline.\n\n")
    else:
        report.append("⚠️ **NEEDS IMPROVEMENT** — Model AUC below 0.65 threshold.\n\n")

    report.append("### Key Findings\n\n")

    top10_lift = backtest_results['segments'].get('top_10_pct', {}).get('hve_lift_vs_avg', 0)
    if top10_lift > 2.5:
        report.append(f"- Top 10% windows show **{top10_lift:.1f}× lift** — strong tier separation\n")
    else:
        report.append(f"- Top 10% windows show only {top10_lift:.1f}× lift — weak tier separation\n")

    report.append("\n### Recommendations\n\n")

    if backtest_results['mode'] == 'in_sample':
        report.append("⚠️ **CRITICAL**: This is IN-SAMPLE validation. Run holdout test for credible proof.\n\n")

    if pred_metrics and pred_metrics.get('fpr', 1.0) > 0.20:
        report.append("- False positive rate >20%. Consider stricter tier thresholds for Clutch+.\n")

    report.append("\n---\n\n")
    report.append("**For questions**: hmvi-support@mlse.com\n")

    # Write report
    output_file = Path(output_path)
    output_file.write_text(''.join(report))
    print(f"\n✅ Report saved to: {output_file.absolute()}")

    return output_file


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate HMVI validation report")
    parser.add_argument("data_path", help="Path to scored CSV file")
    parser.add_argument("--output", "-o", default="validation_report.md",
                       help="Output file path")
    args = parser.parse_args()

    generate_validation_report(args.data_path, args.output)
