#!/usr/bin/env python3
"""HMVI CLI — Command-line interface for quick scoring and batch operations."""

import sys
import argparse
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing
from src.config import assign_tier, TIER_MULTIPLIERS


def score_single(args):
    """Score a single window from command-line args."""
    # Build window dict from args
    window = {
        "period": args.period,
        "minutes_remaining": args.minutes,
        "score_state": args.score_state,
        "faceoff_zone": args.zone,
        "strength_state": args.strength,
        "star_player_on_ice": args.star,
        "playoff_game": args.playoff,
        "overtime": args.ot,
        "national_broadcast": args.national,
        "rivalry_game": args.rivalry,
    }

    df = pd.DataFrame([window])

    # Single ad-hoc scores are always user_provided
    df = calculate_hmvi(df, base_price=args.base_price, validate_inputs=True, data_source='user_provided')
    df = calculate_pricing(df, base_price=args.base_price, sponsor_category=args.sponsor)

    row = df.iloc[0]

    print()
    print("=" * 60)
    print("HMVI SCORING RESULT")
    print("=" * 60)
    print(f"HMVI Score:  {row['hmvi_score']:.1f}")
    print(f"Tier:        {row['tier']}")
    print(f"Price:       ${row['final_price']:,.2f}")
    print()
    print("Component Breakdown:")
    if "hockey_moment_score" in row.index:
        print(f"  Hockey Moment:      {row['hockey_moment_score']:.1f}")
    if "replay_value_score" in row.index:
        print(f"  Replay Value:       {row['replay_value_score']:.1f}")
    if "sponsor_visibility_score" in row.index:
        print(f"  Sponsor Visibility: {row['sponsor_visibility_score']:.1f}")
    print()
    print("Pricing Breakdown:")
    print(f"  Base Price:         ${args.base_price:,}")
    print(f"  Tier Multiplier:    {row['tier_multiplier']:.1f}×")
    if "visibility_adjustment" in row.index:
        print(f"  Visibility Adj:     {row['visibility_adjustment']:.2f}×")
    if "demand_adjustment" in row.index:
        print(f"  Demand Adj:         {row['demand_adjustment']:.2f}×")
    print("=" * 60)
    print()


def batch_score(args):
    """Score batch of windows from CSV with validation."""
    print(f"Loading data from {args.input}...")

    from src.data_loader import load_windows
    df = load_windows(args.input)

    print(f"Scoring {len(df):,} windows...")

    # Determine data source based on input path
    data_source = 'video_verified' if 'video' in str(args.input).lower() else 'user_provided'

    print(f"🔒 Running input validation (source: {data_source})...")
    df = calculate_hmvi(df, base_price=args.base_price, validate_inputs=True, data_source=data_source)
    df = calculate_pricing(df, base_price=args.base_price, sponsor_category=args.sponsor)

    df.to_csv(args.output, index=False)

    print(f"✓ Scored {len(df):,} windows")
    print(f"✓ Output saved to: {args.output}")

    # Report validation results
    if 'gaming_detected' in df.columns and df['gaming_detected'].any():
        print(f"\n🚨 WARNING: Gaming patterns detected in {df['gaming_detected'].sum()} windows")
        print("   Review provenance columns and consider video verification")

    if 'tier_downgraded' in df.columns and df['tier_downgraded'].any():
        print(f"\n⚠️  {df['tier_downgraded'].sum()} windows downgraded due to insufficient confidence")

    capped_cols = [c for c in df.columns if c.endswith('_capped')]
    if capped_cols:
        total_capped = df[capped_cols].any(axis=1).sum()
        print(f"\n⚠️  {total_capped} windows had user-provided scores capped to prevent gaming")

    print()
    print("Tier Distribution:")
    tier_counts = df['tier'].value_counts()
    for tier in ["Standard", "Elevated", "Premium", "Clutch", "Iconic", "Historic"]:
        if tier in tier_counts.index:
            count = tier_counts[tier]
            pct = count / len(df) * 100
            print(f"  {tier:10s}: {count:4d} ({pct:5.1f}%)")


def tier_info(args):
    """Display tier information."""
    print()
    print("=" * 60)
    print("HMVI PRICING TIERS")
    print("=" * 60)
    print()
    print(f"{'Tier':<12} {'Score Range':<15} {'Multiplier':<12} {'Example Price'}")
    print("-" * 60)

    base = args.base_price

    tiers = [
        ("Standard", "0-25", 1.0),
        ("Elevated", "26-45", 1.5),
        ("Premium", "46-65", 2.5),
        ("Clutch", "66-80", 4.0),
        ("Iconic", "81-92", 6.0),
        ("Historic", "93-100", 10.0),
    ]

    for tier, score_range, mult in tiers:
        price = base * mult
        print(f"{tier:<12} {score_range:<15} {mult:<12.1f}× ${price:>10,.0f}")

    print()
    print(f"Base Price: ${base:,}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="HMVI CLI — Quick scoring and batch operations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Score a single window
  python cli.py score --period 3 --minutes 2 --zone offensive --pp --star

  # Batch score from CSV
  python cli.py batch --input data/raw/sample.csv --output scored.csv

  # Show tier information
  python cli.py tiers --base-price 12000
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Score command
    score_parser = subparsers.add_parser("score", help="Score a single window")
    score_parser.add_argument("--period", default="3", help="Period (1, 2, 3, OT)")
    score_parser.add_argument("--minutes", type=float, default=10.0, help="Minutes remaining")
    score_parser.add_argument("--score-state", default="tied",
                              choices=["tied", "one_goal", "two_goal", "blowout"],
                              help="Score state")
    score_parser.add_argument("--zone", default="neutral",
                              choices=["offensive", "neutral", "defensive"],
                              help="Faceoff zone")
    score_parser.add_argument("--strength", "--pp", dest="strength",
                              action="store_const", const="power_play", default="even",
                              help="Power play")
    score_parser.add_argument("--star", action="store_true", help="Star player on ice")
    score_parser.add_argument("--playoff", action="store_true", help="Playoff game")
    score_parser.add_argument("--ot", action="store_true", help="Overtime")
    score_parser.add_argument("--national", action="store_true", help="National broadcast")
    score_parser.add_argument("--rivalry", action="store_true", help="Rivalry game")
    score_parser.add_argument("--base-price", type=int, default=10000, help="Base price ($)")
    score_parser.add_argument("--sponsor", help="Sponsor category (beer, banking, etc.)")
    score_parser.set_defaults(func=score_single)

    # Batch command
    batch_parser = subparsers.add_parser("batch", help="Score batch from CSV")
    batch_parser.add_argument("--input", "-i", required=True, help="Input CSV file")
    batch_parser.add_argument("--output", "-o", required=True, help="Output CSV file")
    batch_parser.add_argument("--base-price", type=int, default=10000, help="Base price ($)")
    batch_parser.add_argument("--sponsor", help="Sponsor category")
    batch_parser.set_defaults(func=batch_score)

    # Tiers command
    tiers_parser = subparsers.add_parser("tiers", help="Show tier information")
    tiers_parser.add_argument("--base-price", type=int, default=10000, help="Base price ($)")
    tiers_parser.set_defaults(func=tier_info)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    main()
