#!/usr/bin/env python3
# ============================================================
# SWEET SPOT FINDER — MAIN
# Usage:
#   python main.py                    # run all stocks
#   python main.py --symbol COFORGE   # run single stock
#   python main.py --summary          # print summary of saved results
# ============================================================

import argparse
import logging
import os
import sys
import time
from datetime import datetime

import pandas as pd

# ============================================================
# LOGGING SETUP
# ============================================================

os.makedirs("results", exist_ok=True)

log_file = f"results/run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level   = logging.INFO,
    format  = "%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt = "%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file)
    ]
)

logger = logging.getLogger(__name__)


# ============================================================
# ARGS
# ============================================================

def parse_args():
    p = argparse.ArgumentParser(description="Sweet Spot Finder")
    p.add_argument("--symbol",  type=str, default=None,
                   help="Run for single symbol only (e.g. COFORGE)")
    p.add_argument("--summary", action="store_true",
                   help="Print summary of saved results and exit")
    p.add_argument("--min-runs", type=int, default=None,
                   help="Override MIN_RUNS from config")
    return p.parse_args()


# ============================================================
# SUMMARY PRINTER
# ============================================================

def print_summary(config):
    """Print formatted summary from saved CSV."""
    summary_file = os.path.join(config.OUTPUT_DIR, config.SUMMARY_FILE)

    if not os.path.exists(summary_file):
        print(f"No summary file found at {summary_file}")
        print("Run the analysis first.")
        return

    df = pd.read_csv(summary_file)

    if df.empty:
        print("Summary file is empty.")
        return

    print("\n" + "="*75)
    print("  SWEET SPOT FINDER — RESULTS SUMMARY")
    print("="*75)
    print(f"  {'Symbol':<20} {'BestTF':>7} {'Score':>8} {'ARL':>6} "
          f"{'Consist':>8} {'Runs':>6} {'Agree':>7} {'2nd':>5} {'3rd':>5}")
    print("-"*75)

    for _, row in df.iterrows():
        agree_str = f"{int(row.lb_agreement)}/5"
        second    = f"{int(row.second_tf)}m"  if pd.notna(row.second_tf) else "-"
        third     = f"{int(row.third_tf)}m"   if pd.notna(row.third_tf)  else "-"

        print(f"  {row.symbol:<20} "
              f"{int(row.best_tf):>5}min "
              f"{row.best_avg_score:>8.4f} "
              f"{row.best_avg_arl:>6.2f} "
              f"{row.best_consistency:>8.3f} "
              f"{row.best_avg_runs:>6.0f} "
              f"{agree_str:>7} "
              f"{second:>5} "
              f"{third:>5}")

    print("="*75)
    print(f"\n  Best TF per Lookback Window:")
    print(f"  {'Symbol':<20} {'30D':>5} {'90D':>5} {'180D':>6} "
          f"{'365D':>6} {'730D':>6}")
    print("-"*75)

    for _, row in df.iterrows():
        def fmt(v):
            return f"{int(v)}m" if pd.notna(v) else "-"
        print(f"  {row.symbol:<20} "
              f"{fmt(row.best_tf_30d):>5} "
              f"{fmt(row.best_tf_90d):>5} "
              f"{fmt(row.best_tf_180d):>6} "
              f"{fmt(row.best_tf_365d):>6} "
              f"{fmt(row.best_tf_730d):>6}")

    print("="*75)
    print(f"\n  Full results : results/{config.OUTPUT_FILE}")
    print(f"  Summary      : results/{config.SUMMARY_FILE}")
    print(f"  Log          : {log_file}\n")


# ============================================================
# MAIN
# ============================================================

def main():
    args = parse_args()

    import config as cfg

    # Override config if needed
    if args.min_runs:
        cfg.MIN_RUNS = args.min_runs

    # Summary only mode
    if args.summary:
        print_summary(cfg)
        return

    # Validate credentials
    if not cfg.FYERS_ACCESS_TOKEN and not cfg.DHAN_ACCESS_TOKEN:
        logger.error(
            "No API tokens set!\n"
            "Edit config.py and set FYERS_ACCESS_TOKEN or DHAN_ACCESS_TOKEN"
        )
        sys.exit(1)

    # Single symbol mode
    if args.symbol:
        # Find full symbol in watchlist
        match = [s for s in cfg.WATCHLIST
                 if args.symbol.upper() in s.upper()]
        if not match:
            # Add it directly if not in watchlist
            match = [f"NSE:{args.symbol.upper()}-EQ"]
        cfg.WATCHLIST = match
        logger.info(f"Single symbol mode: {cfg.WATCHLIST}")

    # Clean old output file for fresh run
    out_full = os.path.join(cfg.OUTPUT_DIR, cfg.OUTPUT_FILE)
    if os.path.exists(out_full) and not args.symbol:
        backup = out_full.replace(".csv",
                 f"_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
        os.rename(out_full, backup)
        logger.info(f"Previous results backed up → {backup}")

    # Run
    from analyzer import run_analysis

    logger.info(f"\nStarting Sweet Spot Finder")
    logger.info(f"Stocks     : {len(cfg.WATCHLIST)}")
    logger.info(f"TF range   : {cfg.TF_MIN} to {cfg.TF_MAX} min "
                f"(step {cfg.TF_STEP})")
    logger.info(f"Lookbacks  : {cfg.LOOKBACK_DAYS}")
    logger.info(f"Min runs   : {cfg.MIN_RUNS}")
    logger.info(f"Output     : {cfg.OUTPUT_DIR}/")

    t0 = time.time()
    df_full, df_summary = run_analysis(cfg)
    elapsed = time.time() - t0

    logger.info(f"\nDone in {elapsed:.1f}s")
    logger.info(f"Total rows : {len(df_full)}")

    print_summary(cfg)


if __name__ == "__main__":
    main()
