"""Ten-year tests (Feb 2016-Nov 2026, SIP daily data, dividends included) of strategies not tried before:
trend filter on SPY, asset-class rotation, sector leaders, low-volatility stocks, turn-of-month,
overnight-only SPY. Run research/fetch_daily_2016.py first.

How it trades: a signal is computed from closing prices, the trade happens at the NEXT day's open,
every buy and sell pays `cost` bps. Money not in stocks sits in BIL (1-3 month T-bills ETF), which
also pays costs when traded. Stock list = 2016 large companies (LARGE_2016), incl. later laggards.
Settings are the textbook ones, chosen before looking; 2016-2020 and 2021-2026 are shown separately.
Usage: python research/strategies_2016.py [cost_bps]
"""
import json
import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from universes import LARGE_2016  # noqa: E402

COST = (float(sys.argv[1]) if len(sys.argv) > 1 else 5) / 1e4
W = json.load(open("data_cache/daily_2016.json"))
PX = {s: {r[0]: r[1:] for r in rows} for s, rows in W.items() if rows}
DAYS = sorted(PX["SPY"])
IDX = {d: i for i, d in enumerate(DAYS)}
SECTORS = "XLK XLF XLE XLV XLY XLP XLI XLU XLB XLRE XLC".split()
LAST = {s: max(x) for s, x in PX.items()}


def close(s, d):
    return PX[s][d][3]


def ret(s, d, n):
    """Return over the last n trading days ending at close d, or None if missing."""
    i = IDX[d]
    if i < n or d not in PX[s] or DAYS[i - n] not in PX[s]:
        return None
    return close(s, d) / close(s, DAYS[i - n]) - 1


def sma(s, d, n):
    i = IDX[d]
    if i < n:
        return None
    xs = [PX[s].get(DAYS[j]) for j in range(i - n + 1, i + 1)]
    return None if any(x is None for x in xs) else sum(x[3] for x in xs) / n


def month_end(d):
    i = IDX[d]
    return i + 1 < len(DAYS) and DAYS[i + 1][:7] != d[:7]


