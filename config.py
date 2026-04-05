# ============================================================
# SWEET SPOT FINDER — CONFIG
# Watchlist auto-loaded from fo_config.py
# ============================================================

import json as _json
import sys  as _sys
import os   as _os

# ── Fyers Credentials ─────────────────────────────────────────
_FYERS_TOKEN     = ""
_FYERS_CLIENT_ID = "CTEXIAQDHG-100"
_TOKEN_FILE      = r"D:\FYERS API\access_token.txt"
_CONFIG_JSON     = r"C:\Users\Sujay\.sector_monitor_config.json"

try:
    with open(_TOKEN_FILE, "r") as _f:
        _FYERS_TOKEN = _f.read().strip()
    if _FYERS_TOKEN:
        print(f"[config] Fyers token loaded from access_token.txt OK")
    else:
        print(f"[config] WARNING: access_token.txt is empty")
except FileNotFoundError:
    try:
        _cfg         = _json.load(open(_CONFIG_JSON))
        _FYERS_TOKEN = _cfg.get("fyers", {}).get("access_token", "")
        if _FYERS_TOKEN:
            print(f"[config] Fyers token loaded from JSON fallback OK")
    except:
        print(f"[config] WARNING: Both token sources failed")

try:
    _cfg             = _json.load(open(_CONFIG_JSON))
    _FYERS_CLIENT_ID = _cfg.get("fyers", {}).get("client_id", "CTEXIAQDHG-100")
except:
    pass

FYERS_CLIENT_ID    = _FYERS_CLIENT_ID
FYERS_ACCESS_TOKEN = _FYERS_TOKEN

# ── Dhan Credentials (fallback) ───────────────────────────────
DHAN_CLIENT_ID    = ""
DHAN_ACCESS_TOKEN = ""

# ── Auto-load Watchlist from fo_config.py ────────────────────
# Reads FO_STOCKS and converts to Fyers format: NSE:SYMBOL-EQ
_FO_CONFIG_PATH = r"D:\FYERS API\fo_config.py"

def _load_watchlist():
    try:
        _sys.path.insert(0, r"D:\FYERS API")
        import fo_config as _fo
        stocks = _fo.get_fo_stocks()
        # Convert to Fyers equity format
        watchlist = [f"NSE:{s}-EQ" for s in stocks]
        print(f"[config] Watchlist loaded: {len(watchlist)} stocks from fo_config.py")
        return watchlist
    except Exception as e:
        print(f"[config] WARNING: Could not load fo_config.py: {e}")
        print(f"[config] Falling back to manual watchlist")
        return [
            "NSE:COFORGE-EQ",
            "NSE:LTIMINDTREE-EQ",
            "NSE:INFY-EQ",
            "NSE:TCS-EQ",
            "NSE:WIPRO-EQ",
            "NSE:HCLTECH-EQ",
            "NSE:TECHM-EQ",
            "NSE:RELIANCE-EQ",
            "NSE:HDFCBANK-EQ",
            "NSE:ICICIBANK-EQ",
        ]

WATCHLIST = _load_watchlist()

# ── Timeframe Range (minutes) ─────────────────────────────────
TF_MIN  = 1
TF_MAX  = 55
TF_STEP = 1

# ── Lookback Windows (calendar days) ─────────────────────────
LOOKBACK_DAYS = [30, 90, 180, 365, 730]

# ── Scoring Weights ───────────────────────────────────────────
WEIGHT_ARL         = 1.0
WEIGHT_CONSISTENCY = 1.0
WEIGHT_BODY        = 0.5
WEIGHT_SYMMETRY    = 0.5

# ── Filters ───────────────────────────────────────────────────
MIN_RUNS       = 20
MIN_BODY_RATIO = 0.3

# ── Data ──────────────────────────────────────────────────────
BASE_TF_MINUTES  = 1
NSE_BARS_PER_DAY = 375

# ── Output ────────────────────────────────────────────────────
OUTPUT_DIR   = r"D:\FYERS API\Sweetspot finder\results"
OUTPUT_FILE  = "sweetspot_results.csv"
SUMMARY_FILE = "sweetspot_summary.csv"
