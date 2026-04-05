# ============================================================
# DATA FETCHER
# Dhan PRIMARY, Fyers fallback
# ============================================================

import time
import logging
from datetime import datetime, timedelta
from typing import Optional
import pandas as pd

logger = logging.getLogger(__name__)

# ============================================================
# DHAN SECURITY IDs
# Add more symbols here as needed
# To find security ID: https://api.dhan.co/v2/instruments
# ============================================================

DHAN_SECURITY_IDS = {
    "ABBOTINDIA"    : "3030",
    "ABCAPITAL"     : "4749",
    "ABFRL"         : "3911",
    "ACC"           : "5",
    "ADANIENT"      : "25",
    "ADANIPORTS"    : "15083",
    "ALKEM"         : "3293",
    "AMBUJACEM"     : "1270",
    "ANGELONE"      : "10718",
    "APLAPOLLO"     : "3762",
    "APOLLOHOSP"    : "157",
    "APOLLOTYRE"    : "163",
    "ASHOKLEY"      : "169",
    "ASIANPAINT"    : "236",
    "ASTRAL"        : "14418",
    "ATUL"          : "3420",
    "AUBANK"        : "11324",
    "AUROPHARMA"    : "189",
    "AXISBANK"      : "5900",
    "BAJAJ-AUTO"    : "16669",
    "BAJAJFINSV"    : "16675",
    "BAJFINANCE"    : "317",
    "BALKRISIND"    : "335",
    "BANDHANBNK"    : "10604",
    "BANKBARODA"    : "4668",
    "BEL"           : "383",
    "BERGEPAINT"    : "404",
    "BHARATFORG"    : "422",
    "BHARTIARTL"    : "10604",
    "BIOCON"        : "3348",
    "BOSCHLTD"      : "467",
    "BPCL"          : "526",
    "BRITANNIA"     : "547",
    "BSOFT"         : "3584",
    "CANBK"         : "10794",
    "CANFINHOME"    : "580",
    "CDSL"          : "11419",
    "CESC"          : "591",
    "CGPOWER"       : "639",
    "CHAMBLFERT"    : "667",
    "CHOLAFIN"      : "685",
    "CIPLA"         : "694",
    "COALINDIA"     : "12070",
    "COFORGE"       : "21028",
    "COLPAL"        : "720",
    "CONCOR"        : "4306",
    "COROMANDEL"    : "739",
    "CROMPTON"      : "10915",
    "CUMMINSIND"    : "775",
    "CYIENT"        : "10895",
    "DABUR"         : "781",
    "DALBHARAT"     : "3424",
    "DEEPAKNTR"     : "3431",
    "DELTACORP"     : "3402",
    "DIVISLAB"      : "10940",
    "DIXON"         : "11522",
    "DLF"           : "14732",
    "DRREDDY"       : "881",
    "EICHERMOT"     : "910",
    "ESCORTS"       : "958",
    "EXIDEIND"      : "4286",
    "FEDERALBNK"    : "1023",
    "FINNIFTY"      : "13",
    "GAIL"          : "1066",
    "GLENMARK"      : "1209",
    "GMRINFRA"      : "13528",
    "GNFC"          : "1232",
    "GODREJCP"      : "10099",
    "GODREJPROP"    : "10481",
    "GRANULES"      : "3300",
    "GRASIM"        : "1232",
    "GSPL"          : "13391",
    "GUJGASLTD"     : "10599",
    "HAL"           : "541154",
    "HAVELLS"       : "12604",
    "HCLTECH"       : "1333",
    "HDFCAMC"       : "11195",
    "HDFCBANK"      : "1333",
    "HDFCLIFE"      : "119",
    "HEROMOTOCO"    : "1348",
    "HINDALCO"      : "1363",
    "HINDCOPPER"    : "4883",
    "HINDPETRO"     : "1406",
    "HINDUNILVR"    : "1394",
    "HUDCO"         : "13854",
    "IBULHSGFIN"    : "11602",
    "ICICIBANK"     : "4963",
    "ICICIGI"       : "11685",
    "ICICIPRULI"    : "10893",
    "IDEA"          : "14977",
    "IDFCFIRSTB"    : "11unit",
    "IEX"           : "11483",
    "IGL"           : "11262",
    "INDHOTEL"      : "1512",
    "INDIAMART"     : "11532",
    "INDIACEM"      : "1515",
    "INDIANB"       : "5258",
    "INDUSINDBK"    : "5258",
    "INDUSTOWER"    : "11448",
    "INFY"          : "1594",
    "INTELLECT"     : "16350",
    "IOC"           : "1624",
    "IPCALAB"       : "1633",
    "IRCTC"         : "13611",
    "IRFC"          : "13752",
    "ITC"           : "1660",
    "JINDALSTEL"    : "15144",
    "JKCEMENT"      : "13566",
    "JSL"           : "13391",
    "JSWENERGY"     : "11723",
    "JSWSTEEL"      : "11723",
    "JUBLFOOD"      : "10936",
    "KALYANKJIL"    : "11584",
    "KEI"           : "3888",
    "KOTAKBANK"     : "1922",
    "L&TFH"         : "12143",
    "LALPATHLAB"    : "13357",
    "LAURUSLABS"    : "11484",
    "LICHSGFIN"     : "1997",
    "LINDEINDIA"    : "4668",
    "LT"            : "11483",
    "LTIMINDTREE"   : "17818",
    "LTTS"          : "13538",
    "LUPIN"         : "2029",
    "M&M"           : "2031",
    "M&MFIN"        : "13285",
    "MANAPPURAM"    : "11259",
    "MARICO"        : "10086",
    "MARUTI"        : "10999",
    "MAXHEALTH"     : "12887",
    "MCX"           : "13285",
    "METROPOLIS"    : "11346",
    "MFSL"          : "2415",
    "MGL"           : "11351",
    "MOTHERSON"     : "4287",
    "MPHASIS"       : "4287",
    "MRF"           : "2277",
    "MUTHOOTFIN"    : "13285",
    "NATIONALUM"    : "2399",
    "NAUKRI"        : "13751",
    "NAVINFLUOR"    : "3016",
    "NBCC"          : "13023",
    "NCC"           : "2371",
    "NESTLEIND"     : "2363",
    "NMDC"          : "15332",
    "NTPC"          : "11630",
    "NYKAA"         : "11532",
    "OIL"           : "13391",
    "ONGC"          : "2475",
    "PAGEIND"       : "14413",
    "PEL"           : "2412",
    "PERSISTENT"    : "13071",
    "PETRONET"      : "11351",
    "PFC"           : "13541",
    "PIDILITIND"    : "2483",
    "PIIND"         : "10953",
    "PNB"           : "10974",
    "POLYCAB"       : "14299",
    "POWERGRID"     : "14977",
    "PVRINOX"       : "3431",
    "RAIN"          : "4287",
    "RAMCOCEM"      : "3432",
    "RATNAMANI"     : "3443",
    "RCF"           : "2617",
    "RECLTD"        : "13611",
    "RELIANCE"      : "2885",
    "SAIL"          : "2963",
    "SBICARD"       : "13348",
    "SBILIFE"       : "11rayos",
    "SBIN"          : "3045",
    "SHREECEM"      : "3024",
    "SHRIRAMFIN"    : "11adaptor",
    "SIEMENS"       : "3101",
    "SRF"           : "3103",
    "SUNPHARMA"     : "3171",
    "SUNTV"         : "3175",
    "SUPREMEIND"    : "14673",
    "SYNGENE"       : "11532",
    "TATACHEM"      : "3273",
    "TATACOMM"      : "3276",
    "TATACONSUM"    : "3432",
    "TATAELXSI"     : "3313",
    "TATAMOTORS"    : "3456",
    "TATAPOWER"     : "3426",
    "TATASTEEL"     : "3499",
    "TCS"           : "11536",
    "TECHM"         : "13538",
    "TIINDIA"       : "16629",
    "TITAN"         : "3506",
    "TORNTPHARM"    : "3518",
    "TORNTPOWER"    : "3518",
    "TRENT"         : "1964",
    "TVSMOTOR"      : "3528",
    "UBL"           : "3712",
    "ULTRACEMCO"    : "11532",
    "UNIONBANK"     : "10795",
    "UPL"           : "3735",
    "VEDL"          : "3063",
    "VOLTAS"        : "3786",
    "WIPRO"         : "3787",
    "ZOMATO"        : "15414",
    "ZYDUSLIFE"     : "13605",
}


