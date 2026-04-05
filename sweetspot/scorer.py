# ============================================================
# SCORER
# Calculates sweet spot score for a given TF DataFrame
#
# Metrics:
#   ARL         — avg consecutive same-color candle run length
#   Consistency — inverse of coefficient of variation of runs
#   BodyStrength— avg body/range ratio during runs (candle quality)
#   Symmetry    — balance between green and red run lengths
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

    Returns:
        green_runs  — list of green run lengths
        red_runs    — list of red run lengths
        all_runs    — combined list
    """
    if df.empty or len(df) < 3:
        return [], [], []

    closes = df["close"].values
    opens  = df["open"].values
    highs  = df["high"].values
    lows   = df["low"].values

    # Candle color: 1=green, -1=red, 0=doji
    body   = closes - opens
    rng    = highs - lows
    rng    = np.where(rng == 0, 0.0001, rng)
    bratio = np.abs(body) / rng

    color  = np.where(closes > opens,  1,
             np.where(closes < opens, -1, 0))

    # Apply body ratio filter — treat weak candles as doji (0)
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

        # Count run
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
# BODY STRENGTH DURING RUNS
# ============================================================

def avg_body_strength(df: pd.DataFrame,
                      min_body_ratio: float = 0.0) -> float:
    """
    Average body/range ratio across all candles.
    High value = strong directional candles.
    """
    if df.empty:
        return 0.0

    body  = (df["close"] - df["open"]).abs()
    rng   = (df["high"]  - df["low"]).clip(lower=0.0001)
    ratio = (body / rng)

    # Only consider meaningful candles
    ratio = ratio[ratio >= min_body_ratio]

    return float(ratio.mean()) if len(ratio) > 0 else 0.0


# ============================================================
# SYMMETRY SCORE
# ============================================================

def symmetry_score(green_runs: List, red_runs: List) -> float:
    """
    How balanced are green and red runs.
    1.0 = perfectly balanced, 0.0 = completely one-sided.
    """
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
    Returns dict with all metrics and final score.
    """
    result = {
        "total_runs"    : 0,
        "green_runs"    : 0,
        "red_runs"      : 0,
        "arl"           : 0.0,
        "arl_green"     : 0.0,
        "arl_red"       : 0.0,
        "std_dev"       : 0.0,
        "cv"            : 0.0,
        "consistency"   : 0.0,
        "body_strength" : 0.0,
        "symmetry"      : 0.0,
        "sweet_score"   : 0.0,
        "valid"         : False
    }

    if df_tf is None or len(df_tf) < 10:
        return result

    green_runs, red_runs, all_runs = detect_runs(
        df_tf, config.MIN_BODY_RATIO
    )

    if len(all_runs) < config.MIN_RUNS:
        return result

    # --- ARL ---
    arl       = float(np.mean(all_runs))
    arl_green = float(np.mean(green_runs)) if green_runs else 0.0
    arl_red   = float(np.mean(red_runs))   if red_runs   else 0.0
    std_dev   = float(np.std(all_runs))
    cv        = std_dev / max(arl, 0.0001)

    # Consistency = inverse of CV (lower spread = higher consistency)
    consistency = 1.0 / max(cv, 0.0001)

    # --- Body Strength ---
    body_str = avg_body_strength(df_tf, config.MIN_BODY_RATIO)

    # --- Symmetry ---
    sym = symmetry_score(green_runs, red_runs)

    # --- Composite Score ---
    # Normalize each component to roughly [0, 1] range
    # then apply weights

    score = 1.0

    # ARL component (base: runs of 1.5 = bad, 3.0 = good)
    arl_norm  = min(arl / 3.0, 2.0)
    score    *= (arl_norm ** config.WEIGHT_ARL)

    # Consistency component
    consist_norm = min(consistency / 2.0, 2.0)
    score       *= (consist_norm ** config.WEIGHT_CONSISTENCY)

    # Body strength (0.3 = weak, 0.7 = strong)
    if config.WEIGHT_BODY > 0:
        body_norm  = min(body_str / 0.5, 2.0)
        score     *= (body_norm ** config.WEIGHT_BODY)

    # Symmetry (0=one-sided, 1=balanced)
    if config.WEIGHT_SYMMETRY > 0:
        sym_norm  = max(sym, 0.01)
        score    *= (sym_norm ** config.WEIGHT_SYMMETRY)

    result.update({
        "total_runs"    : len(all_runs),
        "green_runs"    : len(green_runs),
        "red_runs"      : len(red_runs),
        "arl"           : round(arl,        4),
        "arl_green"     : round(arl_green,  4),
        "arl_red"       : round(arl_red,    4),
        "std_dev"       : round(std_dev,    4),
        "cv"            : round(cv,         4),
        "consistency"   : round(consistency,4),
        "body_strength" : round(body_str,   4),
        "symmetry"      : round(sym,        4),
        "sweet_score"   : round(score,      6),
        "valid"         : True
    })

    return result