def simulate(signal, start, end):
    """signal(d) -> None (no change) or {symbol: weight} decided at close d, traded next open.
    Returns (yearly %, worst drop %, trades)."""
    ds = [d for d in DAYS if start <= d <= end]
    shares, cash, pending, curve, fills = {}, 10_000.0, None, [], 0
    lastpx = {}
    for k, d in enumerate(ds):
        for s in PX:
            if d in PX[s]:
                lastpx[s] = PX[s][d]
        if pending is not None:
            val = cash + sum(q * (PX[s][d][0] if d in PX[s] else lastpx[s][3]) for s, q in shares.items())
            target = {s: w for s, w in pending.items() if w > 0 and d in PX[s]}
            spare = 1 - sum(target.values())
            if spare > 1e-9:
                target["BIL"] = target.get("BIL", 0) + spare
            new = {}
            for s in set(shares) | set(target):
                p = PX[s][d][0] if d in PX[s] else lastpx[s][3]
                have = shares.get(s, 0) * p
                want = target.get(s, 0) * val
                if abs(want - have) > 1e-6 * val:
                    cash -= (want - have) + abs(want - have) * COST
                    fills += 1
                if want > 0:
                    new[s] = want / p
            shares, pending = new, None
        for s in [s for s in shares if LAST[s] < d]:  # delisted / bought out: cash at last price
            cash += shares.pop(s) * lastpx[s][3] * (1 - COST)
        curve.append(cash + sum(q * lastpx[s][3] for s, q in shares.items()))
        if k + 1 < len(ds):
            sig = signal(d)
            if sig is not None:
                pending = sig
    peak, dd = curve[0], 0.0
    for x in curve:
        peak = max(peak, x)
        dd = max(dd, 1 - x / peak)
    yrs = (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days / 365.25
    return 100 * ((curve[-1] / 10_000) ** (1 / yrs) - 1), 100 * dd, fills


# ---- strategies -------------------------------------------------------------------------------
def hold(sym):
    def f(d):
        return {sym: 1.0} if d == FIRST[0] else None
    return f


def spy_trend(n=200, daily=False):
    def f(d):
        if not (daily or month_end(d)):
            return None
        m = sma("SPY", d, n)
        return {"SPY": 1.0} if m is None or close("SPY", d) > m else {"BIL": 1.0}
    return f


def asset_rotation(look=126, top=2, pool=("SPY", "QQQ", "TLT", "GLD", "IEF")):
    def f(d):
        if not month_end(d):
            return None
        cash = ret("BIL", d, look) or 0
        ranked = sorted(((ret(s, d, look), s) for s in pool if ret(s, d, look) is not None), reverse=True)
        picks = [s for r, s in ranked[:top] if r > cash]
        return {s: 1 / top for s in picks}
    return f


def sector_leaders(look=126, top=3, trend=False):
    def f(d):
        if not month_end(d):
            return None
        if trend and sma("SPY", d, 200) and close("SPY", d) < sma("SPY", d, 200):
            return {"BIL": 1.0}
        ranked = sorted(((ret(s, d, look), s) for s in SECTORS if ret(s, d, look) is not None), reverse=True)
        return {s: 1 / top for _, s in ranked[:top]}
    return f


def low_vol(n=20, look=252):
    def f(d):
        if not month_end(d):
            return None
        i = IDX[d]
        vols = []
        for s in LARGE_2016:
            if s not in PX or LAST[s] <= d:
                continue
            xs = [PX[s].get(DAYS[j]) for j in range(i - look, i + 1)] if i >= look else [None]
            if any(x is None for x in xs):
                continue
            r = [b[3] / a[3] - 1 for a, b in zip(xs, xs[1:])]
            m = sum(r) / len(r)
            vols.append((math.sqrt(sum((x - m) ** 2 for x in r) / len(r)), s))
        vols.sort()
        return {s: 1 / n for _, s in vols[:n]} if len(vols) >= n else {"SPY": 1.0}
    return f


def stock_rank(score, n):
    """Monthly: equal-weight the n stocks of the 2016 list with the highest score(s, d)."""
    def f(d):
        if not month_end(d):
            return None
        xs = sorted(((score(s, d), s) for s in LARGE_2016 if s in PX and LAST[s] > d), reverse=True)
        xs = [(v, s) for v, s in xs if v is not None]
        return {s: 1 / n for _, s in xs[:n]} if len(xs) >= n else {"SPY": 1.0}
    return f


def near_high(s, d):
    """Close as a fraction of the highest close of the past year (1.0 = at the 52-week high)."""
    i = IDX[d]
    xs = [PX[s].get(DAYS[j]) for j in range(i - 251, i + 1)] if i >= 252 else [None]
    return None if any(x is None for x in xs) else xs[-1][3] / max(x[3] for x in xs)


def mom_12_1(s, d):
    """12-month return skipping the latest month (classic stock momentum)."""
    i = IDX[d]
    if i < 252 or DAYS[i - 21] not in PX[s] or DAYS[i - 252] not in PX[s]:
        return None
    return close(s, DAYS[i - 21]) / close(s, DAYS[i - 252]) - 1


def turn_of_month(before=1, after=3):
    """Own SPY from the open of the last `before` trading days of a month to the open of trading
    day after+1 of the next month; T-bills otherwise."""
    def f(d):
        i = IDX[d]
        if i + before + 1 >= len(DAYS):
            return None
        # trade day = i+1; buy if day i+1 is among the last `before` days of its month
        nxt = DAYS[i + 1]
        if DAYS[i + before][:7] == nxt[:7] and DAYS[i + before + 1][:7] != nxt[:7]:
            return {"SPY": 1.0}
        # sell at the open of trading day after+1 of the month
        if i - after + 1 >= 0 and DAYS[i - after + 1][:7] == nxt[:7] and DAYS[i - after][:7] != nxt[:7]:
            return {"BIL": 1.0}
        return None
    return f


def overnight(start, end):
    """Buy SPY at every close, sell at next open (2 fills a day). Idle money earns nothing."""
    ds = [d for d in DAYS if start <= d <= end]
    v, peak, dd = 1.0, 1.0, 0.0
    for a, b in zip(ds, ds[1:]):
        v *= PX["SPY"][b][0] / PX["SPY"][a][3] * (1 - COST) ** 2
        peak, dd = max(peak, v), max(dd, 1 - v / peak)
    yrs = (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days / 365.25
    return 100 * (v ** (1 / yrs) - 1), 100 * dd, 2 * (len(ds) - 1)


PERIODS = (("Feb 2016-Nov 2026", "2016-02-03", "2026-11-30"), ("2016-2020", "2016-02-03", "2020-12-31"),
           ("2021-Nov 2026", "2021-01-04", "2026-11-30"), ("2022 (bear year)", "2022-01-03", "2022-12-30"))
FIRST = [None]
STRATS = [
    ("Hold SPY", hold("SPY")),
    ("Hold USMV (low-vol fund)", hold("USMV")),
    ("SPY, but T-bills when below 200-day avg (monthly check)", spy_trend()),
    ("SPY, but T-bills when below 200-day avg (daily check)", spy_trend(daily=True)),
    ("SPY, but T-bills when below 10-month avg (monthly check)", spy_trend(210)),
    ("Asset rotation: best 2 of SPY/QQQ/TLT/GLD/IEF, 6-mo", asset_rotation()),
    ("Asset rotation: best 1, 12-mo", asset_rotation(252, 1)),
    ("Asset rotation: best 2, 3-mo", asset_rotation(63, 2)),
    ("Sector leaders: top 3 sector funds, 6-mo", sector_leaders()),
    ("Sector leaders: top 3, 3-mo", sector_leaders(63)),
    ("Sector leaders: top 3, 12-mo", sector_leaders(252)),
    ("Sector leaders top 3 6-mo + 200-day filter", sector_leaders(trend=True)),
    ("Low-volatility: 20 calmest of 2016 list", low_vol()),
    ("Low-volatility: 10 calmest", low_vol(10)),
    ("Nearest 52-week high: 10 stocks", stock_rank(near_high, 10)),
    ("Nearest 52-week high: 20 stocks", stock_rank(near_high, 20)),
    ("12-month momentum (skip last month): top 10 stocks", stock_rank(mom_12_1, 10)),
    ("12-month momentum (skip last month): top 20 stocks", stock_rank(mom_12_1, 20)),
    ("Turn of month: SPY last day to day 3, else T-bills", turn_of_month()),
    ("Turn of month: last 2 days to day 4", turn_of_month(2, 4)),
]
if __name__ == "__main__":
    print(f"cost {COST * 1e4:.0f} bps per fill; cells = yearly % / worst drop %")
    print(f"{'strategy':<58}" + "".join(f"{p[0]:>20}" for p in PERIODS) + "   fills/yr")
    for name, sig in STRATS:
        cells, fy = [], 0
        for label, s, e in PERIODS:
            FIRST[0] = next(d for d in DAYS if d >= s)
            r, dd, fills = simulate(sig, s, e)
            cells.append(f"{r:7.1f} / {dd:4.1f}")
            if label.startswith("Feb"):
                fy = fills / 10.8
        print(f"{name:<58}" + "".join(f"{c:>20}" for c in cells) + f"   {fy:6.0f}")
    cells = []
    for label, s, e in PERIODS:
        r, dd, fills = overnight(s, e)
        cells.append(f"{r:7.1f} / {dd:4.1f}")
    print(f"{'Overnight only: buy SPY at close, sell next open':<58}" + "".join(f"{c:>20}" for c in cells) + f"   {504:6d}")