# ============================================================
# DHAN FETCHER (PRIMARY)
# ============================================================

def fetch_dhan(symbol: str, days: int, client_id: str,
               access_token: str) -> Optional[pd.DataFrame]:
    try:
        from dhanhq import dhanhq

        dhan   = dhanhq(client_id, access_token)
        plain  = symbol.replace("NSE:", "").replace("-EQ", "")
        sec_id = DHAN_SECURITY_IDS.get(plain)

        if not sec_id:
            logger.error(
                f"Dhan: no security ID for {plain}. "
                f"Add it to DHAN_SECURITY_IDS in data_fetcher.py"
            )
            return None

        all_candles = []
        end_date    = datetime.now()
        start_date  = end_date - timedelta(days=days)
        chunk_days  = 5
        current_end = end_date

        while current_end > start_date:
            current_start = max(
                current_end - timedelta(days=chunk_days),
                start_date
            )

            try:
                resp = dhan.intraday_minute_data(
                    security_id      = sec_id,
                    exchange_segment = dhan.NSE,
                    instrument_type  = "EQUITY",
                    interval         = 1,
                    from_date        = current_start.strftime("%Y-%m-%d"),
                    to_date          = current_end.strftime("%Y-%m-%d")
                )
            except Exception as e:
                logger.warning(f"  Dhan chunk error: {e}")
                current_end = current_start - timedelta(days=1)
                time.sleep(0.5)
                continue

            if resp and resp.get("status") == "success":
                data       = resp.get("data", {})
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

                if timestamps:
                    logger.info(
                        f"  Dhan {plain}: {len(timestamps)} candles"
                        f" ({current_start.date()} to {current_end.date()})"
                    )
            else:
                errmsg = resp.get("remarks", "") if resp else "no response"
                logger.warning(
                    f"  Dhan {plain}: no data"
                    f" ({current_start.date()} to {current_end.date()})"
                    f" [{errmsg}]"
                )

            current_end = current_start - timedelta(days=1)
            time.sleep(0.35)

        if not all_candles:
            return None

        df = pd.DataFrame(
            all_candles,
            columns=["datetime", "open", "high", "low", "close", "volume"]
        )
        df["datetime"] = pd.to_datetime(df["datetime"], unit="s")
        df["datetime"] = (
            df["datetime"]
            .dt.tz_localize("UTC")
            .dt.tz_convert("Asia/Kolkata")
            .dt.tz_localize(None)
        )
        df = df.sort_values("datetime").drop_duplicates("datetime")
        df = df.reset_index(drop=True)

        logger.info(f"  Dhan {plain}: total {len(df)} 1-min bars")
        return df

    except ImportError:
        logger.error("dhanhq not installed. Run: pip install dhanhq")
        return None
    except Exception as e:
        logger.error(f"Dhan fetch error for {symbol}: {e}")
        return None


