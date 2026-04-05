# ============================================================
# SESSION ANALYZER
# Detects intraday session behavior for each stock
#
# Sessions:
#   MORNING   : 09:15 - 09:45  (opening momentum)
#   MID_MORN  : 10:15 - 10:45  (direction change zone)
#   AFTERNOON : 12:15 - 13:45  (midday trend)
#   CLOSING   : 14:30 - 15:05  (closing momentum / reversal)
#
# For each session per day:
#   - direction  : UP / DOWN / FLAT
#   - strength   : % move in session
#   - vs_prev    : CONTINUES / REVERSES vs prior session
#
# Outputs per stock:
#   - which sessions trend consistently
#   - which sessions reverse consistently
#   - session correlation matrix
#   - best trading session for this stock
# ============================================================

import numpy as np
import pandas as pd
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

# ── Session Definitions ────────────────────────────────────────
SESSIONS = {
    "MORNING"   : ("09:15", "09:45"),
    "MID_MORN"  : ("10:15", "10:45"),
    "AFTERNOON" : ("12:15", "13:45"),
    "CLOSING"   : ("14:30", "15:05"),
}

# Minimum % move to call a session directional (not flat)
MIN_MOVE_PCT = 0.10   # 0.10%


# ============================================================
# SESSION OHLC EXTRACTION
# ============================================================

def extract_session_ohlc(df_1min: pd.DataFrame) -> pd.DataFrame:
    """
    From 1-min data extract OHLC for each session per trading day.
    Returns DataFrame with columns:
      date, session, open, high, low, close, move_pct, direction
    """
    df = df_1min.copy()
    df["date"] = df["datetime"].dt.date
    df["time"] = df["datetime"].dt.strftime("%H:%M")

    rows = []

    for date, day_df in df.groupby("date"):
        for sess_name, (start, end) in SESSIONS.items():
            mask = (day_df["time"] >= start) & (day_df["time"] <= end)
            sess = day_df[mask]

            if len(sess) < 2:
                continue

            o = float(sess["open"].iloc[0])
            h = float(sess["high"].max())
            l = float(sess["low"].min())
            c = float(sess["close"].iloc[-1])

            if o == 0:
                continue

            move_pct = (c - o) / o * 100

            if move_pct > MIN_MOVE_PCT:
                direction = "UP"
            elif move_pct < -MIN_MOVE_PCT:
                direction = "DOWN"
            else:
                direction = "FLAT"

            rows.append({
                "date"     : date,
                "session"  : sess_name,
                "open"     : o,
                "high"     : h,
                "low"      : l,
                "close"    : c,
                "move_pct" : round(move_pct, 4),
                "direction": direction,
                "candles"  : len(sess),
            })

    if not rows:
        return pd.DataFrame()

    result = pd.DataFrame(rows)
    result = result.sort_values(["date", "session"]).reset_index(drop=True)
    return result


# ============================================================
# SESSION BEHAVIOR STATS
# ============================================================

def calc_session_stats(sess_df: pd.DataFrame) -> Dict:
    """
    For each session calculate:
      - trend_rate   : % of days that session moves UP or DOWN (not flat)
      - up_rate      : % of days session goes UP
      - down_rate    : % of days session goes DOWN
      - avg_move_pct : average absolute % move
      - consistency  : how consistently same direction (max of up/down rate)
    """
    stats = {}

    for sess in SESSIONS.keys():
        sub = sess_df[sess_df["session"] == sess]
        if len(sub) < 10:
            stats[sess] = None
            continue

        total     = len(sub)
        up_days   = (sub["direction"] == "UP").sum()
        down_days = (sub["direction"] == "DOWN").sum()
        flat_days = (sub["direction"] == "FLAT").sum()

        up_rate    = up_days   / total
        down_rate  = down_days / total
        flat_rate  = flat_days / total
        trend_rate = 1 - flat_rate

        avg_move    = sub["move_pct"].abs().mean()
        consistency = max(up_rate, down_rate)  # how one-sided is it

        # Dominant direction
        if up_rate > down_rate and up_rate > 0.45:
            dominant = "UP"
        elif down_rate > up_rate and down_rate > 0.45:
            dominant = "DOWN"
        else:
            dominant = "MIXED"

        stats[sess] = {
            "total_days"  : total,
            "up_days"     : int(up_days),
            "down_days"   : int(down_days),
            "flat_days"   : int(flat_days),
            "up_rate"     : round(up_rate,    3),
            "down_rate"   : round(down_rate,  3),
            "flat_rate"   : round(flat_rate,  3),
            "trend_rate"  : round(trend_rate, 3),
            "avg_move_pct": round(avg_move,   3),
            "consistency" : round(consistency, 3),
            "dominant"    : dominant,
        }

    return stats


