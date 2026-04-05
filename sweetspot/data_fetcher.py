# ============================================================
# DATA FETCHER
# Fyers primary → Dhan fallback
# Returns: pandas DataFrame with columns
#          [datetime, open, high, low, close, volume]
# ============================================================

import time
import logging
from datetime import datetime, timedelta
from typing import Optional
import pandas as pd

logger = logging.getLogger(__name__)


# ============================================================
# FYERS FETCHER
# ============================================================

def fetch_fyers(symbol: str, days: int, client_id: str,
                access_token: str) -> Optional[pd.DataFrame]:
    """
    Fetch 1-min OHLCV from Fyers API.
    Loops in 100-day chunks to get full history.
    symbol format: "NSE:COFORGE-EQ"
    """
    try:
        from fyers_apiv3 import fyersModel

        fyers = fyersModel.FyersModel(
            client_id=client_id,
            token=access_token,
            is_async=False,
            log_path=""
        )

        all_candles = []
        end_date   = datetime.now()
        start_date = end_date - timedelta(days=days)

        # Fyers allows max 100 days per request → chunk it
        chunk_days = 100
        current_end = end_date

        while current_end > start_date:
            current_start = max(current_end - timedelta(days=chunk_days),
                                start_date)

            data = {
                "symbol"     : symbol,
                "resolution" : "1",
                "date_format": "1",
                "range_from" : current_start.strftime("%Y-%m-%d"),
                "range_to"   : current_end.strftime("%Y-%m-%d"),
                "cont_flag"  : "1"
            }

            resp = fyers.history(data)

            if resp and resp.get("s") == "ok" and resp.get("candles"):
                all_candles.extend(resp["candles"])
                logger.info(f"  Fyers {symbol}: fetched "
                            f"{len(resp['candles'])} candles "
                            f"({current_start.date()} → {current_end.date()})")
            else:
                logger.warning(f"  Fyers {symbol}: no data for chunk "
                               f"{current_start.date()} → {current_end.date()}")

            current_end = current_start - timedelta(days=1)
            time.sleep(0.3)   # rate limit courtesy

        if not all_candles:
            return None

        df = pd.DataFrame(all_candles,
                          columns=["datetime", "open", "high",
                                   "low", "close", "volume"])
        df["datetime"] = pd.to_datetime(df["datetime"], unit="s")
        df["datetime"] = df["datetime"].dt.tz_localize("UTC").dt.tz_convert(
                         "Asia/Kolkata").dt.tz_localize(None)
        df = df.sort_values("datetime").drop_duplicates("datetime")
        df = df.reset_index(drop=True)

        logger.info(f"  Fyers {symbol}: total {len(df)} 1-min bars")
        return df

    except ImportError:
        logger.error("fyers_apiv3 not installed. pip install fyers-apiv3")
        return None
    except Exception as e:
        logger.error(f"Fyers fetch error for {symbol}: {e}")
        return None


# ============================================================
# DHAN FETCHER (fallback)
# ============================================================

def fetch_dhan(symbol: str, days: int, client_id: str,
               access_token: str) -> Optional[pd.DataFrame]:
    """
    Fetch 1-min OHLCV from Dhan API.
    symbol format: "COFORGE" (plain NSE symbol)
    Dhan allows max 5 days per request for 1-min → chunk it.
    """
    try:
        from dhanhq import dhanhq

        dhan = dhanhq(client_id, access_token)

        # Need security ID for Dhan — resolve from symbol name
        # Common F&O stock security IDs (add more as needed)
        DHAN_SECURITY_IDS = {
            "COFORGE"     : "21028",
            "LTIMINDTREE" : "17818",
            "INFY"        : "1594",
            "TCS"         : "11536",
            "WIPRO"       : "3787",
            "HCLTECH"     : "1333",
            "TECHM"       : "13538",
            "RELIANCE"    : "2885",
            "HDFCBANK"    : "1333",
            "ICICIBANK"   : "4963",
        }

        # Extract plain symbol from "NSE:SYMBOL-EQ" format
        plain = symbol.replace("NSE:", "").replace("-EQ", "")
        sec_id = DHAN_SECURITY_IDS.get(plain)

        if not sec_id:
            logger.error(f"Dhan: no security ID for {plain}. "
                         f"Add it to DHAN_SECURITY_IDS in data_fetcher.py")
            return None

        all_candles = []
        end_date    = datetime.now()
        start_date  = end_date - timedelta(days=days)

        # Dhan 1-min limit: 5 trading days per request
        chunk_days  = 5
        current_end = end_date

        while current_end > start_date:
            current_start = max(current_end - timedelta(days=chunk_days),
                                start_date)

            resp = dhan.intraday_minute_data(
                security_id  = sec_id,
                exchange_segment = dhan.NSE,
                instrument_type  = "EQUITY",
                interval         = 1,
                from_date        = current_start.strftime("%Y-%m-%d"),
                to_date          = current_end.strftime("%Y-%m-%d")
            )

            if resp and resp.get("status") == "success":
                data = resp.get("data", {})
                timestamps = data.get("timestamp", [])
                opens      = data.get("open", [])
                highs      = data.get("high", [])
                lows       = data.get("low", [])
                closes     = data.get("close", [])
                volumes    = data.get("volume", [])

                for i in range(len(timestamps)):
                    all_candles.append([
                        timestamps[i], opens[i], highs[i],
                        lows[i], closes[i], volumes[i]
                    ])

                logger.info(f"  Dhan {symbol}: fetched {len(timestamps)} "
                            f"candles ({current_start.date()} → "
                            f"{current_end.date()})")
            else:
                logger.warning(f"  Dhan {symbol}: no data for chunk")

            current_end = current_start - timedelta(days=1)
            time.sleep(0.5)

        if not all_candles:
            return None

        df = pd.DataFrame(all_candles,
                          columns=["datetime", "open", "high",
                                   "low", "close", "volume"])
        df["datetime"] = pd.to_datetime(df["datetime"], unit="s")
        df = df.sort_values("datetime").drop_duplicates("datetime")
        df = df.reset_index(drop=True)

        logger.info(f"  Dhan {symbol}: total {len(df)} 1-min bars")
        return df

    except ImportError:
        logger.error("dhanhq not installed. pip install dhanhq")
        return None
    except Exception as e:
        logger.error(f"Dhan fetch error for {symbol}: {e}")
        return None


# ============================================================
# MAIN FETCH — Fyers → Dhan fallback
# ============================================================

def fetch_data(symbol: str, days: int, config) -> Optional[pd.DataFrame]:
    """
    Fetch 1-min data for symbol.
    Tries Fyers first, falls back to Dhan if Fyers fails.
    """
    df = None

    # --- Try Fyers ---
    if config.FYERS_ACCESS_TOKEN:
        logger.info(f"Fetching {symbol} from Fyers...")
        df = fetch_fyers(symbol, days,
                         config.FYERS_CLIENT_ID,
                         config.FYERS_ACCESS_TOKEN)
        if df is not None and len(df) > 100:
            return df
        logger.warning(f"Fyers failed for {symbol} → trying Dhan...")

    # --- Try Dhan fallback ---
    if config.DHAN_ACCESS_TOKEN:
        logger.info(f"Fetching {symbol} from Dhan...")
        df = fetch_dhan(symbol, days,
                        config.DHAN_CLIENT_ID,
                        config.DHAN_ACCESS_TOKEN)
        if df is not None and len(df) > 100:
            return df

    logger.error(f"Both APIs failed for {symbol}")
    return None
