# ============================================================
# ANALYZER
# Runs all stocks × all TFs × all lookbacks
# Produces full results + per-stock summary
# ============================================================

import logging
import os
import time
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from data_fetcher import fetch_data
from resampler    import resample_ohlcv, slice_lookback
from scorer       import score_timeframe

logger = logging.getLogger(__name__)


# ============================================================
# SINGLE STOCK ANALYSIS
# ============================================================

def analyze_stock(symbol: str,
                  df_1min: pd.DataFrame,
                  config) -> pd.DataFrame:
    """
    Test all TF × Lookback combinations for one stock.
    Returns DataFrame with one row per (TF, Lookback) combo.
    """
    rows = []

    tfs = range(config.TF_MIN, config.TF_MAX + 1, config.TF_STEP)

    for tf in tfs:
        # Resample once per TF (reuse for all lookbacks)
        df_tf_full = resample_ohlcv(df_1min, tf)

        if df_tf_full.empty:
            logger.warning(f"  {symbol} TF={tf}min: empty after resample")
            continue

        for lb_days in config.LOOKBACK_DAYS:

            # Slice to lookback window
            df_tf = slice_lookback(df_tf_full, lb_days)

            if len(df_tf) < config.MIN_RUNS:
                continue

            # Score
            metrics = score_timeframe(df_tf, config)

            row = {
                "symbol"        : symbol,
                "tf_min"        : tf,
                "lookback_days" : lb_days,
                "candles_in_win": len(df_tf),
                **metrics
            }
            rows.append(row)

        # Small pause every 10 TFs to be CPU-friendly
        if tf % 10 == 0:
            time.sleep(0.01)

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(rows)


# ============================================================
# PER-STOCK SUMMARY
# ============================================================

def summarize_stock(df_stock: pd.DataFrame,
                    config) -> Optional[Dict]:
    """
    From all TF×LB results for one stock, find:
    1. Best TF per lookback window
    2. Overall best TF (consistent across lookbacks)
    3. Reliability-weighted recommendation
    """
    if df_stock.empty:
        return None

    symbol = df_stock["symbol"].iloc[0]
    valid  = df_stock[df_stock["valid"] == True].copy()

    if valid.empty:
        return None

    # --- Best TF per lookback ---
    best_per_lb = {}
    for lb in config.LOOKBACK_DAYS:
        sub = valid[valid["lookback_days"] == lb]
        if not sub.empty:
            best_row = sub.loc[sub["sweet_score"].idxmax()]
            best_per_lb[lb] = {
                "tf_min"      : int(best_row["tf_min"]),
                "sweet_score" : round(best_row["sweet_score"], 4),
                "arl"         : round(best_row["arl"], 3),
                "consistency" : round(best_row["consistency"], 3),
                "total_runs"  : int(best_row["total_runs"]),
            }

    # --- Overall best TF (ranked by avg score across lookbacks) ---
    tf_avg = valid.groupby("tf_min").agg(
        avg_score   = ("sweet_score", "mean"),
        avg_arl     = ("arl", "mean"),
        avg_consist = ("consistency", "mean"),
        avg_runs    = ("total_runs", "mean"),
        count       = ("sweet_score", "count")
    ).reset_index()

    # Must appear in at least 3 lookback windows
    tf_avg = tf_avg[tf_avg["count"] >= 3]

    if tf_avg.empty:
        return None

    tf_avg = tf_avg.sort_values("avg_score", ascending=False)
    top    = tf_avg.iloc[0]
    top2   = tf_avg.iloc[1] if len(tf_avg) > 1 else None
    top3   = tf_avg.iloc[2] if len(tf_avg) > 2 else None

    summary = {
        "symbol"          : symbol,
        # Primary recommendation
        "best_tf"         : int(top["tf_min"]),
        "best_avg_score"  : round(top["avg_score"],   4),
        "best_avg_arl"    : round(top["avg_arl"],     3),
        "best_consistency": round(top["avg_consist"],  3),
        "best_avg_runs"   : round(top["avg_runs"],    1),
        # Secondary
        "second_tf"       : int(top2["tf_min"])       if top2 is not None else None,
        "second_score"    : round(top2["avg_score"],4) if top2 is not None else None,
        # Third
        "third_tf"        : int(top3["tf_min"])        if top3 is not None else None,
        "third_score"     : round(top3["avg_score"],4)  if top3 is not None else None,
        # Best per lookback
        "best_tf_30d"     : best_per_lb.get(30,  {}).get("tf_min"),
        "best_tf_90d"     : best_per_lb.get(90,  {}).get("tf_min"),
        "best_tf_180d"    : best_per_lb.get(180, {}).get("tf_min"),
        "best_tf_365d"    : best_per_lb.get(365, {}).get("tf_min"),
        "best_tf_730d"    : best_per_lb.get(730, {}).get("tf_min"),
        # Confidence: how many lookbacks agree on best_tf
        "lb_agreement"    : sum(
            1 for lb_info in best_per_lb.values()
            if lb_info["tf_min"] == int(top["tf_min"])
        ),
    }

    return summary


# ============================================================
# FULL ANALYSIS — ALL STOCKS
# ============================================================

def run_analysis(config) -> tuple:
    """
    Run full analysis for all stocks in watchlist.
    Returns (df_full, df_summary)
    """
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    # Max lookback needed = max of all LOOKBACK_DAYS
    max_days = max(config.LOOKBACK_DAYS)

    all_results  = []
    all_summaries = []

    total = len(config.WATCHLIST)

    for idx, symbol in enumerate(config.WATCHLIST, 1):
        logger.info(f"\n{'='*50}")
        logger.info(f"[{idx}/{total}] Processing {symbol}...")
        logger.info(f"{'='*50}")

        # Fetch data
        df_1min = fetch_data(symbol, max_days, config)

        if df_1min is None or df_1min.empty:
            logger.error(f"  No data for {symbol} — skipping")
            continue

        logger.info(f"  {len(df_1min)} 1-min bars fetched")

        # Analyze all TFs
        df_stock = analyze_stock(symbol, df_1min, config)

        if df_stock.empty:
            logger.warning(f"  No valid results for {symbol}")
            continue

        all_results.append(df_stock)

        # Summarize
        summary = summarize_stock(df_stock, config)
        if summary:
            all_summaries.append(summary)
            logger.info(
                f"  ✓ Best TF = {summary['best_tf']}min | "
                f"Score = {summary['best_avg_score']} | "
                f"ARL = {summary['best_avg_arl']} | "
                f"LB Agreement = {summary['lb_agreement']}/5"
            )

        # Save incrementally after each stock
        _save_incremental(df_stock, all_summaries, config)

        # Pause between stocks
        time.sleep(1.0)

    # Final save
    df_full    = pd.concat(all_results,   ignore_index=True) if all_results    else pd.DataFrame()
    df_summary = pd.DataFrame(all_summaries)                  if all_summaries else pd.DataFrame()

    return df_full, df_summary


# ============================================================
# INCREMENTAL SAVE
# ============================================================

def _save_incremental(df_stock: pd.DataFrame,
                      summaries: List[Dict],
                      config):
    """Save after each stock so progress is not lost."""

    # Full results
    out_full = os.path.join(config.OUTPUT_DIR, config.OUTPUT_FILE)
    header   = not os.path.exists(out_full)
    df_stock.to_csv(out_full, mode="a", header=header, index=False)

    # Summary
    if summaries:
        out_sum = os.path.join(config.OUTPUT_DIR, config.SUMMARY_FILE)
        pd.DataFrame(summaries).to_csv(out_sum, index=False)

    logger.info(f"  Results saved → {out_full}")