# ============================================================
# FYERS FETCHER (FALLBACK)
# ============================================================

def fetch_fyers(symbol: str, days: int, client_id: str,
                access_token: str) -> Optional[pd.DataFrame]:
    try:
        from fyers_apiv3 import fyersModel


        fyers = fyersModel.FyersModel(
            client_id=client_id,
            token=access_token,
            is_async=False,
            log_path=""
        )

        all_candles = []
        end_date    = datetime.now()
        start_date  = end_date - timedelta(days=days)
        chunk_days  = 100
        current_end = end_date

        while current_end > start_date:
            current_start = max(
                current_end - timedelta(days=chunk_days),
                start_date
            )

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
                logger.info(
                    f"  Fyers {symbol}: {len(resp['candles'])} candles"
                    f" ({current_start.date()} to {current_end.date()})"
                )
            else:
                errmsg = resp.get("message", "") if resp else "no response"
                logger.warning(
                    f"  Fyers {symbol}: no data"
                    f" ({current_start.date()} to {current_end.date()})"
                    f" [{errmsg}]"
                )

            current_end = current_start - timedelta(days=1)
            time.sleep(0.3)

        if not all_candles:
            return None

        df = pd.DataFrame(
            all_candles,
            columns=["datetime", "open", "high", "low", "close", "volume"]
        )
        df["datetime"] = pd.to_datetime(df["datetime"], unit="s")
        df["datetime"] = (
            df["datetime"]
            .dt.tz_localize("UTC")
            .dt.tz_convert("Asia/Kolkata")
            .dt.tz_localize(None)
        )
        df = df.sort_values("datetime").drop_duplicates("datetime")
        df = df.reset_index(drop=True)

        logger.info(f"  Fyers {symbol}: total {len(df)} 1-min bars")
        return df

    except ImportError:
        logger.error("fyers_apiv3 not installed. Run: pip install fyers-apiv3")
        return None
    except Exception as e:
        logger.error(f"Fyers fetch error for {symbol}: {e}")
        return None


# ============================================================
# MAIN FETCH — Dhan PRIMARY, Fyers FALLBACK
# ============================================================

def fetch_data(symbol: str, days: int, config) -> Optional[pd.DataFrame]:
    df = None

    # --- Try Dhan first ---
    if config.DHAN_ACCESS_TOKEN:
        logger.info(f"Fetching {symbol} from Dhan...")
        df = fetch_dhan(symbol, days,
                        config.DHAN_CLIENT_ID,
                        config.DHAN_ACCESS_TOKEN)
        if df is not None and len(df) > 100:
            return df
        logger.warning(f"Dhan failed for {symbol}, trying Fyers...")

    # --- Fyers fallback ---
    if config.FYERS_ACCESS_TOKEN:
        logger.info(f"Fetching {symbol} from Fyers...")
        df = fetch_fyers(symbol, days,
                         config.FYERS_CLIENT_ID,
                         config.FYERS_ACCESS_TOKEN)
        if df is not None and len(df) > 100:
            return df

    logger.error(f"Both APIs failed for {symbol}")
    return None
