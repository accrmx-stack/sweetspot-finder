# SWEET SPOT FINDER
Find each F&O stock's natural momentum timeframe (1–55 min)
using same-color candle run analysis.

## Files
```
sweetspot/
├── config.py        ← EDIT THIS FIRST
├── data_fetcher.py  ← Fyers + Dhan API
├── resampler.py     ← 1-min → any TF
├── scorer.py        ← ARL, Consistency, Body, Symmetry
├── analyzer.py      ← Main engine
├── main.py          ← Entry point
└── results/         ← Output CSVs (auto-created)
```

## Setup

```bash
# 1. Install dependencies
pip install fyers-apiv3 dhanhq pandas numpy

# 2. Edit config.py
#    - Set FYERS_ACCESS_TOKEN (paste fresh token daily)
#    - Add your F&O stocks to WATCHLIST
#    - Optionally set DHAN credentials as fallback
```

## Usage

```bash
# Run all stocks in watchlist
python main.py

# Run single stock only
python main.py --symbol COFORGE

# Print summary of saved results
python main.py --summary

# Override minimum runs threshold
python main.py --min-runs 15
```

## Output Files

### results/sweetspot_results.csv
One row per (stock × TF × lookback) combination.

Columns:
- symbol, tf_min, lookback_days
- candles_in_win   — number of TF candles in window
- total_runs       — number of color-flip runs detected
- green_runs       — count of bullish runs
- red_runs         — count of bearish runs
- arl              — avg run length (KEY METRIC)
- arl_green        — avg green run length
- arl_red          — avg red run length
- std_dev          — std dev of run lengths
- cv               — coefficient of variation
- consistency      — 1/cv (higher = more regular runs)
- body_strength    — avg candle body/range ratio
- symmetry         — green/red run balance (1=perfect)
- sweet_score      — COMPOSITE SCORE (sort descending)
- valid            — True if enough runs for stats

### results/sweetspot_summary.csv
One row per stock — the final recommendation.

Columns:
- symbol
- best_tf           — RECOMMENDED TIMEFRAME (minutes)
- best_avg_score    — avg score across lookbacks
- best_avg_arl      — avg run length at best TF
- best_consistency  — consistency at best TF
- best_avg_runs     — avg runs at best TF
- second_tf         — 2nd best TF
- third_tf          — 3rd best TF
- best_tf_30d/90d/180d/365d/730d — best TF per lookback
- lb_agreement      — how many lookbacks agree (max 5)

## Reading Results

High quality sweet spot:
- sweet_score   > 0.5
- arl           > 2.5    (avg 2.5+ candles per run)
- consistency   > 1.5
- total_runs    > 30     (statistically reliable)
- lb_agreement  >= 3     (consistent across time windows)

## Daily Token Refresh (Fyers)

Paste fresh access token in config.py every morning before running:
```python
FYERS_ACCESS_TOKEN = "eyJ0eXAiOiJ..."
```

Your existing morning BAT file already generates this token —
just read it from the config JSON:
```python
import json
cfg = json.load(open(r"C:\Users\Sujay\.sector_monitor_config.json"))
FYERS_ACCESS_TOKEN = cfg["access_token"]
```
