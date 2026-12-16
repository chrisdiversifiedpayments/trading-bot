"""Shadow tracker for 12-month momentum (owner's choice 2026-12-16: track it, no trades).

Sends NO orders. Each week it pretends to redo one of 4 batches, like the live bot: "sell" that batch
and "buy" the 10 stocks from the 2021 list with the highest return from 12 months ago to 1 month ago,
at the latest completed close, paying 5 bps per fill. It starts with a pretend $100,000. Every run
adds a line to data/shadow_scorecard.csv comparing it with the live paper bot and SPY over the same
dates. Strategy and tests: research/momentum_check.py, docs/LEARNINGS.md.
"""
import csv
import json
import os

from research.universes import LARGE_2021

STATE = "data/shadow_momentum.json"
SCORECARD = "data/shadow_scorecard.csv"
COLS = ["date", "value", "shadow_pct", "live_bot_pct", "spy_pct", "batch_done", "picks"]
TOP, LOOK, SKIP, BATCHES, COST, START = 10, 252, 21, 4, 5 / 1e4, 100_000.0
HISTORY_DAYS = 280  # trading days of closes needed (LOOK plus slack)


def momentum_picks(closes: dict, days: list, top: int = TOP, look: int = LOOK, skip: int = SKIP) -> list:
    """Rank by close `skip` days ago vs `look` days ago (days = SPY trading days, oldest first)."""
    if len(days) <= look:
        return []
    d1, d0 = days[-1 - skip], days[-1 - look]
    ranked = sorted(((c[d1] / c[d0] - 1, s) for s, c in closes.items()
                     if s != "SPY" and d1 in c and d0 in c and days[-1] in c and c[d0] > 0), reverse=True)
    return [s for _, s in ranked[:top]]


def load(path: str = STATE) -> dict:
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {"start": None, "cash": START, "batches": {}, "next_batch": 0, "last_run_week": None}


def save(st: dict, path: str = STATE) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(st, f, indent=2, sort_keys=True)


def run_shadow(closes: dict, week: str, today: str, live_equity: float, st: dict) -> dict:
    """Redo one pretend batch. closes: {symbol: {date: close}} incl. SPY. Mutates st."""
    if st.get("last_run_week") == week:
        return {"done": False, "why": "already tracked this week"}
    days = sorted(closes.get("SPY", {}))
    picks = momentum_picks(closes, days)
    if len(picks) < TOP:
        return {"done": False, "why": "not enough price history to rank stocks"}
    d = days[-1]

    def px(s):
        c = closes.get(s, {})
        return c[max(c)] if c else 0.0  # last known close (a delisted name is valued at its last price)

    if st.get("start") is None:
        st["start"] = {"date": today, "spy_close": closes["SPY"][d], "live_equity": live_equity}
    k = str(st["next_batch"] % BATCHES)
    old = st["batches"].get(k)
    money = (sum(q * px(s) for s, q in old["holdings"].items()) * (1 - COST)) if old else START / BATCHES
    if not old:
        st["cash"] -= money
    each = money / len(picks) * (1 - COST)
    st["batches"][k] = {"holdings": {s: each / closes[s][d] for s in picks}, "bought": today}
    st["next_batch"] = (int(k) + 1) % BATCHES
    st["last_run_week"] = week
    value = st["cash"] + sum(q * px(s) for b in st["batches"].values() for s, q in b["holdings"].items())
    s0 = st["start"]
    row = dict(date=today, value=round(value, 2), shadow_pct=round((value / START - 1) * 100, 2),
               live_bot_pct=round((live_equity / s0["live_equity"] - 1) * 100, 2),
               spy_pct=round((closes["SPY"][d] / s0["spy_close"] - 1) * 100, 2), batch_done=k,
               picks=" ".join(picks))
    new = not os.path.exists(SCORECARD)
    os.makedirs(os.path.dirname(SCORECARD) or ".", exist_ok=True)
    with open(SCORECARD, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new:
            w.writeheader()
        w.writerow(row)
    return {"done": True, **row, "since": s0["date"]}


def weekly(broker, week: str, today: str) -> dict:
    """Fetch prices, update the shadow, save. Never raises: the live bot must not depend on it."""
    try:
        closes = broker.daily_closes(LARGE_2021 + ["SPY"], days=HISTORY_DAYS, adjusted=True)
        st = load()
        out = run_shadow(closes, week, today, broker.equity(), st)
        if out.get("done"):
            save(st)
        return out
    except Exception as e:  # noqa: BLE001
        return {"done": False, "why": f"shadow tracker error: {e}"}
