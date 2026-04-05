# ============================================================
# RESAMPLER
# Converts 1-min OHLCV DataFrame to any timeframe
# Handles NSE market hours correctly (9:15 AM start)
# ============================================================

import pandas as pd
import numpy as np


def resample_ohlcv(df_1min: pd.DataFrame,
                   tf_minutes: int) -> pd.DataFrame:
    """
    Resample 1-min OHLCV to tf_minutes timeframe.

    Input df must have columns: datetime, open, high, low, close, volume
    datetime must be timezone-naive IST.

    Returns resampled DataFrame with same columns.
    """
    df = df_1min.copy()
    df = df.set_index("datetime")

    # Filter to NSE market hours only: 9:15 to 15:30
    df = df.between_time("09:15", "15:30")

    # Resample rule
    rule = f"{tf_minutes}min"

    # Anchor to 9:15 AM so TF candles always start at session open
    # Use offset to align: 9:15 = 555 minutes from midnight
    df_tf = df.resample(
        rule,
        offset="555min"    # 9h 15m = 555 min offset from midnight
    ).agg({
        "open"  : "first",
        "high"  : "max",
        "low"   : "min",
        "close" : "last",
        "volume": "sum"
    }).dropna(subset=["open", "close"])

    # Remove zero-volume candles (holidays / pre-market artifacts)
    df_tf = df_tf[df_tf["volume"] > 0]

    df_tf = df_tf.reset_index()
    df_tf = df_tf.rename(columns={"index": "datetime"})

    return df_tf


def slice_lookback(df: pd.DataFrame,
                   lookback_days: int) -> pd.DataFrame:
    """
    Return only the last N calendar days of data.
    """
    if df.empty:
        return df

    cutoff = df["datetime"].max() - pd.Timedelta(days=lookback_days)
    return df[df["datetime"] >= cutoff].reset_index(drop=True)
