# Learnings: read this before any work on the trading bot

Last updated 2026-12-30. LIVE PAPER BOT: weekly top risers, see the last section. Everything below was backtested; numbers are after trading costs unless noted.
"Cautious" cost = 0.05% per fill, "low" = 0.02% per fill. Plan doc with full tables:
https://claude.ai/artifact/BtH4JptKe2Pjh4nGPkkXWn

## Bottom line
2026-12-15: over 10 years with borderline hindsight names removed, only 12-month stock momentum still
beat SPY (16.8% vs 15.0%/yr), and only thanks to 2022. The live top-risers strategy fell to 10.1%. See
"New strategies, 10 years" below. Older note:
Nothing tested so far beats simply holding SPY (11.7%/yr, Jun 2021-Nov 2026, worst drop 24.5%).
Dividend funds gave the smoothest ride (HDV 12.3%/yr, VYM 10.6%, SCHD 9.8%, worst drops 15-17%).
Trading costs decide almost every result.

## Rules for testing (keep doing this)
1. Always include costs; show cautious and low.
2. Tune on one period, judge on a later period the tuning never saw.
3. No survivorship bias: use `research/universes.py` `LARGE_2021` (stocks as they stood in 2021, incl.
   delisted), not today's winners. The 20-symbol list in `config.yaml` made dip-buy look twice as good.
4. Value open positions at the last known price, never a later one (a lookahead bug happened once).
5. Always compare against holding SPY and dividend funds over the same dates.

## Day trading: opening-range breakout (`bot/`, `backtest.py`, `tune.py`, `filter_test.py`)
| Version | Test period | Cautious | Low |
| --- | --- | --- | --- |
| v1 (15m range, 10 trades/day) | Nov 2024-Nov 2026 | -17.0% | -2.8% |
| Tuned (30m range, 2.5x volume, 3/day, 1.5x target, SPY direction filter) | Year 2 (unseen) | -2.9% | +0.1% |
| + sit-out filters (Fed/CPI/jobs days, VIXY > 5% over 20-day avg) | Year 2 | -1.1% | +1.5% |
| Same, 25% of account per trade, 2/day | Year 2 | -3.2% | +2.0% |
| Same, 50% per trade, 2/day | Year 2 | -6.4% | +4.1% |

Why it can't do better: gross edge is ~0.06% per trade; a round trip costs 0.04-0.10%. Buys earned
0.10%/trade gross, shorts only 0.02%. Bigger bets magnify, they don't add edge. Earnings-day skip:
no effect, but only 7 months of Alpaca news existed to test it.

## Swing / other strategies (`research/`), Jun 2021-Nov 2026, 2021 company list
| Strategy | Per year | Worst drop |
| --- | --- | --- |
| Hold SPY | 11.7% | 24.5% |
| Dip-buy (RSI(2) < 10 above 200-day avg, exit above 5-day avg or 10 days), low cost | 10.6% | 17.5% |
| Dip-buy, cautious cost | 6.4% | 18.2% |
| Dip-buy with limit entry 1% below close | 5.2% (unstable: 2.3% then 9.0%) | 14.5% |
| Dip-buy + idle cash in SPY | 5.6% (bot is ~86% invested; SPY churn costs) | 24.8% |
| Monthly momentum, top 5 | 3.4% | 42.0% |
| Pairs trading (12m pick / 6m trade) | -2.1% | 14.5% |
| Grid, day-only, index funds (Y1 / Y2) | -3.0% / -1.7% | 4.8% |
| Grid, multi-day, index funds (Y1 / Y2) | +9.0% / +2.1% vs hold +11.7% / +6.6% | 25.0% |

## Combined setups (`research/combo_test.py`), core = 50% SPY + 50% VYM, monthly rebalance
| Mix | Jun 2021-Nov 2026 (cautious / low) | Nov 2024-Nov 2026 (cautious / low) | Worst drop |
| --- | --- | --- | --- |
| SPY only | 11.7% | 10.5% | 24.5% / 18.7% |
| Core funds only | 11.3% | 11.0% | 19.6% / 16.5% |
| 80% core + 20% dip-buy | 10.4% / 11.3% | 9.0% / 10.0% | ~17% |
| 80% core + 10% dip + 10% day bot | n/a | 9.8% / 10.5% | 13.4% |
| 25% core + 75% dip-buy | 7.6% / 10.8% | 3.2% / 6.4% | ~17% |
| 25% core + 37.5% dip + 37.5% day bot | n/a | 3.2% / 5.8% | 9.4% |
Adding bots lowers the worst drop a little but also lowers return. More bot money = less return.

