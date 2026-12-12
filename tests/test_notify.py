import io
import json

import pytest

from bot import notify

SCORE = [{"date": "2026-12-01", "equity": "100000", "spy_close": "732.92", "bot_pct": "0.0", "spy_pct": "0.0",
          "batch_done": "0", "picks": "A B", "note": ""},
         {"date": "2026-12-08", "equity": "101475.55", "spy_close": "721.14", "bot_pct": "1.48",
          "spy_pct": "-1.61", "batch_done": "1", "picks": "CHTR CSCO", "note": ""}]


def j(day, side, sym, status="filled", bps="2.0"):
    return {"date": day, "batch": "0", "side": side, "symbol": sym, "qty": "1", "ref_price": "1",
            "fill_price": "1", "slippage_bps": bps, "status": status}


JOURNAL = [j("2026-12-01", "buy", "CHTR"), j("2026-12-08", "buy", "CHTR", bps="4.0"), j("2026-12-08", "buy", "CSCO")]
STATE = {"start": {"equity": 100000.0, "spy_close": 732.92}, "batches": {"0": {"holdings": {"CHTR": 200.0}}}}


def test_gap_vs_spy():
    assert notify.gap_vs_spy(0, 0) == 0
    assert notify.gap_vs_spy(-20, 0) == pytest.approx(-20)
    assert notify.gap_vs_spy(10, 10) == pytest.approx(0)


def test_weekly_message_has_the_key_facts():
    msg = notify.weekly_message(SCORE, JOURNAL, STATE, True, [])
    assert "2026-12-08" in msg and "batch 2 of 4" in msg
    assert "Bought: CHTR, CSCO" in msg and "Sold: nothing" in msg
    assert "+1.5% since start vs SPY -1.6%" in msg and "ahead by 3.1%" in msg
    assert "23.1 points of room" in msg and "Warnings: none" in msg
    assert len(msg) < 600


def test_no_warnings_when_all_is_well():
    assert notify.warnings(SCORE, JOURNAL, STATE, True) == []


def test_warnings_for_off_failed_orders_stop_rule_and_concentration():
    score = SCORE + [{**SCORE[-1], "date": "2026-12-15", "bot_pct": "-15", "spy_pct": "10"}]
    journal = JOURNAL + [j("2026-12-15", "sell", "IBM", status="error")]
    w = notify.warnings(score, journal, STATE, False, equity=100000, prices={"CHTR": 100.0})
    text = " ".join(w)
    assert "switched OFF" in text and "STOP RULE HIT" in text
    assert "did not fill: IBM" in text and "CHTR is 20% of the account" in text


def test_two_failed_weeks_is_called_out():
    journal = [j("2026-12-01", "buy", "A", status="error"), j("2026-12-08", "buy", "B", status="rejected")]
    assert any("two weeks in a row" in w for w in notify.warnings(SCORE, journal, STATE, True))


def test_daily_message():
    msg = notify.daily_message("2026-12-09", 101000, 732.92, STATE, [])
    assert "+1.0% since start vs SPY +0.0%" in msg and "21.0 pts" in msg


def test_send_without_settings_sends_nothing(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert notify.send_telegram("hi") is False


def test_send_posts_to_telegram():
    seen = {}

    class Resp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    def opener(req, timeout):
        seen["url"], seen["data"] = req.full_url, req.data
        return Resp(json.dumps({"ok": True}).encode())

    assert notify.send_telegram("hello", token="T0K", chat_id="42", opener=opener)
    assert seen["url"].endswith("/botT0K/sendMessage") and b"chat_id=42" in seen["data"]


def test_send_error_hides_token():
    def opener(req, timeout):
        raise OSError("boom")

    with pytest.raises(RuntimeError) as e:
        notify.send_telegram("hello", token="SECRET123", chat_id="1", opener=opener)
    assert "SECRET123" not in str(e.value)
