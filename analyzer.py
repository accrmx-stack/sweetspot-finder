# ============================================================
# ANALYZER
# Runs all stocks x all TFs x all lookbacks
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
    rows = []
    tfs  = range(config.TF_MIN, config.TF_MAX + 1, config.TF_STEP)

    for tf in tfs:
        df_tf_full = resample_ohlcv(df_1min, tf)
        if df_tf_full.empty:
            continue

        for lb_days in config.LOOKBACK_DAYS:
            df_tf = slice_lookback(df_tf_full, lb_days)
            if len(df_tf) < config.MIN_RUNS:
                continue

            metrics = score_timeframe(df_tf, config)
            row = {
                "symbol"        : symbol,
                "tf_min"        : tf,
                "lookback_days" : lb_days,
                "candles_in_win": len(df_tf),
                **metrics
            }
            rows.append(row)

        if tf % 10 == 0:
            time.sleep(0.01)

    return pd.DataFrame(rows) if rows else pd.DataFrame()


# ============================================================
# PER-STOCK SUMMARY
# ============================================================

def summarize_stock(df_stock: pd.DataFrame,
                    config) -> Optional[Dict]:
    if df_stock.empty:
        return None

    symbol = df_stock["symbol"].iloc[0]
    valid  = df_stock[df_stock["valid"] == True].copy()

    if valid.empty:
        return None

    # ── Best TF by sweet_score per lookback ───────────────────
    best_per_lb = {}
    for lb in config.LOOKBACK_DAYS:
        sub = valid[valid["lookback_days"] == lb]
        if not sub.empty:
            best_row = sub.loc[sub["sweet_score"].idxmax()]
            best_per_lb[lb] = int(best_row["tf_min"])

    # ── Best TF by cluster_score per lookback ─────────────────
    best_cluster_per_lb = {}
    for lb in config.LOOKBACK_DAYS:
        sub = valid[valid["lookback_days"] == lb]
        if not sub.empty:
            best_row = sub.loc[sub["cluster_score"].idxmax()]
            best_cluster_per_lb[lb] = int(best_row["tf_min"])

    # ── Overall best by avg sweet_score ───────────────────────
    tf_avg = valid.groupby("tf_min").agg(
        avg_score         = ("sweet_score",    "mean"),
        avg_arl           = ("arl",            "mean"),
        avg_consist       = ("consistency",    "mean"),
        avg_runs          = ("total_runs",     "mean"),
        avg_cluster_score = ("cluster_score",  "mean"),
        avg_cluster_rate  = ("cluster_rate",   "mean"),
        avg_cluster_len   = ("avg_cluster_len","mean"),
        avg_max_run       = ("max_run",        "mean"),
        count             = ("sweet_score",    "count")
    ).reset_index()

    tf_avg = tf_avg[tf_avg["count"] >= 3].sort_values(
        "avg_score", ascending=False
    )
    if tf_avg.empty:
        return None

    top  = tf_avg.iloc[0]
    top2 = tf_avg.iloc[1] if len(tf_avg) > 1 else None
    top3 = tf_avg.iloc[2] if len(tf_avg) > 2 else None

    # ── Overall best by avg cluster_score ─────────────────────
    tf_clust = valid.groupby("tf_min").agg(
        avg_cluster_score = ("cluster_score",  "mean"),
        avg_cluster_rate  = ("cluster_rate",   "mean"),
        avg_cluster_len   = ("avg_cluster_len","mean"),
        avg_max_run       = ("max_run",        "mean"),
        count             = ("cluster_score",  "count")
    ).reset_index()

    tf_clust = tf_clust[tf_clust["count"] >= 3].sort_values(
        "avg_cluster_score", ascending=False
    )

    best_cluster_tf       = int(tf_clust.iloc[0]["tf_min"])         if not tf_clust.empty else None
    best_cluster_tf_score = round(tf_clust.iloc[0]["avg_cluster_score"], 4) if not tf_clust.empty else None
    best_cluster_rate     = round(tf_clust.iloc[0]["avg_cluster_rate"],  4) if not tf_clust.empty else None
    best_cluster_len      = round(tf_clust.iloc[0]["avg_cluster_len"],   4) if not tf_clust.empty else None
    best_max_run          = round(tf_clust.iloc[0]["avg_max_run"],       1) if not tf_clust.empty else None

    lb_agreement = sum(
        1 for lb_info in best_per_lb.values()
        if lb_info == int(top["tf_min"])
    )
    cluster_lb_agreement = sum(
        1 for lb_info in best_cluster_per_lb.values()
        if lb_info == best_cluster_tf
    )

    summary = {
        "symbol"               : symbol,
        # Sweet score based
        "best_tf"              : int(top["tf_min"]),
        "best_avg_score"       : round(top["avg_score"],   4),
        "best_avg_arl"         : round(top["avg_arl"],     3),
        "best_consistency"     : round(top["avg_consist"], 3),
        "best_avg_runs"        : round(top["avg_runs"],    1),
        "second_tf"            : int(top2["tf_min"])         if top2 is not None else None,
        "second_score"         : round(top2["avg_score"], 4) if top2 is not None else None,
        "third_tf"             : int(top3["tf_min"])         if top3 is not None else None,
        "third_score"          : round(top3["avg_score"], 4) if top3 is not None else None,
        "lb_agreement"         : lb_agreement,
        # Sweet score per lookback
        "best_tf_30d"          : best_per_lb.get(30),
        "best_tf_90d"          : best_per_lb.get(90),
        "best_tf_180d"         : best_per_lb.get(180),
        "best_tf_365d"         : best_per_lb.get(365),
        "best_tf_730d"         : best_per_lb.get(730),
        # Cluster score based
        "best_cluster_tf"      : best_cluster_tf,
        "best_cluster_score"   : best_cluster_tf_score,
        "best_cluster_rate"    : best_cluster_rate,
        "best_avg_cluster_len" : best_cluster_len,
        "best_max_run"         : best_max_run,
        "cluster_lb_agreement" : cluster_lb_agreement,
        # Cluster per lookback
        "cluster_tf_30d"       : best_cluster_per_lb.get(30),
        "cluster_tf_90d"       : best_cluster_per_lb.get(90),
        "cluster_tf_180d"      : best_cluster_per_lb.get(180),
        "cluster_tf_365d"      : best_cluster_per_lb.get(365),
        "cluster_tf_730d"      : best_cluster_per_lb.get(730),
    }

    return summary