## Risk level 75/100 (owner, 2026-11-26)
Config now: 1.5% risk/trade, 25% max position, 5 positions, 4% daily / 8% weekly cap, still no
borrowing, paper only. Day bot Y2: -4.0% cautious / +3.5% low, worst drop 9.6% (was -1.1% / +1.5%, 3.1%).
Y1: -6.3% / +0.7%. Higher risk magnifies swings, it does not add edge.

## Options (checked 2026-11-26)
Alpaca supports options trading on paper via API. Option-income funds as a proxy for selling options,
Jun 2021-Nov 2026: JEPI 7.6%/yr (worst drop 13.7%), XYLD 6.9%, QYLD 6.8% vs SPY 11.7%.
SPY weekly options test (`research/options_test.py`, Feb 2024-Nov 2026, Alpaca daily option closes,
fills worsened by 5% of option price, held to expiry). SPY hold = 14.9%/yr, worst drop 16.8%:
| Strategy | Per year | Worst drop | Winning weeks |
| --- | --- | --- | --- |
| Sell weekly put 2% below (cash-secured; cash interest not counted) | 5.2% | 6.5% | 92% |
| Covered call 2% above | 10.7% | 15.5% | 59% |
| Buy ATM calls in uptrends, 5% of account/week | -17.4% | 48.3% | 37% |
| Buy ATM puts in downtrends, 5%/week | -3.7% | 35.4% | 29% |
Selling options = smoother, less return. Buying short-dated options lost badly (time decay + spreads).
Not yet tested: 0DTE day-trading options (needs minute option data).

## Top movers (`research/movers_*.py`, 2021 large-company list), added 2026-11-26
- Day-trade the 10 biggest opening movers (with or against the move), Jun 2021-Nov 2026: -7% to -26%/yr
  cautious, -14% to +0.2% low. Gross edge ~0; 10 trades/day pay costs 10x.
- Breakout bot on only the 10 movers (minute data): Y1 -18.2% / -12.2%, Y2 -14.2% / -7.9% (cautious / low).
- Buy & hold the 5 biggest UP movers, rolling (`movers_hold.py`): best setting picked on Jun 2021-Dec 2023
  was "movers over the past month, hold 1 month": 24.2%/yr first half, 35.8% second half (SPY 6.4% / 16.8%).
  BUT very sensitive to which day of the month you rebalance: across 11 start days, first half -1.2% to
  24.7% (median 6.9%), second half 8.8% to 41.4% (median 26.2%). Drawdowns only measured monthly
  (understated). Second half rode the 2024-26 AI winners. Most promising lead so far; needs staggered
  rebalancing (split money into 4 weekly tranches) and paper trading before trusting it.
- Data caution: some IEX daily bars show huge one-day jumps (e.g. MRNA +177% on 2026-08-19) that may be
  glitches; dropping every name with a >25% day gave 13.2% / 36.5% for the same setting.

### Top-5 risers in 4 weekly batches (`research/movers_tranches.py`), daily-valued drawdowns
| Period | Strategy cautious / low | Worst drop | SPY | SPY worst drop |
| --- | --- | --- | --- | --- |
| Jun 2021-Nov 2026 | 20.2% / 21.1% | 34.3% | 11.6% | 24.5% |
| Jun 2021-Dec 2023 | 16.2% / 17.1% | 34.3% | 6.4% | 24.5% |
| 2024-Nov 2026 | 26.7% / 27.6% | 23.0% | 16.8% | 18.7% |
Neighbouring settings all beat SPY too (top 3: 26.6%, top 10: 13.7%, look 10d: 15.9%, look 42d: 12.7%,
hold 10d: 19.7%, hold 42d: 13.4%), always with bigger worst drops (33-39%). Dropping every name with a
>25% one-day move: 15.1% (5.4% in 2021-23, 25.8% in 2024-26). First strategy to beat SPY in a fair test;
it is concentrated (5 stocks) and riskier. Only trades weekly, so it can run on a scheduled job.

