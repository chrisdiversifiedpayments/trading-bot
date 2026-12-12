"""Short plain-English phone summaries of the weekly top-risers bot (paper only).

Builds the message from the files the bot already keeps (data/scorecard.csv, data/journal.csv,
data/rotation_state.json, rotation.yaml) and sends it by Telegram when these env vars are set:
    TELEGRAM_BOT_TOKEN  the token @BotFather gives you (a secret: env var only, never in the repo)
    TELEGRAM_CHAT_ID    your chat id with that bot
Needs network access to api.telegram.org. With no token set it only prints the message.
"""
import csv
import json
import os
import urllib.parse
import urllib.request

STOP_GAP_PCT = 20.0      # docs/REVIEW_RULES.md rule 8: stop if 20% below where SPY would have put us
COST_ASSUMED_BPS = 5.0   # fill cost the backtest assumed
COST_WARN_BPS = 10.0     # REVIEW_RULES.md rule 5: worth acting on if fills average above this
BIG_HOLDING_PCT = 15.0   # one stock above this share of the account gets a heads-up


def _rows(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def gap_vs_spy(bot_pct: float, spy_pct: float) -> float:
    """How far the account is above (+) or below (-) where holding SPY would have put it, in %."""
    return ((1 + bot_pct / 100) / (1 + spy_pct / 100) - 1) * 100


def _money(x: float) -> str:
    return f"${x:,.0f}"


def _pct(x: float) -> str:
    return f"{x:+.1f}%"


def warnings(score: list, journal: list, state: dict, enabled: bool, equity: float | None = None,
             prices: dict | None = None) -> list:
    """Plain-English guardrail warnings. Empty list = nothing to worry about."""
    out = []
    if not enabled:
        out.append("The bot is switched OFF (enabled: false). It is not trading.")
    if score:
        last = score[-1]
        gap = gap_vs_spy(float(last["bot_pct"]), float(last["spy_pct"]))
        if gap <= -STOP_GAP_PCT:
            out.append(f"STOP RULE HIT: {abs(gap):.1f}% behind SPY (limit {STOP_GAP_PCT:.0f}%).")
        elif gap <= -STOP_GAP_PCT / 2:
            out.append(f"{abs(gap):.1f}% behind SPY: over halfway to the {STOP_GAP_PCT:.0f}% stop rule.")
        if last.get("note", "").strip():
            out.append("Note from the run: " + last["note"].strip())
    weeks = sorted({j["date"] for j in journal})
    failed_weeks = [d for d in weeks if any(j["date"] == d and j["status"] != "filled" for j in journal)]
    if failed_weeks and failed_weeks[-1] == (weeks[-1] if weeks else None):
        bad = [j["symbol"] for j in journal if j["date"] == weeks[-1] and j["status"] != "filled"]
        two = len(weeks) >= 2 and weeks[-2] in failed_weeks
        out.append(("Orders failed two weeks in a row (stop rule): " if two else "Some orders did not fill: ")
                   + ", ".join(bad))
    fills = [float(j["slippage_bps"]) for j in journal if j["status"] == "filled"]
    if len(weeks) >= 4 and fills and sum(fills) / len(fills) > COST_WARN_BPS:
        out.append(f"Fills cost {sum(fills) / len(fills):.1f} bps on average, above the {COST_WARN_BPS:.0f} bps limit.")
    if equity and prices:
        held = {}
        for b in state.get("batches", {}).values():
            for sym, qty in b.get("holdings", {}).items():
                held[sym] = held.get(sym, 0.0) + qty
        for sym, qty in sorted(held.items()):
            if sym in prices and qty * prices[sym] / equity * 100 > BIG_HOLDING_PCT:
                out.append(f"{sym} is {qty * prices[sym] / equity * 100:.0f}% of the account (more than {BIG_HOLDING_PCT:.0f}%).")
    return out


def weekly_message(score: list, journal: list, state: dict, enabled: bool, warn: list) -> str:
    """The after-the-weekly-run summary. Short enough to read on a lock screen."""
    if not score:
        return "Trading bot (paper): no weekly runs recorded yet."
    last = score[-1]
    day = last["date"]
    bot, spy = float(last["bot_pct"]), float(last["spy_pct"])
    gap = gap_vs_spy(bot, spy)
    week = [j for j in journal if j["date"] == day]
    sold = [j["symbol"] for j in week if j["side"] == "sell" and j["status"] == "filled"]
    bought = [j["symbol"] for j in week if j["side"] == "buy" and j["status"] == "filled"]
    costs = [float(j["slippage_bps"]) for j in week if j["status"] == "filled"]
    lines = [f"Trading bot (paper) weekly run {day}, batch {int(last['batch_done']) + 1} of 4",
             f"Sold: {', '.join(sold) if sold else 'nothing'}",
             f"Bought: {', '.join(bought) if bought else 'nothing'}",
             f"Account {_money(float(last['equity']))}: {_pct(bot)} since start vs SPY {_pct(spy)}"
             f" ({'ahead' if gap >= 0 else 'behind'} by {abs(gap):.1f}%)",
             f"Stop rule: {STOP_GAP_PCT + gap:.1f} points of room before the {STOP_GAP_PCT:.0f}% behind-SPY limit"]
    if costs:
        lines.append(f"Trading cost: {sum(costs) / len(costs):.1f} bps per order (backtest assumed {COST_ASSUMED_BPS:.0f})")
    lines.append("Warnings: " + ("; ".join(warn) if warn else "none"))
    if not enabled:
        lines.append("Bot is OFF.")
    return "\n".join(lines)


def daily_message(day: str, equity: float, spy_close: float, state: dict, warn: list) -> str:
    """A one-glance daily snapshot (no trading happens on these days)."""
    start = state.get("start") or {}
    if not start:
        return f"Trading bot (paper) {day}: not started yet."
    bot = (equity / start["equity"] - 1) * 100
    spy = (spy_close / start["spy_close"] - 1) * 100
    gap = gap_vs_spy(bot, spy)
    msg = (f"Trading bot (paper) {day}: {_money(equity)}, {_pct(bot)} since start vs SPY {_pct(spy)}"
           f" ({'ahead' if gap >= 0 else 'behind'} by {abs(gap):.1f}%). Stop rule room: {STOP_GAP_PCT + gap:.1f} pts.")
    return msg + (" Warnings: " + "; ".join(warn) if warn else "")


def load_all(scorecard="data/scorecard.csv", journal="data/journal.csv", state="data/rotation_state.json"):
    st = {}
    if os.path.exists(state):
        with open(state) as f:
            st = json.load(f)
    return _rows(scorecard), _rows(journal), st


def send_telegram(text: str, token: str | None = None, chat_id: str | None = None, opener=None) -> bool:
    """Send text by Telegram. Returns False (and sends nothing) if the token or chat id is missing.
    Never prints the token."""
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text[:4000]}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    try:
        with (opener or urllib.request.urlopen)(req, timeout=20) as r:
            return bool(json.loads(r.read()).get("ok"))
    except Exception as e:  # noqa: BLE001 - report without leaking the token in the URL
        raise RuntimeError(f"Telegram send failed: {type(e).__name__}: {getattr(e, 'code', '')} "
                           f"{getattr(e, 'reason', '')}".strip()) from None


def find_chat_id(token: str | None = None) -> list:
    """After the owner sends any message to their bot, list the chat ids that wrote to it."""
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN")
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20) as r:
        upd = json.loads(r.read()).get("result", [])
    return sorted({str(u["message"]["chat"]["id"]) for u in upd if "message" in u})
