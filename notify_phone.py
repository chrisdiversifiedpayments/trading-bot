"""Send the bot's summary to the owner's phone by Telegram (paper bot only).

    python notify_phone.py                # weekly summary (run right after run_rotation.py)
    python notify_phone.py --daily        # short account snapshot (needs Alpaca paper keys)
    python notify_phone.py --test         # sends a test message
    python notify_phone.py --find-chat-id # after you message your bot, shows your chat id
    add --print to only print, never send

Telegram settings come from env vars TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (see bot/notify.py).
"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from bot import notify
from bot.rotation import load_rotation_settings

args = set(sys.argv[1:])
if "--find-chat-id" in args:
    ids = notify.find_chat_id()
    print("Chat ids that messaged the bot:", ", ".join(ids) if ids else "none yet; send the bot a message first")
    sys.exit(0)

if "--test" in args:
    text = "Trading bot (paper): test message. Phone summaries are working."
elif "--daily" in args:
    from bot.config import api_keys, load_settings
    from bot.rotation import AlpacaBroker

    load_settings()  # refuses anything but paper mode
    b = AlpacaBroker(*api_keys())
    et = datetime.now(ZoneInfo("America/New_York")).date()
    if not b.market_open() and "--force" not in args:
        print("Market closed today; no daily snapshot sent.")
        sys.exit(0)
    score, journal, state = notify.load_all()
    held = {s for bt in state.get("batches", {}).values() for s in bt.get("holdings", {})}
    prices = {s: b.last_price(s) for s in sorted(held | {"SPY"})}
    eq = b.equity()
    warn = notify.warnings(score, journal, state, load_rotation_settings().enabled, eq, prices)
    text = notify.daily_message(str(et), eq, prices["SPY"], state, warn)
else:
    score, journal, state = notify.load_all()
    enabled = load_rotation_settings().enabled
    eq = prices = None
    try:  # live prices only add the "one stock is a big share" check; the summary works without them
        from bot.config import api_keys
        from bot.rotation import AlpacaBroker

        b = AlpacaBroker(*api_keys())
        held = {s for bt in state.get("batches", {}).values() for s in bt.get("holdings", {})}
        prices, eq = {s: b.last_price(s) for s in sorted(held)}, b.equity()
    except BaseException as e:  # noqa: BLE001 - no keys / no network: send without that check
        print(f"(skipping concentration check: {type(e).__name__})")
    text = notify.weekly_message(score, journal, state, enabled,
                                 notify.warnings(score, journal, state, enabled, eq, prices))

print(text)
if "--print" in args:
    sys.exit(0)
if notify.send_telegram(text):
    print("Sent to Telegram.")
else:
    print("NOT sent: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are not set.")
    sys.exit(2)