### 10-year check (`movers_tranches.py --since2016`, 2016 company list `LARGE_2016`, Alpaca SIP data)
SIP daily data goes back to 2016-01-04 on the free plan. MON and EMC tickers were reused after their
buyouts: series cut at 2018-06-06 and 2016-09-06.
| Period | Strategy (cautious) | Worst drop | SPY | SPY worst drop |
| --- | --- | --- | --- | --- |
| Feb 2016-Nov 2026 | 16.1% | 31.6% | 14.7% | 33.8% |
| 2016-2020 | 13.3% | 31.6% | 16.7% | 33.8% |
| 2021-Nov 2026 | 15.1% | 35.8% | 13.1% | 24.5% |
Beat SPY in 7 of 11 calendar years (lost 2016, 2017, 2019, 2021); most of the edge came from 2020 and
2023. Neighbours over 10 years: top 3 18.3%, top 10 15.0%, look 42d 16.2%, hold 42d 16.3%.
Verdict: a small edge (~1-4 points/yr) over a decade, not the ~9 points the 2021-26 test suggested.
Monthly turnover means short-term capital gains tax in a taxable account, which could erase that edge;
better suited to an IRA. Note: the same strategy on the 2016 list earned 15.1% for 2021-26 vs 20.2% on
the 2021 list, so the stock list matters a lot.

## New strategies, 10 years (`research/strategies_2016.py`, `research/momentum_check.py`), added 2026-12-15
Data: `research/fetch_daily_2016.py` (SIP daily, dividends included, 2016 + 2021 lists + funds). Signal at
the close, trade at the next open, idle money in BIL (T-bills). Textbook settings chosen before looking.
Cells: yearly % / worst drop %, cautious cost (low cost adds 0.1-0.3 pts except where noted).
| Strategy | Feb 2016-Nov 2026 | 2016-2020 | 2021-Nov 2026 | 2022 |
| --- | --- | --- | --- | --- |
| Hold SPY | 15.0 / 33.8 | 16.8 / 33.8 | 13.8 / 24.5 | -19.2 |
| SPY, T-bills below 200-day avg (monthly / daily check) | 8.7 / 25.1, 10.6 / 19.6 | 10.1, 10.9 | 7.6, 10.7 | -17.3, -13.9 |
| Asset rotation SPY/QQQ/TLT/GLD/IEF: best 1 12-mo / best 2 6-mo / best 2 3-mo | 14.3 / 26.7, 9.7, 9.9 | 10.4, 7.1, 9.0 | 17.4, 11.7, 10.5 | -9.6, -8.5, -3.0 |
| Sector leaders, top 3 sector funds (3 / 6 / 12-mo) | 12.5, 9.4, 12.5 (DD ~30-32) | 10.7, 9.9, 8.8 | 13.9, 9.3, 15.4 | +7.3, +10.5, +7.0 |
| Sector leaders + 200-day filter | 5.1 / 22.6 | 4.9 | 5.6 | -4.1 |
| Low-volatility stocks (20 / 10 calmest) vs USMV fund 10.8 | 11.6 / 30.4, 11.9 / 28.5 | 13.4, 16.6 | 10.6 (DD 14.9), 8.6 | +3.2, -2.6 |
| Nearest 52-week high (10 / 20 stocks) | 11.4, 14.2 | 18.7, 19.0 | 6.1, 10.8 | -1.8, +2.1 |
| Turn of month (SPY last day to day 3) | 3.4 / 11.7 (low cost 4.9) | 3.1 | 3.7 | +2.3 |
| Overnight only (buy SPY at close, sell at open) | -14.6 (low cost -0.7; no cost 9.8) | | | |
Trend filters and turn-of-month cut drops but cost far more return than they save. Sector leaders and
low-vol held up in 2022 but trail SPY over 10 years. Overnight: 504 fills/yr, costs kill it.