# ============================================================
# SESSION RELATIONSHIP — CONTINUES vs REVERSES
# ============================================================

def calc_session_transitions(sess_df: pd.DataFrame) -> Dict:
    """
    For each pair of consecutive sessions, calculate:
      - continues_rate : % of days next session continues same direction
      - reverses_rate  : % of days next session reverses direction
      - behavior       : CONTINUES / REVERSES / RANDOM
    """
    session_order = ["MORNING", "MID_MORN", "AFTERNOON", "CLOSING"]
    transitions   = {}

    pivot = sess_df.pivot(index="date", columns="session",
                          values="direction")

    for i in range(len(session_order) - 1):
        s1 = session_order[i]
        s2 = session_order[i + 1]

        if s1 not in pivot.columns or s2 not in pivot.columns:
            continue

        pair = pivot[[s1, s2]].dropna()
        pair = pair[
            (pair[s1] != "FLAT") & (pair[s2] != "FLAT")
        ]

        if len(pair) < 10:
            continue

        total      = len(pair)
        continues  = (pair[s1] == pair[s2]).sum()
        reverses   = (pair[s1] != pair[s2]).sum()

        cont_rate = continues / total
        rev_rate  = reverses  / total

        if cont_rate >= 0.55:
            behavior = "CONTINUES"
        elif rev_rate >= 0.55:
            behavior = "REVERSES"
        else:
            behavior = "RANDOM"

        key = f"{s1}_to_{s2}"
        transitions[key] = {
            "total"          : total,
            "continues"      : int(continues),
            "reverses"       : int(reverses),
            "continues_rate" : round(cont_rate, 3),
            "reverses_rate"  : round(rev_rate,  3),
            "behavior"       : behavior,
        }

    return transitions


# ============================================================
# CLOSING SESSION SPECIAL ANALYSIS
# ============================================================

def calc_closing_behavior(sess_df: pd.DataFrame) -> Dict:
    """
    Closing session (14:30-15:05) specific analysis:
    - Does it reverse prior trend?
    - Is it a momentum continuation?
    - Avg move size (larger = more volatile close)
    """
    closing = sess_df[sess_df["session"] == "CLOSING"]
    aftnoon = sess_df[sess_df["session"] == "AFTERNOON"]

    if len(closing) < 10:
        return {"valid": False}

    pivot = sess_df.pivot(index="date", columns="session",
                          values="direction")

    result = {"valid": True}

    # Closing vs afternoon
    if "AFTERNOON" in pivot.columns and "CLOSING" in pivot.columns:
        pair = pivot[["AFTERNOON", "CLOSING"]].dropna()
        pair = pair[
            (pair["AFTERNOON"] != "FLAT") &
            (pair["CLOSING"]   != "FLAT")
        ]
        if len(pair) >= 10:
            rev = (pair["AFTERNOON"] != pair["CLOSING"]).sum() / len(pair)
            result["reverses_afternoon"] = round(rev, 3)
            result["continues_afternoon"]= round(1-rev, 3)

    # Closing move size
    result["avg_close_move"] = round(closing["move_pct"].abs().mean(), 3)
    result["max_close_move"] = round(closing["move_pct"].abs().max(), 3)

    # % of big moves in closing (>0.3%)
    big = (closing["move_pct"].abs() > 0.3).sum() / len(closing)
    result["big_move_rate"] = round(big, 3)

    return result


# ============================================================
# FULL SESSION PROFILE — MAIN FUNCTION
# ============================================================

