#!/usr/bin/env python3
"""Generate game-by-game revenue breakdown Excel with sensitivity analysis."""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing
from src.data_loader import load_windows


def generate_revenue_breakdown(data_path: str, output_path: str = "revenue_breakdown.xlsx",
                               base_price: float = 10_000):
    """Generate Excel workbook with revenue analysis."""

    print(f"Loading data from {data_path}...")
    df = load_windows(data_path)

    print("Scoring windows...")
    df = calculate_hmvi(df, base_price=base_price)

    print("Calculating pricing...")
    df = calculate_pricing(df, base_price=base_price)

    # Determine which price column to use
    price_col = "final_price" if "final_price" in df.columns else "model_suggested_price"

    # Prepare Excel writer
    output_file = Path(output_path)
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:

        # Tab 1: Game-by-Game Summary
        if "game_id" in df.columns:
            game_summary = df.groupby("game_id").agg({
                "hmvi_score": ["count", "mean", "median"],
                price_col: ["sum", "mean", "median", "min", "max"],
                "tier": lambda x: x.value_counts().to_dict()
            }).reset_index()

            game_summary.columns = ["game_id", "windows", "avg_hmvi", "median_hmvi",
                                   "revenue_hmvi", "avg_price", "median_price",
                                   "min_price", "max_price", "tier_mix"]

            # Add flat rate comparison
            game_summary["revenue_flat"] = game_summary["windows"] * base_price
            game_summary["delta"] = game_summary["revenue_hmvi"] - game_summary["revenue_flat"]
            game_summary["delta_pct"] = (game_summary["delta"] / game_summary["revenue_flat"] * 100).round(2)

            game_summary.to_excel(writer, sheet_name="Game-by-Game", index=False)
        else:
            # No game_id, create single aggregate
            total_windows = len(df)
            total_revenue = df[price_col].sum()
            flat_revenue = total_windows * base_price

            summary = pd.DataFrame([{
                "windows": total_windows,
                "revenue_hmvi": total_revenue,
                "revenue_flat": flat_revenue,
                "delta": total_revenue - flat_revenue,
                "delta_pct": (total_revenue - flat_revenue) / flat_revenue * 100
            }])
            summary.to_excel(writer, sheet_name="Summary", index=False)

        # Tab 2: Tier Distribution
        tier_dist = df.groupby("tier").agg({
            "hmvi_score": "count",
            price_col: ["sum", "mean", "min", "max"]
        }).reset_index()
        tier_dist.columns = ["tier", "count", "revenue", "avg_price", "min_price", "max_price"]
        tier_dist["pct_inventory"] = (tier_dist["count"] / len(df) * 100).round(2)
        tier_dist.to_excel(writer, sheet_name="Tier Distribution", index=False)

        # Tab 3: Sensitivity Analysis
        sell_through_rates = [0.60, 0.80, 1.00]
        base_prices = [8_000, 10_000, 12_000]

        sensitivity_rows = []
        for st in sell_through_rates:
            for bp in base_prices:
                # Recalculate with new base price
                df_temp = df.copy()
                df_temp["temp_price"] = df_temp[price_col] * (bp / base_price)

                windows_sold = int(len(df_temp) * st)
                top_windows = df_temp.nlargest(windows_sold, "hmvi_score")

                revenue_hmvi = top_windows["temp_price"].sum()
                revenue_flat = windows_sold * bp
                delta = revenue_hmvi - revenue_flat

                sensitivity_rows.append({
                    "sell_through": f"{st:.0%}",
                    "base_price": f"${bp:,}",
                    "windows_sold": windows_sold,
                    "revenue_hmvi": revenue_hmvi,
                    "revenue_flat": revenue_flat,
                    "delta": delta,
                    "delta_pct": f"{delta / revenue_flat * 100:.1f}%"
                })

        sensitivity_df = pd.DataFrame(sensitivity_rows)
        sensitivity_df.to_excel(writer, sheet_name="Sensitivity", index=False)

        # Tab 4: Assumptions (UPDATED 2026-07-28: 5-tier model, MLSE inventory)
        from src.config import MLSE_INVENTORY

        assumptions = pd.DataFrame([
            {"Parameter": "Base Price", "Value": f"${base_price:,}",
             "Notes": "Pilot baseline pending market validation"},
            {"Parameter": "Tier Multipliers", "Value": "1.0× to 6.0×",
             "Notes": "Standard through Iconic (5 tiers)"},
            {"Parameter": "Historic Tier", "Value": "REMOVED",
             "Notes": "Unreachable threshold (max score 62.7 vs 93 min)"},
            {"Parameter": "Price Column", "Value": price_col,
             "Notes": "Which pricing path used"},
            {"Parameter": "Total Windows", "Value": len(df),
             "Notes": "Total inventory in this dataset"},
            {"Parameter": "MLSE Controllable Inventory",
             "Value": f"{MLSE_INVENTORY['total_controllable_windows']:,}",
             "Notes": "Regular season: 40 local + 21 national games"},
            {"Parameter": "Playoff Inventory", "Value": "0",
             "Notes": "NHL controls 100% of playoff DED"},
            {"Parameter": "Data Source", "Value": data_path,
             "Notes": "Input data file"}
        ])
        assumptions.to_excel(writer, sheet_name="Assumptions", index=False)

        # Tab 5: Raw Data (first 1000 rows)
        df_export = df[["hmvi_score", "tier", price_col]].copy()
        if "game_id" in df.columns:
            df_export.insert(0, "game_id", df["game_id"])
        if "game_date" in df.columns:
            df_export.insert(1, "game_date", df["game_date"])

        df_export.head(1000).to_excel(writer, sheet_name="Raw Data (sample)", index=False)

    print(f"\n✅ Revenue breakdown saved to: {output_file.absolute()}")
    return output_file


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate revenue breakdown Excel")
    parser.add_argument("data_path", help="Path to scored CSV file")
    parser.add_argument("--output", "-o", default="revenue_breakdown.xlsx",
                       help="Output Excel file path")
    parser.add_argument("--base-price", type=float, default=10_000,
                       help="Base price per window (default: $10,000)")
    args = parser.parse_args()

    generate_revenue_breakdown(args.data_path, args.output, args.base_price)