### Hindsight check (important): some 2016-list names may be there because we know they won
NVDA, TSLA, AVGO, NFLX, PYPL, ADBE, CRM were borderline-size in early 2016. Removing them:
- LIVE bot strategy (top-5 1-month risers, 4 batches): 16.0% -> 10.1%/yr (2016-20 4.7%, 2021-26 9.8%),
  below SPY 14.7%. Removing only NVDA+TSLA: 11.6%. Its 10-year edge depends on those names.
- 12-month momentum (top 10 by 12-month return skipping the last month, 4 weekly batches): 22.9% ->
  16.8%/yr, still above SPY 15.0% in both halves (17.3 vs 16.8 incl. 2016 in SPY; 16.1 vs 13.8), worst drop
  30.4% vs 33.8%, 2022 +14.9% vs -19.2%. BUT by calendar year (hindsight removed) it beat SPY only 3 of 10
  years (2017, 2022, 2026); the 10-year edge is mostly from dodging 2022.
12-month momentum neighbours (all names): top 5 27.2 (DD 35), top 15 20.9, 6-mo look 18.6, 9-mo 20.9, no
skip 22.7, trade day 3/7/10/15 before month end 22-25. Fair 2021 list, 2022-Nov 2026: 25.4% (DD 23.3) vs
SPY 10.5%; 2022 -1.7% vs -19.2%.
Top-risers + "cash when SPY below 200-day avg" (`movers_tranches.py --trend 200`): 2022 -1.8% vs -13.6%,
but 10 years 13.5% vs 16.0% (missed the 2020 rebound). Not adopted. No live setting was changed.
Verdict: 12-month momentum is the most robust stock-picking lead so far (survives the hindsight check,
the live bot does not), but its edge is lumpy.
Owner's choice 2026-12-16: track it alongside, NO trades. `bot/shadow.py` (run from `run_rotation.py`
each Tuesday) keeps a pretend $100k in 4 batches of top 10 by 12-month-skip-1-month return, 2021 list,
split/dividend-adjusted closes, 5 bps per fill; results in `data/shadow_scorecard.csv`. Picks if run on
2026-12-15: MRNA MU TXN TGT INTC MRK CVX AMGN XOM KO (backtest data agrees). First real entry 2026-12-22.

### Monthly re-check, 2026-12-22 (fresh SIP data through 2026-12-21, cautious cost, settings unchanged)
| Company list | Period | Top-risers / worst drop | SPY / worst drop |
| --- | --- | --- | --- |
| 2016 list | Feb 2016-Dec 2026 | 16.3% / 31.6% | 14.9% / 33.8% |
| 2016 list | 2016-2020, then 2021-Dec 2026 | 13.3%, 15.5% | 16.7%, 13.4% |
| 2016 list, 7 hindsight names removed | Feb 2016-Dec 2026 | 10.4% / 37.4% | 14.9% / 33.8% |
| 2016 list, 7 hindsight names removed | 2016-2020, then 2021-Dec 2026 | 4.7%, 10.2% | 16.7%, 13.4% |
| 2021 list | Jun 2021-Dec 2026 | 20.5% / 33.8% | 11.9% / 24.5% |
Same picture as before: a small edge on the full list that disappears without the hindsight names. No new
settings were tried, so there is no basis for a change. Next re-check due late January 2027.

## Signals researched (not all tested yet)
- Political headlines: Alpaca news (free, history from ~Apr 2026 only on this account). Use as a pause rule.
- Crowd mood: ApeWisdom / Reddit API (free, little history) -> record during paper trading.
- Insider buying: SEC EDGAR Form 4 (free, filed within 2 business days). Needs a contact email: ask the owner.
- Congress trades: Quiver $30/mo, filed up to 45 days late -> not useful for day trading.
- Truth Social instant feed: $60-100k/month -> out.
- Options flow needs paid real-time data; short interest and 13F are too slow.

## Open items
Always-on server for paper trading (owner must sign up, ~$5-10/mo), nightly email report card, dividend-capture test, proper earnings calendar, insider/sentiment tests.
Paper trading only; never add live keys or the live Alpaca host without the owner's explicit go-ahead.

