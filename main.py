#!/usr/bin/env python3
# ============================================================
# SWEET SPOT FINDER — MAIN
# Usage:
#   python main.py                      # run all stocks
#   python main.py --symbol COFORGE     # run single stock
#   python main.py --summary            # print summary
#   python main.py --sessions           # session analysis all stocks
#   python main.py --sessions --symbol COFORGE  # single stock sessions
# ============================================================

import argparse
import logging
import os
import sys
import time
from datetime import datetime

import pandas as pd

# ── Logging — utf-8 to fix Windows CMD unicode errors ─────────
os.makedirs("results", exist_ok=True)
log_file = f"results/run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level   = logging.INFO,
    format  = "%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt = "%H:%M:%S",
    handlers=[
        logging.StreamHandler(
            open(sys.stdout.fileno(), mode='w',
                 encoding='utf-8', buffering=1)
        ),
        logging.FileHandler(log_file, encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
# ARGS
# ============================================================

def parse_args():
    p = argparse.ArgumentParser(description="Sweet Spot Finder")
    p.add_argument("--symbol",   type=str, default=None)
    p.add_argument("--summary",  action="store_true")
    p.add_argument("--sessions", action="store_true",
                   help="Run session behavior analysis")
    p.add_argument("--min-runs", type=int, default=None)
    return p.parse_args()


# ============================================================
# SWEET SPOT SUMMARY PRINTER
# ============================================================

def print_summary(config):
    summary_file = os.path.join(config.OUTPUT_DIR, config.SUMMARY_FILE)
    if not os.path.exists(summary_file):
        print(f"No summary found at {summary_file}")
        return

    df = pd.read_csv(summary_file)
    if df.empty:
        print("Summary is empty.")
        return

    df["sym"] = df["symbol"].str.replace("NSE:","").str.replace("-EQ","")

    print("\n" + "="*90)
    print("  SWEET SPOT RESULTS")
    print("="*90)
    print(f"  {'Symbol':<14} {'SwTF':>5} {'Score':>7} {'ARL':>5} "
          f"{'ClTF':>5} {'ClScore':>8} {'ClRate':>7} {'ClLen':>6} "
          f"{'MaxRun':>7} {'Agree':>6}")
    print("-"*90)

    for _, row in df.iterrows():
        cl_tf    = f"{int(row.best_cluster_tf)}m"  if pd.notna(row.get("best_cluster_tf")) else "-"
        cl_score = f"{row.best_cluster_score:.3f}" if pd.notna(row.get("best_cluster_score")) else "-"
        cl_rate  = f"{row.best_cluster_rate:.2f}"  if pd.notna(row.get("best_cluster_rate")) else "-"
        cl_len   = f"{row.best_avg_cluster_len:.2f}" if pd.notna(row.get("best_avg_cluster_len")) else "-"
        max_run  = f"{int(row.best_max_run)}"      if pd.notna(row.get("best_max_run")) else "-"
        agree    = f"{int(row.cluster_lb_agreement)}/5" if pd.notna(row.get("cluster_lb_agreement")) else "-"

        print(f"  {row.sym:<14} "
              f"{int(row.best_tf):>3}min "
              f"{row.best_avg_score:>7.4f} "
              f"{row.best_avg_arl:>5.2f} "
              f"{cl_tf:>5} "
              f"{cl_score:>8} "
              f"{cl_rate:>7} "
              f"{cl_len:>6} "
              f"{max_run:>7} "
              f"{agree:>6}")

    print("="*90)
    print(f"\n  ClTF=Best cluster timeframe | ClScore=Cluster quality")
    print(f"  ClRate=% runs that are 3+ candles | ClLen=Avg cluster length")
    print(f"  MaxRun=Longest run seen | Agree=Lookback window agreement\n")


# ============================================================
# SESSION ANALYSIS
# ============================================================

def run_session_analysis(config, symbol_filter=None):
    from data_fetcher    import fetch_data
    from session_analyzer import build_session_profile, analyze_sessions_batch

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    watchlist = config.WATCHLIST
    if symbol_filter:
        watchlist = [s for s in watchlist
                     if symbol_filter.upper() in s.upper()]
        if not watchlist:
            watchlist = [f"NSE:{symbol_filter.upper()}-EQ"]

    logger.info(f"Session analysis: {len(watchlist)} stocks")

    symbols_data = {}
    for idx, symbol in enumerate(watchlist, 1):
        logger.info(f"[{idx}/{len(watchlist)}] Fetching {symbol}...")
        df = fetch_data(symbol, 365, config)
        if df is not None and len(df) > 1000:
            symbols_data[symbol] = df
        time.sleep(0.5)

    if not symbols_data:
        logger.error("No data fetched for session analysis")
        return

    out_path = os.path.join(config.OUTPUT_DIR, "session_results.csv")
    df_out   = analyze_sessions_batch(symbols_data,
                                      lookback_days=365,
                                      output_path=out_path)

    if df_out.empty:
        logger.error("No session results generated")
        return

    # Print summary
    df_out["sym"] = df_out["symbol"].str.replace(
        "NSE:","").str.replace("-EQ","")

    print("\n" + "="*100)
    print("  SESSION BEHAVIOR ANALYSIS")
    print("="*100)
    print(f"  {'Symbol':<14} {'BestSess':>10} "
          f"{'Morn%':>6} {'MidM%':>6} {'Aftn%':>6} {'Clos%':>6}  "
          f"{'M->MM':>10} {'MM->AF':>10} {'AF->CL':>10}  "
          f"{'CloseRev':>9} {'CloseBig':>9}")
    print("-"*100)

    sess_map = {
        "MORNING":"morn", "MID_MORN":"mid_", "AFTERNOON":"aftn", "CLOSING":"clos"
    }

    for _, row in df_out.iterrows():
        def gc(col, fmt=".0%"):
            v = row.get(col)
            return f"{v:{fmt}}" if pd.notna(v) else "-"

        morn_c = gc("morn_consistency", ".0%")
        midm_c = gc("mid__consistency", ".0%")
        aftn_c = gc("aftn_consistency", ".0%")
        clos_c = gc("clos_consistency", ".0%")

        t1 = str(row.get("trans_MORNING_to_MID_MORN",   "-"))[:3]
        t2 = str(row.get("trans_MID_MORN_to_AFTERNOON",  "-"))[:3]
        t3 = str(row.get("trans_AFTERNOON_to_CLOSING",   "-"))[:3]

        cl_rev = gc("close_rev_afternoon", ".0%")
        cl_big = gc("close_big_move_rate", ".0%")

        print(f"  {row.sym:<14} "
              f"{str(row.get('best_session','-')):<10} "
              f"{morn_c:>6} {midm_c:>6} {aftn_c:>6} {clos_c:>6}  "
              f"{t1:>10} {t2:>10} {t3:>10}  "
              f"{cl_rev:>9} {cl_big:>9}")

    print("="*100)
    print(f"\n  Consistency % = how often session moves same direction")
    print(f"  Transition: CON=Continues REV=Reverses RAN=Random")
    print(f"  CloseRev = % days closing reverses afternoon")
    print(f"  CloseBig = % days closing has >0.3% move")
    print(f"\n  Full data saved to: {out_path}\n")


# ============================================================
# MAIN
# ============================================================

def main():
    args = parse_args()
    import config as cfg

    if args.min_runs:
        cfg.MIN_RUNS = args.min_runs

    if args.summary:
        print_summary(cfg)
        return

    if not cfg.FYERS_ACCESS_TOKEN and not cfg.DHAN_ACCESS_TOKEN:
        logger.error("No API tokens set in config.py")
        sys.exit(1)

    # ── Session Analysis Mode ──────────────────────────────────
    if args.sessions:
        run_session_analysis(cfg, symbol_filter=args.symbol)
        return

    # ── Sweet Spot Analysis Mode ───────────────────────────────
    if args.symbol:
        match = [s for s in cfg.WATCHLIST
                 if args.symbol.upper() in s.upper()]
        if not match:
            match = [f"NSE:{args.symbol.upper()}-EQ"]
        cfg.WATCHLIST = match
        logger.info(f"Single symbol mode: {cfg.WATCHLIST}")

    out_full = os.path.join(cfg.OUTPUT_DIR, cfg.OUTPUT_FILE)
    if os.path.exists(out_full) and not args.symbol:
        backup = out_full.replace(
            ".csv",
            f"_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        os.rename(out_full, backup)
        logger.info(f"Previous results backed up")

    from analyzer import run_analysis

    logger.info(f"Starting Sweet Spot Finder")
    logger.info(f"Stocks    : {len(cfg.WATCHLIST)}")
    logger.info(f"TF range  : {cfg.TF_MIN} to {cfg.TF_MAX} min")
    logger.info(f"Lookbacks : {cfg.LOOKBACK_DAYS}")
    logger.info(f"Min runs  : {cfg.MIN_RUNS}")

    t0 = time.time()
    df_full, df_summary = run_analysis(cfg)
    elapsed = time.time() - t0

    logger.info(f"Done in {elapsed:.1f}s | Rows: {len(df_full)}")
    print_summary(cfg)


if __name__ == "__main__":
    main()
