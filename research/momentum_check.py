"""Stress tests for 12-month stock momentum (top N by 12-month return skipping the last month,
equal weight, monthly). Checks: hindsight names removed, which day of the month it trades, 4 staggered
batches, the 2021 company list, and nearby settings. Needs data_cache/daily_2016.json.
Before a year of history exists the money holds SPY.
Usage: python research/momentum_check.py [cost_bps]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import strategies_2016 as S  # noqa: E402
from universes import LARGE_2016, LARGE_2021  # noqa: E402

# 2016-list names whose early-2016 size was borderline, i.e. may be on the list partly with hindsight
HINDSIGHT = {"NVDA", "TSLA", "AVGO", "NFLX", "PYPL", "ADBE", "CRM"}


def momentum(n=10, uni=LARGE_2016, look=252, skip=21, offset=0, exclude=frozenset(), batches=1):
    """offset = trade k trading days before month end. batches = split money into that many parts
    that rebalance on different weeks (offsets 0, 5, 10, 15)."""
    names = [s for s in uni if s in S.PX and s not in exclude]

    def picks(d):
        i = S.IDX[d]
        xs = []
        for s in names:
            if S.LAST[s] <= d or i < look or S.DAYS[i - skip] not in S.PX[s] or S.DAYS[i - look] not in S.PX[s]:
                continue
            xs.append((S.close(s, S.DAYS[i - skip]) / S.close(s, S.DAYS[i - look]) - 1, s))
        xs.sort(reverse=True)
        return [s for _, s in xs[:n]]

    state = {"w": [{} for _ in range(batches)]}

    def f(d):
        i = S.IDX[d]
        changed = False
        for b in range(batches):
            k = offset + 5 * b
            if i + k + 1 < len(S.DAYS) and S.DAYS[i + k][:7] == d[:7] and S.DAYS[i + k + 1][:7] != d[:7]:
                p = picks(d)
                # before a year of history exists, that batch holds SPY
                state["w"][b] = {s: 1 / (n * batches) for s in p} if len(p) == n else {"SPY": 1 / batches}
                changed = True
        if not changed:
            return None
        out = {}
        for w in state["w"]:
            for s, x in w.items():
                out[s] = out.get(s, 0) + x
        return out
    return f


def row(name, make, periods=S.PERIODS):
    """make() builds a fresh signal, so no batch state leaks from one test period into another."""
    cells = []
    for label, s, e in periods:
        S.FIRST[0] = next(d for d in S.DAYS if d >= s)
        r, dd, _ = S.simulate(make(), s, e)
        cells.append(f"{r:6.1f} / {dd:4.1f}")
    print(f"{name:<62}" + "".join(f"{c:>18}" for c in cells), flush=True)


if __name__ == "__main__":
    print(f"cost {S.COST * 1e4:.0f} bps per fill; yearly % / worst drop %")
    print(" " * 62 + "".join(f"{p[0]:>18}" for p in S.PERIODS))
    row("Hold SPY", lambda: S.hold("SPY"))
    row("Top 10, month end (as first tested)", lambda: momentum())
    row("Top 10, NVDA TSLA AVGO NFLX PYPL ADBE CRM removed", lambda: momentum(exclude=HINDSIGHT))
    row("Top 10, only NVDA and TSLA removed", lambda: momentum(exclude={"NVDA", "TSLA"}))
    for off in (3, 7, 10, 15):
        row(f"Top 10, trades {off} days before month end", lambda: momentum(offset=off))
    row("Top 10, 4 staggered batches", lambda: momentum(batches=4))
    row("Top 10, 4 batches, hindsight names removed", lambda: momentum(batches=4, exclude=HINDSIGHT))
    for n in (5, 15):
        row(f"Top {n}, 4 batches", lambda: momentum(n, batches=4))
    for look in (126, 189):
        row(f"Top 10, {look // 21}-month look-back, 4 batches", lambda: momentum(look=look, batches=4))
    row("Top 10, no month skipped, 4 batches", lambda: momentum(skip=0, batches=4))
    P21 = (("2022-Nov 2026", "2022-01-03", "2026-11-30"), ("2022", "2022-01-03", "2022-12-30"),
           ("2023-Nov 2026", "2023-01-03", "2026-11-30"))
    print("\n2021 company list (picked as of 2021; needs a year of history, so tests start 2022)")
    print(" " * 62 + "".join(f"{p[0]:>18}" for p in P21))
    row("Hold SPY", lambda: S.hold("SPY"), P21)
    row("Top 10, 2021 list, 4 batches", lambda: momentum(uni=LARGE_2021, batches=4), P21)
    row("Top 10, 2016 list, 4 batches (same dates)", lambda: momentum(batches=4), P21)
