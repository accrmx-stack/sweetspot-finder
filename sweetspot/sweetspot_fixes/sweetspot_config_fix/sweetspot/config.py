# ============================================================
# SWEET SPOT FINDER — CONFIG
# ============================================================

import json as _json

# --- Fyers Credentials ---
# Auto-read from C:\Users\Sujay\.sector_monitor_config.json
_FYERS_TOKEN     = ""
_FYERS_CLIENT_ID = "ST8NYFUWS3-100"
_CONFIG_PATH     = r"C:\Users\Sujay\.sector_monitor_config.json"

try:
    _cfg             = _json.load(open(_CONFIG_PATH))
    _FYERS_TOKEN     = _cfg.get("fyers", {}).get("access_token", "")
    _FYERS_CLIENT_ID = _cfg.get("fyers", {}).get("client_id", "ST8NYFUWS3-100")
    if _FYERS_TOKEN:
        print(f"[config] Fyers token loaded OK (client: {_FYERS_CLIENT_ID})")
    else:
        print(f"[config] WARNING: token empty in {_CONFIG_PATH}")
except FileNotFoundError:
    print(f"[config] WARNING: {_CONFIG_PATH} not found")
except Exception as e:
    print(f"[config] WARNING: {e}")

FYERS_CLIENT_ID    = _FYERS_CLIENT_ID
FYERS_ACCESS_TOKEN = _FYERS_TOKEN

# --- Dhan Credentials (fallback) ---
DHAN_CLIENT_ID    = ""   # your Dhan client ID
DHAN_ACCESS_TOKEN = ""   # paste Dhan token here (expires daily)

# --- Watchlist ---
# NSE F&O symbols — Fyers format: "NSE:SYMBOL-EQ"
WATCHLIST = [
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
    "NSE:DLF-EQ",
    # Add more symbols here
]

# --- Timeframe Range (minutes) ---
TF_MIN  = 1    # start
TF_MAX  = 55   # end
TF_STEP = 1    # step

# --- Lookback Windows (calendar days) ---
LOOKBACK_DAYS = [30, 90, 180, 365, 730]

# --- Scoring Weights ---
WEIGHT_ARL         = 1.0  # avg run length
WEIGHT_CONSISTENCY = 1.0  # low variance in run lengths
WEIGHT_BODY        = 0.5  # candle body strength (0 = disabled)
WEIGHT_SYMMETRY    = 0.5  # green/red run balance (0 = disabled)

# --- Filters ---
MIN_RUNS       = 20   # minimum runs required for valid result
MIN_BODY_RATIO = 0.3  # ignore doji candles below this body/range ratio

# --- Data ---
BASE_TF_MINUTES  = 1    # always fetch 1-min data and resample
NSE_BARS_PER_DAY = 375  # 9:15 to 3:30

# --- Output ---
OUTPUT_DIR   = r"D:\FYERS API\Sweetspot finder\results"
OUTPUT_FILE  = "sweetspot_results.csv"
SUMMARY_FILE = "sweetspot_summary.csv"