## Live paper bot: weekly top risers (started 2026-11-27)
What runs: `run_rotation.py` / `bot/rotation.py`, settings in `rotation.yaml`. Each week one of 4
batches (25% of the paper account each) sells its stocks and buys the 5 stocks from the 2021 list that
rose most over the last 21 trading days, so each pick is held about 4 weeks. Same as the 10-year test
(16.1%/yr vs SPY 14.7%). Orders: market orders, fractional where allowed, no borrowing.
Fix 2026-12-29: sells now round share counts DOWN (rounding up got the CMCSA sell rejected). If a sell
fails, the batch now remembers the unsold shares and the cash raised (`pending_cash`) and stays next in
line, so running again finishes it. Batch 0's saved state was repaired by hand to match the account.
Records: `data/journal.csv` (every order, with fill cost in bps), `data/scorecard.csv` (account vs SPY
each week), `data/rotation_state.json` (what each batch holds). Review rules: `docs/REVIEW_RULES.md`.
Dry run 2026-11-26 picked CHTR (+40% in 21 days), LOW, CMCSA, TGT, DIS.

| Week | Batch | Picks | Account since start | SPY since start | Avg fill cost (bps) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-01 (wk 1) | 0 | CHTR, DIS, CMCSA, LOW, TGT (same as 11-26 dry run) | 0.0% (start, $100,000) | 0.0% (start, SPY 732.92) | 1.6 avg (range -12.7 CHTR to +15.1 TGT) vs 5 assumed | First live run. All 5 market orders filled, about $25k in batch 0; the other $75k stays cash until batches 1-3 buy over the next 3 Tuesdays, so the bot will trail SPY in a rising market (and lead in a falling one) until then. Fills cheaper than the backtest assumed. No setting changed (no live data yet, max 1 change/month). Stop rules not hit. Setup note: the run needed `pip install -r requirements.txt` first (alpaca-py was missing). |
| 2026-12-08 (wk 2) | 1 | CHTR, CSCO, DIS, TGT, IBM (CHTR, DIS, TGT also held in batch 0) | +1.48% ($101,476) | -1.61% (SPY 721.14) | 6.8 avg this week (range 1.5 DIS to 18.7 CHTR); 4.2 avg over all 10 fills so far, vs 5 assumed | Batch 1 bought about $25k from cash, nothing sold (batch 1 was empty). Bot is about 3.1 points ahead of SPY, mostly because batch 0 rose about 6% while SPY fell, and because half the money is still cash in a falling week. Overlap: 3 of 5 picks repeat batch 0, so CHTR, DIS and TGT are now about 10-11% of the account each across the two batches (concentration to watch as batches 2-3 buy). CHTR fills cost the most both weeks (18.7 and -12.7 bps): small sample. No failed orders, no odd prices. No setting changed (2 weeks of live data is luck; no backtest reason). Stop rules not hit. |
| 2026-12-15 (wk 3) | 2 | CHTR, CSCO, DIS, IBM, META (META new; CHTR, CSCO, DIS, IBM repeat batch 1) | -1.06% ($98,943) | -4.84% (SPY 697.43) | 1.1 avg this week (range -6.4 CHTR to +5.9 CSCO); 3.2 avg over all 15 fills so far, vs 5 assumed | Batch 2 bought about $25k from cash, nothing sold (batch 2 was empty); about $25k cash left for batch 3 next week. The account lost about 2.5% this week but SPY lost about 3.3%, so the bot is now about 3.8 points ahead of SPY since the start (part of that lead is still the cash cushion in a falling market). Concentration is growing: CHTR about 16% and DIS about 15% of the account (each held in 3 batches), CSCO and IBM about 10% each. Losers so far: LOW and TGT about -8%, IBM -3.5% (fell about 7% since its week-2 buy). No failed orders, no day moves over 25%, no missing data. No setting changed: 3 weeks of live data is luck, no backtest reason, and the monthly movers re-check is due once the 4 batches are full. Stop rules not hit (bot ahead of SPY, all orders filled). |
| 2026-12-22 (wk 4) | 3 | CSCO, CHTR, IBM, MRNA, META (MRNA new; the other 4 repeat batch 2) | +1.15% ($101,152) | -0.20% (SPY 731.48, prior close); about -0.95% at SPY 725.98 just after the trades | 5.2 avg this week (range 1.4 META to 11.0 MRNA); 3.7 avg over all 20 fills so far, vs 5 assumed | Batch 3 bought about $24.7k with the last cash, nothing sold (batch 3 was empty). All 4 batches are now full and cash is about $250, so the cash cushion that helped in the falling weeks is gone: comparisons with SPY are like for like only from here. SPY rebounded about 4.9% this week and the bot rose about 2.2%, so its lead shrank from 3.8 to about 1.4 points (about 2.1 using same-time SPY). Concentration: CHTR is 20.3% of the account (held in all 4 batches), CSCO 15.7%, IBM 15.1%, DIS 14.8%, META 10.3%; the top 4 are about two thirds. The bot has no per-stock cap, and adding one needs the owner. Losers: LOW -9.5%, TGT -8.2%. Best: CSCO +6.1%, META +4.8%. No failed orders. No price data for ATVI, TWTR, WBA (no longer trading, harmless). No >25% one-day move in a pick. Shadow momentum tracker started today at $100k, first batch MRNA MU TGT TXN INTC CVX XOM GILD KO AMGN: shadow -0.01% vs live bot 0.0% vs SPY 0.0% since 2026-12-22. Monthly re-check done (see "Monthly re-check, 2026-12-22"). No setting changed: no backtest supports one. Stop rules not hit. |
| 2026-12-29 (wk 5) | 0 | Picked CSCO, AVGO, CHTR, MU, META but NOT bought (one sell failed, see notes) | +3.88% ($103,880) | +0.77% (SPY 738.58, prior close); about +0.41% at SPY 735.95 just after the trades | 4.3 avg this week over 4 filled sells (range 1.9 TGT to 10.8 CHTR); 3.8 avg over all 24 fills so far, vs 5 assumed | INCOMPLETE WEEK. First week with sells. Sold batch 0's CHTR (+24.0% since bought), DIS (+3.1%), LOW (-8.0%), TGT (-6.1%): $20,647 back, net gain about $647. The CMCSA sell was REJECTED by Alpaca (error 40310000): `sell()` rounds to 6 decimals and rounded UP to 195.770948 shares when 195.770947533 were held. Because one sell failed, the bot skipped all buys as designed. Left over: $20,897 cash (about 20% of the account) and 195.77 CMCSA shares (about $5,380, up 7.6%). Second bug: `rotation_state.json` now shows batch 0 as empty, so it has forgotten the CMCSA shares and the sale money, and batch 0 would never buy again without a repair. The rounding bug can hit any future sell. Failed-order weeks in a row: 1 (stop rule is 2). Bot is about 3.1 points ahead of SPY. Concentration: CSCO 15.9%, CHTR 15.1%, IBM 14.7%. No >25% one-day move in a holding. Shadow momentum since 2026-12-22: shadow +0.12% vs live bot +2.69% vs SPY +0.97%; this week's shadow picks MRNA MU TGT TXN INTC CVX AMGN GILD KO DE. No setting changed: no backtest supports one, and this is a code bug, not a settings problem. Stop rules not hit. |
| 2026-12-30 (wk 5, finished) | 0 | CSCO, AVGO, CHTR, MU, META (AVGO, MU new) | +4.33% ($104,327) | +0.46% (SPY 736.27 prior close, 736.26 just after the trades) | 2.9 avg over today's 6 fills (range 0.0 to 7.2 MU); 3.6 avg over all 30 fills so far, vs 5 assumed | Owner approved merging the rounding fix (PR 5) and finishing Tuesday's batch. Sold CMCSA (+7.6%), bought about $5,203 of each pick, all filled; cash is now about $263. Used Tuesday's picks, which the owner had approved; by 12-30 the ranking had swapped MU for IBM. Batch 0's first full cycle: +$1,027 on about $25,000 (+4.1%), mostly from CHTR (+24%). Failed-order weeks in a row back to 0. Concentration: CSCO 21.2%, CHTR 19.8%, IBM 14.8%, META 14.7% (about 70% in four stocks; no per-stock cap exists, adding one needs the owner). Millionths of a share of LOW and CMCSA remain from rounding, harmless. No setting changed. |
