# ============================================================
# SCORER
# Calculates sweet spot score for a given TF DataFrame
#
# Metrics:
#   ARL            — avg consecutive same-color candle run length
#   Consistency    — inverse of coefficient of variation of runs
#   BodyStrength   — avg body/range ratio (candle quality)
#   Symmetry       — balance between green and red run lengths
#
# Cluster Metrics (NEW):
#   cluster_count  — number of runs with 3+ same-color candles
#   cluster_rate   — % of all runs that are 3+ candles
#   avg_cluster_len— avg length of runs that are 3+ candles only
#   max_run        — longest consecutive same-color run seen
#   cluster_score  — composite cluster quality (main ranking metric)
#
# Final Score = weighted product of all active metrics
# ============================================================

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple


# ============================================================
# RUN DETECTION
# ============================================================

def detect_runs(df: pd.DataFrame,
                min_body_ratio: float = 0.0) -> Tuple[List, List, List]:
    """
    Detect consecutive same-color candle runs.
    Returns: green_runs, red_runs, all_runs (lists of run lengths)
    """
    if df.empty or len(df) < 3:
        return [], [], []

    closes = df["close"].values
    opens  = df["open"].values
    highs  = df["high"].values
    lows   = df["low"].values

    body   = closes - opens
    rng    = highs - lows
    rng    = np.where(rng == 0, 0.0001, rng)
    bratio = np.abs(body) / rng

    color = np.where(closes > opens,  1,
            np.where(closes < opens, -1, 0))

    if min_body_ratio > 0:
        color = np.where(bratio < min_body_ratio, 0, color)

    green_runs = []
    red_runs   = []
    all_runs   = []

    i = 0
    n = len(color)

    while i < n:
        if color[i] == 0:
            i += 1
            continue

        current_color = color[i]
        run_len = 1
        j = i + 1

        while j < n and color[j] == current_color:
            run_len += 1
            j += 1

        if current_color == 1:
            green_runs.append(run_len)
        else:
            red_runs.append(run_len)

        all_runs.append(run_len)
        i = j

    return green_runs, red_runs, all_runs


# ============================================================
# CLUSTER METRICS
# ============================================================

def calc_cluster_metrics(all_runs: List,
                         green_runs: List,
                         red_runs: List,
                         min_cluster: int = 3) -> Dict:
    """
    Calculate cluster-specific metrics.

    A 'cluster' = a run of min_cluster or more consecutive
    same-color candles. Default min_cluster = 3.

    Returns dict with:
        cluster_count     — total number of clusters (runs >= min_cluster)
        cluster_rate      — clusters / total_runs (0 to 1)
        avg_cluster_len   — mean length of cluster runs only
        max_run           — longest single run seen
        cluster_score     — composite 0-1 score for cluster quality
        green_cluster_cnt — clusters in green runs only
        red_cluster_cnt   — clusters in red runs only
        cluster_symmetry  — balance between green/red clusters (1=balanced)
    """
    empty = {
        "cluster_count"    : 0,
        "cluster_rate"     : 0.0,
        "avg_cluster_len"  : 0.0,
        "max_run"          : 0,
        "cluster_score"    : 0.0,
        "green_cluster_cnt": 0,
        "red_cluster_cnt"  : 0,
        "cluster_symmetry" : 0.0,
    }

    if not all_runs:
        return empty

    total_runs = len(all_runs)
    max_run    = int(max(all_runs))

    # Filter to clusters only (runs >= min_cluster)
    clusters       = [r for r in all_runs   if r >= min_cluster]
    green_clusters = [r for r in green_runs if r >= min_cluster]
    red_clusters   = [r for r in red_runs   if r >= min_cluster]

    cluster_count = len(clusters)

    if cluster_count == 0:
        return {**empty, "max_run": max_run}

    cluster_rate    = cluster_count / total_runs
    avg_cluster_len = float(np.mean(clusters))

    # Cluster symmetry — balance between green and red clusters
    gc = len(green_clusters)
    rc = len(red_clusters)
    if gc + rc > 0:
        sym = 1.0 - abs(gc - rc) / (gc + rc)
    else:
        sym = 0.0

    # ── Cluster Score ──────────────────────────────────────────
    # Combines three things:
    #   1. How often clusters appear (cluster_rate)
    #   2. How long clusters are when they do appear (avg_cluster_len)
    #   3. Balance between bull/bear clusters (symmetry)
    #
    # Normalized so:
    #   cluster_rate   : 0.25 → good, 0.40+ → excellent
    #   avg_cluster_len: 3.5  → good, 5.0+  → excellent
    #   symmetry       : 0.8+ → good
    #
    rate_norm   = min(cluster_rate    / 0.30, 2.0)   # 30% rate = benchmark
    len_norm    = min(avg_cluster_len / 4.0,  2.0)   # 4 candle avg = benchmark
    sym_norm    = max(sym, 0.01)

    cluster_score = rate_norm * len_norm * sym_norm
    cluster_score = round(min(cluster_score, 4.0), 6)  # cap at 4.0

    return {
        "cluster_count"    : cluster_count,
        "cluster_rate"     : round(cluster_rate,    4),
        "avg_cluster_len"  : round(avg_cluster_len, 4),
        "max_run"          : max_run,
        "cluster_score"    : cluster_score,
        "green_cluster_cnt": gc,
        "red_cluster_cnt"  : rc,
        "cluster_symmetry" : round(sym, 4),
    }


