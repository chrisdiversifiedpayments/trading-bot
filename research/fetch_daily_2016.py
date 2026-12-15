"""Download daily bars (SIP feed, split+dividend adjusted = total return) from 2016-01-04 for the
2016 and 2021 company lists, SPY and the funds used by research/strategies_2016.py.
Writes data_cache/daily_2016.json as {symbol: [[date, open, high, low, close, volume], ...]}.
Usage: python research/fetch_daily_2016.py
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from universes import LARGE_2016, LARGE_2021, SECTOR_FUNDS  # noqa: E402

from alpaca.data.enums import Adjustment, DataFeed  # noqa: E402
from alpaca.data.historical import StockHistoricalDataClient  # noqa: E402
from alpaca.data.requests import StockBarsRequest  # noqa: E402
from alpaca.data.timeframe import TimeFrame  # noqa: E402

from bot.config import api_keys  # noqa: E402

EXTRA = "TLT IEF SHY BIL GLD VYM HDV SCHD USMV MTUM QUAL".split()
OUT = "data_cache/daily_2016.json"
syms = sorted(set(LARGE_2016) | set(LARGE_2021) | set(SECTOR_FUNDS) | set(EXTRA))
client = StockHistoricalDataClient(*api_keys())
data = json.load(open(OUT)) if os.path.exists(OUT) else {}
for s in syms:
    if s in data:
        continue
    req = StockBarsRequest(symbol_or_symbols=s, timeframe=TimeFrame.Day, start=datetime(2016, 1, 1),
                           end=datetime(2026, 12, 15), feed=DataFeed.SIP, adjustment=Adjustment.ALL)
    rows = client.get_stock_bars(req).data.get(s, [])
    data[s] = [[r.timestamp.date().isoformat(), r.open, r.high, r.low, r.close, r.volume] for r in rows]
    print(s, len(data[s]), data[s][0][0] if data[s] else "-", flush=True)
# ticker reuse after buyouts (see LEARNINGS): cut the series
for s, cut in (("MON", "2018-06-06"), ("EMC", "2016-09-06")):
    if s in data:
        data[s] = [r for r in data[s] if r[0] <= cut]
json.dump(data, open(OUT, "w"))
