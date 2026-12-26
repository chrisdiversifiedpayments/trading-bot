import json

import pytest

from bot import shadow
from bot.shadow import momentum_picks, run_shadow

N = 300
DAYS = [f"d{i:04d}" for i in range(N)]


def line(start, end):
    return {d: start + (end - start) * i / (N - 1) for i, d in enumerate(DAYS)}


def closes():
    c = {"SPY": line(500, 550)}
    for i in range(12):  # S00 rose least ... S11 rose most
        c[f"S{i:02d}"] = line(100, 100 + 10 * i)
    return c


@pytest.fixture(autouse=True)
def tmp_files(tmp_path, monkeypatch):
    monkeypatch.setattr(shadow, "SCORECARD", str(tmp_path / "s.csv"))
    monkeypatch.setattr(shadow, "STATE", str(tmp_path / "st.json"))


def test_picks_top_10_by_12_month_gain_and_skip_spy():
    p = momentum_picks(closes(), DAYS)
    assert p == [f"S{i:02d}" for i in range(11, 1, -1)]
    assert "SPY" not in p


def test_ignores_the_latest_month():
    c = closes()
    for d in DAYS[-21:]:
        c["S00"][d] = 10_000  # huge jump inside the skipped month must not count
    assert "S00" not in momentum_picks(c, DAYS)


def test_first_week_uses_a_quarter_and_never_trades_twice_a_week():
    st = shadow.load(shadow.STATE)
    out = run_shadow(closes(), "2026-W52", "2026-12-22", 100_000, st)
    assert out["done"] and out["batch_done"] == "0"
    assert st["cash"] == pytest.approx(75_000)
    assert out["value"] == pytest.approx(100_000 - 25_000 * 5e-4, rel=1e-6)
    again = run_shadow(closes(), "2026-W52", "2026-12-22", 100_000, st)
    assert not again["done"]


def test_reuses_batch_money_after_four_weeks():
    st = shadow.load(shadow.STATE)
    for w in range(5):
        run_shadow(closes(), f"W{w}", f"day{w}", 100_000, st)
    assert st["cash"] == pytest.approx(0)
    assert st["next_batch"] == 1
    json.dumps(st)


def test_not_enough_history():
    c = {s: {d: v for d, v in x.items() if d in DAYS[:100]} for s, x in closes().items()}
    assert not run_shadow(c, "W", "t", 1, shadow.load(shadow.STATE))["done"]


def test_weekly_never_raises():
    class Broken:
        def daily_closes(self, *a, **k):
            raise RuntimeError("no data")
    assert shadow.weekly(Broken(), "W", "t")["done"] is False