# ============================================================
# BODY STRENGTH
# ============================================================

def avg_body_strength(df: pd.DataFrame,
                      min_body_ratio: float = 0.0) -> float:
    if df.empty:
        return 0.0
    body  = (df["close"] - df["open"]).abs()
    rng   = (df["high"]  - df["low"]).clip(lower=0.0001)
    ratio = body / rng
    ratio = ratio[ratio >= min_body_ratio]
    return float(ratio.mean()) if len(ratio) > 0 else 0.0


# ============================================================
# SYMMETRY SCORE
# ============================================================

def symmetry_score(green_runs: List, red_runs: List) -> float:
    if not green_runs or not red_runs:
        return 0.0
    mean_green = np.mean(green_runs)
    mean_red   = np.mean(red_runs)
    combined   = (mean_green + mean_red) / 2
    if combined == 0:
        return 0.0
    imbalance = abs(mean_green - mean_red) / combined
    return float(max(0.0, 1.0 - imbalance))


# ============================================================
# MAIN SCORER
# ============================================================

def score_timeframe(df_tf: pd.DataFrame,
                    config) -> Dict:
    """
    Score a resampled TF DataFrame.
    Returns dict with all metrics including cluster metrics.
    """
    result = {
        # Base metrics
        "total_runs"       : 0,
        "green_runs"       : 0,
        "red_runs"         : 0,
        "arl"              : 0.0,
        "arl_green"        : 0.0,
        "arl_red"          : 0.0,
        "std_dev"          : 0.0,
        "cv"               : 0.0,
        "consistency"      : 0.0,
        "body_strength"    : 0.0,
        "symmetry"         : 0.0,
        "sweet_score"      : 0.0,
        # Cluster metrics
        "cluster_count"    : 0,
        "cluster_rate"     : 0.0,
        "avg_cluster_len"  : 0.0,
        "max_run"          : 0,
        "cluster_score"    : 0.0,
        "green_cluster_cnt": 0,
        "red_cluster_cnt"  : 0,
        "cluster_symmetry" : 0.0,
        "valid"            : False
    }

    if df_tf is None or len(df_tf) < 10:
        return result

    green_runs, red_runs, all_runs = detect_runs(
        df_tf, config.MIN_BODY_RATIO
    )

    if len(all_runs) < config.MIN_RUNS:
        return result

    # ── Base Metrics ──────────────────────────────────────────
    arl       = float(np.mean(all_runs))
    arl_green = float(np.mean(green_runs)) if green_runs else 0.0
    arl_red   = float(np.mean(red_runs))   if red_runs   else 0.0
    std_dev   = float(np.std(all_runs))
    cv        = std_dev / max(arl, 0.0001)
    consistency = 1.0 / max(cv, 0.0001)
    body_str    = avg_body_strength(df_tf, config.MIN_BODY_RATIO)
    sym         = symmetry_score(green_runs, red_runs)

    # ── Cluster Metrics ───────────────────────────────────────
    clust = calc_cluster_metrics(all_runs, green_runs, red_runs,
                                 min_cluster=3)

    # ── Composite Sweet Score ─────────────────────────────────
    score = 1.0

    arl_norm     = min(arl / 3.0, 2.0)
    consist_norm = min(consistency / 2.0, 2.0)
    score       *= (arl_norm     ** config.WEIGHT_ARL)
    score       *= (consist_norm ** config.WEIGHT_CONSISTENCY)

    if config.WEIGHT_BODY > 0:
        body_norm = min(body_str / 0.5, 2.0)
        score    *= (body_norm ** config.WEIGHT_BODY)

    if config.WEIGHT_SYMMETRY > 0:
        sym_norm = max(sym, 0.01)
        score   *= (sym_norm ** config.WEIGHT_SYMMETRY)

    result.update({
        "total_runs"       : len(all_runs),
        "green_runs"       : len(green_runs),
        "red_runs"         : len(red_runs),
        "arl"              : round(arl,          4),
        "arl_green"        : round(arl_green,    4),
        "arl_red"          : round(arl_red,      4),
        "std_dev"          : round(std_dev,      4),
        "cv"               : round(cv,           4),
        "consistency"      : round(consistency,  4),
        "body_strength"    : round(body_str,     4),
        "symmetry"         : round(sym,          4),
        "sweet_score"      : round(score,        6),
        "cluster_count"    : clust["cluster_count"],
        "cluster_rate"     : clust["cluster_rate"],
        "avg_cluster_len"  : clust["avg_cluster_len"],
        "max_run"          : clust["max_run"],
        "cluster_score"    : clust["cluster_score"],
        "green_cluster_cnt": clust["green_cluster_cnt"],
        "red_cluster_cnt"  : clust["red_cluster_cnt"],
        "cluster_symmetry" : clust["cluster_symmetry"],
        "valid"            : True
    })

    return result