def build_session_profile(symbol: str,
                           df_1min: pd.DataFrame,
                           lookback_days: int = 365) -> Dict:
    """
    Build complete session behavior profile for one stock.
    Uses last lookback_days of 1-min data.

    Returns dict with:
      session_stats    — per session statistics
      transitions      — session-to-session behavior
      closing_behavior — closing session specifics
      profile          — human-readable summary
      session_score    — overall tradability score per session
    """
    # Slice to lookback
    cutoff = df_1min["datetime"].max() - pd.Timedelta(days=lookback_days)
    df     = df_1min[df_1min["datetime"] >= cutoff].copy()

    if len(df) < 375 * 20:  # need at least 20 trading days
        return {"valid": False, "symbol": symbol}

    # Extract session OHLC
    sess_df = extract_session_ohlc(df)
    if sess_df.empty:
        return {"valid": False, "symbol": symbol}

    # Calculate all stats
    sess_stats   = calc_session_stats(sess_df)
    transitions  = calc_session_transitions(sess_df)
    closing_beh  = calc_closing_behavior(sess_df)

    # ── Session Score ──────────────────────────────────────────
    # Higher = more tradeable (consistent direction + big moves)
    session_scores = {}
    for sess, stats in sess_stats.items():
        if stats is None:
            session_scores[sess] = 0.0
            continue
        # Combine consistency + avg move size
        score = stats["consistency"] * (1 + stats["avg_move_pct"] / 0.5)
        session_scores[sess] = round(score, 4)

    # ── Human Profile ─────────────────────────────────────────
    profile_lines = []

    for sess, stats in sess_stats.items():
        if stats is None:
            continue
        dom  = stats["dominant"]
        cons = stats["consistency"]
        move = stats["avg_move_pct"]
        line = (f"  {sess:<12}: {dom:<6} "
                f"({cons*100:.0f}% consistent, "
                f"avg move {move:.2f}%)")
        profile_lines.append(line)

    trans_lines = []
    for key, tr in transitions.items():
        s1, s2 = key.replace("_to_", " -> ").split(" -> ")
        beh    = tr["behavior"]
        rate   = tr["continues_rate"] if beh == "CONTINUES" else tr["reverses_rate"]
        trans_lines.append(
            f"  {s1:<12} -> {s2:<12}: {beh} ({rate*100:.0f}%)"
        )

    return {
        "valid"          : True,
        "symbol"         : symbol,
        "lookback_days"  : lookback_days,
        "trading_days"   : sess_df["date"].nunique(),
        "session_stats"  : sess_stats,
        "transitions"    : transitions,
        "closing_behavior": closing_beh,
        "session_scores" : session_scores,
        "best_session"   : max(session_scores, key=session_scores.get),
        "profile_lines"  : profile_lines,
        "trans_lines"    : trans_lines,
    }


# ============================================================
# BATCH — ALL STOCKS
# ============================================================

def analyze_sessions_batch(symbols_data: Dict[str, pd.DataFrame],
                            lookback_days: int = 365,
                            output_path: str = None) -> pd.DataFrame:
    """
    Run session analysis for multiple stocks.
    symbols_data: dict of {symbol: df_1min}
    Returns summary DataFrame sorted by morning consistency.
    """
    rows = []

    for symbol, df_1min in symbols_data.items():
        logger.info(f"  Session analysis: {symbol}")
        profile = build_session_profile(symbol, df_1min, lookback_days)

        if not profile["valid"]:
            continue

        row = {"symbol": symbol, "trading_days": profile["trading_days"]}

        # Flatten session stats
        for sess, stats in profile["session_stats"].items():
            if stats is None:
                continue
            pfx = sess.lower()[:4]
            row[f"{pfx}_dominant"]   = stats["dominant"]
            row[f"{pfx}_up_rate"]    = stats["up_rate"]
            row[f"{pfx}_down_rate"]  = stats["down_rate"]
            row[f"{pfx}_consistency"]= stats["consistency"]
            row[f"{pfx}_avg_move"]   = stats["avg_move_pct"]
            row[f"{pfx}_score"]      = profile["session_scores"][sess]

        # Flatten transitions
        for key, tr in profile["transitions"].items():
            row[f"trans_{key}"] = tr["behavior"]
            row[f"trans_{key}_rate"] = max(
                tr["continues_rate"], tr["reverses_rate"]
            )

        # Closing specifics
        cb = profile["closing_behavior"]
        if cb.get("valid"):
            row["close_avg_move"]      = cb.get("avg_close_move")
            row["close_big_move_rate"] = cb.get("big_move_rate")
            row["close_rev_afternoon"] = cb.get("reverses_afternoon")

        row["best_session"] = profile["best_session"]
        rows.append(row)

    if not rows:
        return pd.DataFrame()

    df_out = pd.DataFrame(rows)

    if output_path:
        df_out.to_csv(output_path, index=False)
        logger.info(f"Session results saved to {output_path}")

    return df_out
