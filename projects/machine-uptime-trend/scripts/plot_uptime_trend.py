#!/usr/bin/env python3
"""
plot_uptime_trend.py
--------------------
Two modes:
  1. LIVE   — fetches data from DataSuite then plots
  2. OFFLINE — reads an existing CSV from data/ then plots

Usage (run from project root: ai-sql-agent-template/):

  # Live mode (requires Shopee network + credentials):
  set -a && source .presto_creds.env.txt && set +a
  python projects/machine-uptime-trend/scripts/plot_uptime_trend.py

  # Offline mode (already have CSV):
  python projects/machine-uptime-trend/scripts/plot_uptime_trend.py --csv projects/machine-uptime-trend/data/uptime_results.csv
"""

import argparse
import os
import sys

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import MultipleLocator

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECT_DIR  = os.path.join(os.path.dirname(__file__), "..")
SQL_FILE     = os.path.join(PROJECT_DIR, "scripts", "machine_uptime_10d.sql")
DATA_CSV     = os.path.join(PROJECT_DIR, "data",    "uptime_results.csv")
OUTPUT_PNG   = os.path.join(PROJECT_DIR, "outputs", "machine_uptime_trend.png")
SCRIPTS_DIR  = os.path.join(os.path.dirname(__file__), "..", "..", "..", "skills", "scripts")

MACHINES = ["CBS001PH2796", "CBSNC001PH2796", "CBSNC002PH2796"]
COLORS   = ["#1f77b4", "#ff7f0e", "#2ca02c"]


# ── Data fetching ──────────────────────────────────────────────────────────────

def fetch_live() -> pd.DataFrame:
    sys.path.insert(0, os.path.abspath(SCRIPTS_DIR))
    from datasuite_api_connect import run_query, save_results

    print("Reading SQL…")
    with open(SQL_FILE, "r") as f:
        sql = f.read()

    print("Submitting query to DataSuite…")
    df = run_query(sql, queue="regops-adhoc", idc="SG")
    save_results(df, DATA_CSV)
    print(f"Data saved to {DATA_CSV}")
    return df


def load_csv(path: str) -> pd.DataFrame:
    print(f"Loading data from {path}…")
    return pd.read_csv(path)


# ── Plotting ───────────────────────────────────────────────────────────────────

def plot(df: pd.DataFrame, output_path: str):
    df["create_date"] = pd.to_datetime(df["create_date"])
    df = df.sort_values(["machine_number", "create_date"])

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor("#f9f9f9")
    ax.set_facecolor("#ffffff")

    for machine, color in zip(MACHINES, COLORS):
        sub = df[df["machine_number"] == machine]
        if sub.empty:
            print(f"  ⚠  No data for {machine} — skipping.")
            continue
        ax.plot(
            sub["create_date"],
            sub["uptime_hours"],
            marker="o",
            linewidth=2,
            markersize=6,
            label=machine,
            color=color,
        )
        # Annotate each data point
        for _, row in sub.iterrows():
            ax.annotate(
                f"{row['uptime_hours']:.1f}h",
                xy=(row["create_date"], row["uptime_hours"]),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                fontsize=7.5,
                color=color,
            )

    # ── Axes & grid ────────────────────────────────────────────────────────────
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.xaxis.set_major_locator(mdates.DayLocator())
    plt.xticks(rotation=30, ha="right", fontsize=9)

    ax.yaxis.set_minor_locator(MultipleLocator(1))
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Uptime (hours)", fontsize=11)
    ax.set_xlabel("Date", fontsize=11)

    ax.grid(axis="y", linestyle="--", alpha=0.5, color="#cccccc")
    ax.grid(axis="y", which="minor", linestyle=":", alpha=0.3, color="#dddddd")
    ax.grid(axis="x", linestyle=":", alpha=0.3, color="#dddddd")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # ── 24 h reference line ────────────────────────────────────────────────────
    ax.axhline(y=24, color="red", linewidth=1, linestyle="--", alpha=0.6, label="24h max")

    # ── Title & legend ─────────────────────────────────────────────────────────
    ax.set_title(
        "Machine Uptime Trend — 5 Mar to 12 Mar 2026\n"
        "CBS001PH2796 · CBSNC001PH2796 · CBSNC002PH2796",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.legend(loc="lower right", fontsize=9, framealpha=0.8)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"\n✅ Chart saved → {output_path}")
    plt.close()


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Plot machine uptime trend")
    parser.add_argument(
        "--csv", default=None,
        help="Path to existing CSV. Omit to fetch live from DataSuite."
    )
    args = parser.parse_args()

    if args.csv:
        df = load_csv(args.csv)
    else:
        df = fetch_live()

    print(f"\nData shape  : {df.shape}")
    print(f"Date range  : {df['create_date'].min()} → {df['create_date'].max()}")
    print(f"Machines    : {sorted(df['machine_number'].unique())}")
    print()

    plot(df, OUTPUT_PNG)


if __name__ == "__main__":
    main()