# ============================================================
# FULL ANALYSIS — ALL STOCKS
# ============================================================

def run_analysis(config) -> tuple:
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    max_days      = max(config.LOOKBACK_DAYS)
    all_results   = []
    all_summaries = []
    total         = len(config.WATCHLIST)

    for idx, symbol in enumerate(config.WATCHLIST, 1):
        logger.info(f"")
        logger.info(f"{'='*50}")
        logger.info(f"[{idx}/{total}] Processing {symbol}...")
        logger.info(f"{'='*50}")

        df_1min = fetch_data(symbol, max_days, config)
        if df_1min is None or df_1min.empty:
            logger.error(f"  No data for {symbol} - skipping")
            continue

        logger.info(f"  {len(df_1min)} 1-min bars fetched")

        df_stock = analyze_stock(symbol, df_1min, config)
        if df_stock.empty:
            logger.warning(f"  No valid results for {symbol}")
            continue

        all_results.append(df_stock)

        summary = summarize_stock(df_stock, config)
        if summary:
            all_summaries.append(summary)
            logger.info(
                f"  Sweet TF={summary['best_tf']}min "
                f"score={summary['best_avg_score']} "
                f"| Cluster TF={summary['best_cluster_tf']}min "
                f"rate={summary['best_cluster_rate']} "
                f"len={summary['best_avg_cluster_len']} "
                f"agree={summary['cluster_lb_agreement']}/5"
            )

        _save_incremental(df_stock, all_summaries, config)
        time.sleep(1.0)

    df_full    = pd.concat(all_results, ignore_index=True) if all_results    else pd.DataFrame()
    df_summary = pd.DataFrame(all_summaries)               if all_summaries  else pd.DataFrame()

    return df_full, df_summary


# ============================================================
# INCREMENTAL SAVE
# ============================================================

def _save_incremental(df_stock: pd.DataFrame,
                      summaries: List[Dict],
                      config):
    out_full = os.path.join(config.OUTPUT_DIR, config.OUTPUT_FILE)
    header   = not os.path.exists(out_full)
    df_stock.to_csv(out_full, mode="a", header=header, index=False)

    if summaries:
        out_sum = os.path.join(config.OUTPUT_DIR, config.SUMMARY_FILE)
        pd.DataFrame(summaries).to_csv(out_sum, index=False)

    logger.info(f"  Saved to {out_full}")
