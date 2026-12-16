# PDH/PDL strategy – tested additions

**8 Dec 2026: Addition 1 (range-high rejection PE) ADDED to the bot (pdh_engine.py, setup `srRej`).**
Exact definition: mother day = DL[i-2], else DL[i-3] (first one whose high-low range contains every later close up to yesterday); levels = its high AND low, skipped if within 15 pts of PDH/PDL; srRej uses the nearest level above the 15m close, only when no other setup fires.
Verified: JS on Dhan 2023-26 = 4642 pts / 275 trades; Python port = JS on 2015-22 data, 594/594 trades identical.
Addition 2 (multi-day-high false break) is still NOT in the bot.

Data: Dhan NIFTY 50 3-min, Jan 2023 – 8 Dec 2026 (1,030 days). Same engine/exits as the bot
(15m signal, 3m entry, BE at 1R, +1R lock at 2R, 3R target, 1-hr time stop, 3:15 exit, -250 month stop, 5 pts cost/lot).

## Addition 1 – Range-high rejection PE
- Consolidation range: a "mother day" M (2–3 days back) whose range contains the CLOSES of every day after it.
- Level = M's high (and low, unused). Skip if within 15 pts of PDH/PDL.
- Signal (same as rejH): 15m high within 50 pts of the level, close below it, red candle, high >= previous 2 highs. Then 3m entry.

## Addition 2 – Multi-day high false break PE
- MH = highest high of days i-2..i-5 (ignored if not above PDH or within 15 pts of it).
- Signal: an earlier 15m candle today closed above MH, and now a red 15m candle closes back below MH. Then 3m entry.

## Results (25k-scaled points, 1 lot, after costs)
| | 2023 | 2024 | 2025 | 2026 | Total | DD | trades |
|---|---|---|---|---|---|---|---|
| Base PDH/PDL | 193 | 1686 | 573 | 1896 | 4348 | -392 | 262 |
| + Range-high only | 177 | 1775 | 743 | 1947 | 4642 | -397 | 275 |
| + Multi-day-high only | 218 | 1805 | 578 | 1896 | 4497 | -392 | 268 |
| **+ Both** | **202** | **1894** | **749** | **1947** | **4792** | **-397** | **281** |
Real NIFTY points: 3965 -> 4368. Loss months 11 -> 12 of 48. Oct/Nov 2026: 375/567 -> 574/567.

## Tested and rejected (4 years)
- 15m S/R zone bounce / break / rejection (only 4+ touch rejection looked good on 2 yrs, failed on 4 yrs)
- Daily-candle S/R zones (all variants)
- Range-low reclaim CE, range break CE/PE, multi-day-low false break CE
- Gap-up + PDH hold CE (caught 8 Dec +142 but 4-yr total fell to 4236)
- Swing stocks (NIFTY 100, breakout & RSI-2 dip): no edge after costs

## 9 Dec 2026 – research (NOT in bot)
Data now in repo: data/nifty3m.csv.gz (Angel 3m, Sep 2022→), data/nifty5m.csv.gz (Angel 5m). Old 2015–Feb 2023 3m = local d3.json (Dhan).
Bot strategy on Angel 3m 2023–26: 4521 pts (Dhan: 4642).

**Old years check (2015–22): current bot = −644 pts (2023–26 +4521).**
Per setup old / new: rejFC +1227/+1708, srRej +369/+246 (robust, both PE) | rejH −1108/+715, brkUp −505/+871, bncH −315/+327, bncL −313/+654 (only work in 2023–26).
CE mirrors tested: bncFC old +472 / new −187, srBnc +245/−281 → rejected.

**SAVED IDEA – adaptive regime rule (user said: save, do NOT add until told):**
Each month: if the 4 "regime" setups (rejH, brkUp, bncH, bncL) made >0 pts in the last 12 months (shadow run of full strategy), run all 6 setups; else run only rejFC+srRej.
12 yrs: full 3876 (dd −1325) | core only 3465 (dd −979) | ADAPT N12 5692 (old +1229, new +4462, dd −873, 8/12 yrs +). N=3/6/9 also better (4371–5519). Needs bot to read 12+ months history (data/nifty3m.csv.gz + Angel).

Rejected 9 Dec: 15m & 5m double top/bottom, HH/LL, pullback (gross ≈ 0, cost −5/trade); opening-range (first 15m) level bounce/reject/flip; prev-week H/L, 500 round numbers, prev-day close levels (only prev-week-high breakout CE slightly + both periods: +130/+70, tiny).

## 10 Dec 2026 – GAP-DOWN PE candidate (saved, NOT in bot)
Rule: first 15m candle entirely below PDL (gap down). Later 15m close below first-candle low (prev 15m close was >= it) → PE at that close, before 13:00. One trade/day.
SL: middle of first candle, or signal candle high+5 (both fine). Exit: hold to 15:12 or 3R target. SL at first-candle HIGH (far) fails in 2015–22.
12 yrs (Dhan 3m 2015–22 + Angel 3m 2023–26): 26/36 SL/target/time variants positive in BOTH periods. e.g. SL mid, EOD: 125 trades, old +2220, new +460; SL candle-high, EOD: old +3073, new +536.
~10 trades/year. 36 of 125 days already have a bot trade. Bot 3876 → +1198 if only taken on non-bot days, +2680 if all.
Gap-UP CE mirror: inconsistent (new −528..−703) → rejected.

## 10 Dec 2026 – big-day analysis (saved, NOT in bot)
Pivot test (14k 5m pivots 2023-26): turning points are NOT closer to PDH/PDL, prev-day swings, 1st-15m H/L, round 100s, open/PDC than random prices → levels are not reversal magnets.
Big-day predictors (consistent 2015-22 and 2023-26): first-15m range / 20-day avg day range > 0.6 → 51-57% big days (vs 14% when <0.2); open below PDL → bigger days; open above PDH → smaller; last-3-day vol high → bigger; NR4 'calm before storm' = no effect; weekday = no effect.
Bot trades on "A+ days" (f15 range >0.6×avg OR open below PDL): 171 trades, avg +18.4, old +1835 / new +1305, + in 10/12 yrs. Other days avg +1.1 (old −2479, new +3215).
IDEA (not applied): 2 lots on A+ days, 1 lot otherwise → 12y 3876 → 7016 pts, trade-level dd −1556 → −1369.

## 10 Dec 2026 – combined test of the 3 saved ideas (NOT in bot)
12 yrs (2015–Feb22 Dhan 3m + 2023–26 Angel 3m), pts 25k-scaled after costs, monthly stop −250 on 1-lot basis:
NOW 3876 (old −644 / new 4521, monthly dd −1325, 7/12 yrs +)
+adaptive 5692 (1229/4462, dd −873) | +gapPE (SL mid, 3R) 5136 | +A+ 2 lots 7016 (dd −1364) | adaptive+gap 6624 (dd −1006)
ALL THREE 10917 (old 4486 / new 6430, dd −1231, 8/12 yrs +; losing yrs 2016 −70, 2017 −455, 2019 −76, 2023 −218)
Caveat: all three ideas found on the same 12 years (in-sample).

## 10 Dec 2026 – ADDED TO BOT (user asked): adaptive rule + gap-down PE + A+ 2 lots + strike by days-to-expiry
Engine is causal (gap trade blocks later bot trades while open; checked live bar-by-bar == batch, 259 trades 2023-26).
12 yrs: old setting 3876 reproduced; new 1 lot 8147 (dd −911, 10/12 yrs +); with A+ 2 lots 13962 (dd −1234).
Strike: Wed ITM100, Thu ITM150, Fri/Mon/Tue ITM200 (calendar days to nearest expiry ≥6 / 5 / ≤4). Not tested on real option prices yet.
Bot fetches 420 days of history at start (for the 12-month rule): ~40-50 s extra at start. Workflow/cron unchanged.

## Video trader lot-size (10 Dec, 4 videos)
- Trades seen: 7 lots +30 prem; 10 lots +30; 10 lots -15 (1h-low break only); 20 lots +30 (trendline+reversal+EMA+RSI, right after the loss); 22 lots +15.
- Rule guess: more confirmations (zone + trendline + EMA9 + RSI50) -> double lots; also doubled right after a loss.
- Test lotsize_confirm.py (5m, 2022-09..2026-12, levels PDH/PDL/3-day H-L/1st-hr H-L, EMA9 break, cost 4):
  SL15/T30: conf0 win 31.6% avg -4.8 | conf1 32.6% -4.4 | conf2 34.4% -3.5 | conf3+ 38.9% -1.6 (247 tr). All negative after cost.
  SL15/T20, SL10/T20, SL20/T40: same picture. More confirmations = slightly better, never positive.

## Sideways 5m strategy (video-trader rules + sideways filter) — 2023-01..2026-12-09 (Angel 5m)
- Rules: level reject/bounce (5-day H/L, PDH/PDL, Yday 1hr H/L, today 1hr H/L) + EMA9 cross + RSI50 cross + candle colour; after 9:45; SL signal candle +3; TG 30; max 3/day; only if |5-day move| < 1.5%. Cost 4.
- Result: 988 trades, 10/48 months positive, total -5,640 pts (2 lots ≈ -₹4.77L). Every year negative. Price-scaled version also -5,189.
- Without sideways filter: -7,981. Oct-Dec 2026 positive was luck/regime. REJECTED.

## Q4-2026 5m move study (q4_moves.py, q4_ideas.py, ideaA_old.py) — 25k-scaled pts, cost 4
- 135 legs >=70 pts Oct-Dec: 60 start in 9:xx, 46 start right at open; many begin with 15m H/L break.
- Ideas (Q4 Oct/Nov/Dec | 2023-26 total):
  A 1hr range break (first 5m close beyond 9:15-10:15 H/L, after 10:15, before 14:00), SL=1hr mid, hold to 15:15:
     +250/+1009/-386 | +927 (3/4 yrs +, 25/48 months). 2015-22: +8,685 (6/8 yrs +, 2016/17 neg). ~41% win, ~+3.7 pts/trade. CANDIDATE.
  B 15m ORB hold: +671/+1199/-500 | -1,342.  C strong first 15m follow: +424/+971/-196 | +315.
  D 1hr break TG 2R: +392/+763/-386 | -1,219.  E 14:00 reversal: -140/-4/0 | -3,031.
- Sideways filter on A not consistent on 2015-22 (2020 neg) -> use unfiltered.

## Bot + 1hr breakout (A) combined, 2016-02..2026-12-09 (bot_plus_1hr.py; 25k pts, 1 lot base, cost 5)
- Bot only: 674tr +11,881, maxDD -1,330, worst month -555, +years 9/11.
- A only: 2,336tr +11,605, maxDD -2,522, +years 7/11; strong 2018-22, weak recently (2025 -589, 2026 -167).
- Both (all): +23,486, maxDD -2,394, worst month -1,087, +years 8/11. A only on no-bot days: +17,318, DD -3,163.
- Not added to bot (waiting for user).

## First 5m candle H/L break (user idea, 11 Dec) — first5m_break.py (25k pts, cost 4, entry next open after first close beyond)
- Dec 2026 (8 days): quick break (by 9:25) in 1st-candle colour = 02,03,08 all ran 119-247; late/opposite-colour breaks failed (01,04,07,09).
- 2023-26 hold to 15:15, SL other side: any break -3,638; quick break +1,214; quick+colour +39; quick+colour+1st<80 +1,067. Fixed TGs all negative.
- 2015-22: any break +13,372; quick+colour +3,708 (6/8 yrs). Regime change: plain break worked old years, not now.
- Verdict: quick+colour ≈ +3 pts/trade over 12 yrs, ~0 in 2023-26. Not tradable alone.

## User's first-5m-candle method (his 5 marked trades, 11 Dec) — first5m_user.py  *** PROMISING ***
- His trades: 30-Nov L, 1-Dec S (SL), 2-Dec S, 3-Dec S, 8-Dec L -> 4/5 target. SL just beyond broken 1st-candle level, TG ~3R.
- Rule tested: 1st 5m candle H/L; first 5m close beyond (by 11:00); WAIT for retest back to level+10 (within 30 min, not through SL);
  SL = level -/+5 (25k pts) => risk ~15; TG 3R; exit 15:15. Fill-bar target ignored (no look-ahead).
- RETEST 3R: 2023-26 361tr +1,113 (4/4 yrs) | 2015-22 762tr +2,046 (6/8).
- RETEST 3R + quick (break by 9:25) + colour: 2023-26 153tr 45% win +1,161 (4/4) | 2015-22 292tr +1,630 (7/8). 31/44 months +, worst month -89.
- Immediate entry (no retest) loses everywhere. Retest is the key.
- Next: check overlap with bot rejFC, then decide.
- Bot + FC retest (quick+colour, 3R), 2016-02..2026-12-09 (bot_plus_fc.py, 3m->5m data, 1 lot units):
  FC only 410tr +1,680, maxDD -250, worst month -100, +years 10/11 (~+4 pts/trade).
  Bot only +11,881 DD -1,330 | Bot+FC +13,561 DD -1,188 worst month -541, +years 10/11. Only 4 time-overlaps; 79 FC days are also rejFC days.
  FC without quick/colour: +1,258, 8/11 yrs -> keep filters.

## Gap reclaim (11 Dec: gap-down below PDL, rallied back above PDL +150) — gap_reclaim.py, 2014-2026, 25k pts, cost 5
- CE (open<PDL, first 15m close back above PDL by 13:00): 148 trades. Best SL=reclaim candle low-5, TG 2R: +536 but only 7/13 yrs +, +737 from 2024 alone (rest negative). Other SL/TG variants negative.
- PE mirror (open>PDH, 15m close back below PDH): 465 trades, all variants ~0 or negative, 4-5/13 yrs +.
- REJECTED. Not added.

## Gap-up / gap-down strategy (11 Dec) — gap_strats.py, gap_strats2.py, bot_plus_gap.py
- Search 420 combos (gap size, OR15/30, fade/go, SL, exit), 2014-2026: 155 positive in both halves (gap days DO trend after OR break; ORB on all days doesn't).
- Chosen (simple): |gap| >= 0.4% vs prev close; first 3m close beyond 15-min OR (9:15-9:30) before 12:00, either side; entry next open;
  SL = other side of OR -/+3; TG 3R; exit 15:12. UP: 635tr avg +12 (both halves +); DN: 277tr avg +9.9 (both halves +).
- Raw SL avg 139 pts -> DD -4,698. With R<=80 cap (2016-26): 185tr +2,543, DD -921, 7/11 yrs.
  Bot+FC3 +16,920 DD -1,268 -> Bot+FC3+Gap(R<=80) +19,464 DD -1,383, 11/11 yrs. R<=100: +20,693 DD -1,546.
- Not yet added (awaiting user).

## Break+retest family (11 Dec) — retest_family.py, bot_plus_retest.py (3m->5m, 25k pts, cost 5)
- 15m OR (9:15-9:30) break by 10:30 + retest (zone 10, SL lv-+5, TG 3R, wait 60): 1120tr avg +3.3, 15-20 +1493, 21-26 +2229, 11/13 yrs; 23:+577 24:+249 25:+244 26:+46.  *** CANDIDATE ***
- PDH/PDL break+retest: 725tr avg +2.7, 10/13 yrs. 1hr range break+retest: ~0 (rejected). NR7 / inside day: small, ~0 recently.
- Combined 2016-26: Bot+FC3 +16,920 DD -1,268 | +OR15 x1 +20,032 DD -1,359 | +OR15 x2 +23,144 DD -1,488 | +OR15 x3 +26,256 DD -1,684 (all 11/11 yrs).
  OR15 alone x1: +3,112, DD -452, worst month -172, 10/11 yrs. Recommend x2.
- OR15 robustness (or15_robust.py): param changes all stay + (buf/zone/wait/rr/last). BUT cost-sensitive:
  cost 5: +3.3/tr | cost 8: +0.3 | cost5+SLslip3: +1.6 | cost8+slip3: -1.4. Angel native 5m 2023-26 +2.2/tr (3/4 yrs) vs +3.0 resampled.
  FIRST CANDLE same issue: cost5 +4.2 | cost8 +1.2 | cost5+slip3 +2.5 | cost8+slip3 -0.5.
  => small-SL (~15 pt) strategies live or die on real charges+slippage. Decision: measure real costs on live FC trades before adding OR15.

## A+ day breakout (12 Dec; user: 11-Dec 200+ pt rally missed) — aplus_breakout.py
- A+ days (open<PDL or big first 15m) -> 1hr range (9:15-10:15) break 10:15-13:00 either side, SL=1hr mid, TG 3R: 380tr avg +22.6, avg R 110.
- But: 2016-26 total +8,579 of which 2020 = +6,545 (COVID). Ex-2020 +2,034 / 10 yrs, 7/11 yrs +, DD -1,558.
  R cap 150: +2,608 | cap 120: +173 | cap 100: -185 -> edge only from huge-range days.
  Added to Bot+FC3: +25,499 but DD -1,268 -> -2,454, 2017 turns negative. REJECTED (not robust).

## Daily-candle setups (12 Dec) — daily_setups.py, daily_baseline.py (2014-2026, 25k pts, cost 5, no theta)
- NIFTY drift: buy every open & hold to close = -21/day (intraday negative); overnight positive. Any multi-day long looks good in 2020-26.
- Beat baseline: "yesterday closed above day-before high -> buy open, SL yday low, hold 5d" +33.8/tr vs baseline +13.8 (both halves better).
  But 5-day option hold -> theta (~30-40 pts equiv) eats it; not suitable for option buying.
- Intraday ones: NR7 break SL mid 2R +9.6/tr, 11/13 yrs but 2023-26 +26 (flat). Inside day 1d: 2023-26 -142. PDH/PDL daily rejections, 20-day breakout: negative.
- close<PDL sell next day 1d +16.9 ~ baseline sell +13.7 (just intraday drift; bot already PE-heavy).
- REJECTED for the bot.

## Daily trend + daily zones for intraday entries (12 Dec) — daily_trend_filter.py
- Bot trades WITH daily trend (5d close up/down) avg +26.1 vs AGAINST +10.8 (both +). FC mixed (ema20slope: with +18.3 vs against +5.0; 5d no diff).
- Lot sizing: Bot+FC3 +16,920/DD -1,268 (ratio 13.3) | bot x2 with-trend +24,753/-1,973 (12.5) | bot x0.5 against +14,896/-998 (14.9). No real risk-adjusted gain -> not applied.
- Daily swing zones (pivot H/L 40d) + 5m rejection: all variants negative (0-4/11 yrs). REJECTED.

## Overnight CE carry (12 Dec; user: Nov rally came via gap-ups) — overnight.py (25k pts, cost 5, theta per night assumed)
- Nov 2026: overnight gaps +1,290, intraday +1,807.
- Buy CE at ~15:12, sell next day ~9:20:
  close in top 25% of day range: 958tr avg +20.6 (theta 3) / +15.6 (theta 8, 11/13 yrs, 23-26 +1,540) / +11.6 (theta 12) / +8.6 (theta 15, 23-26 -665).
  5d up: theta 8 +12.3 but 23-26 only +342; theta 12 negative recently. top25%+5d up: theta 8 +19.2, 10/13 yrs.
- PE overnight in downtrends: negative (market drifts up overnight). 
- Gap risk: worst nights -1,062, -756, -535 (no SL overnight). Theta is the key cost -> use monthly / far expiry deep ITM.
- Candidate, not added (awaiting user).
- REALISTIC re-test (overnight_monthly.py): decide/enter 15:12 using range up to 15:12, exit 9:21 next day, cost 5 + theta 8.
  CE (top 25%): 2023-26 +2,703, 25/48 months +, every year + (23 +263, 24 +835, 25 +297, 26 +1,308); 2014-26 12/13 yrs +. ~+9.7/trade (half of the 15:30-entry version).
  PE (bottom 25%): 2023-26 -3,572, 12/13 yrs negative. PE+5d down also negative. CE+5d up: 2023-26 +2,256.

## Dec-11 chart study (gap-down -> 9:55 high 25,754 -> pullback 25,633 -> 10:55-12:10 range 25,633-25,711 -> 12:15 breakout, no retest, to 25,950) — dec11_study.py
- R1 midday tight range (10:30-12:00 <0.25/0.35/0.5%) break 12:00-13:30: avg +1.5..+2/tr, 2015-20 negative, 2021-26 positive, 5-8/13 yrs. Thin + regime-dependent. REJECTED.
- R2 gap day: new day-extreme after 12:00 beyond PDL/PDH: negative. REJECTED.
- Gap-reclaim rule would have SL'd on 11-Dec (10:00 entry, SL at 10:15). Retest rules can't catch it (no pullback after 12:15).

## Double bottom / double top + neckline break (12 Dec, from user's 11-Dec chart idea) — double_bottom.py, Angel 5m 2023-01..2026-12-11
- CE double bottom (2 swing lows within 10 pts, 20min-2h apart, neckline >=25 pts, 5m close above neckline, SL brk candle low-5, 3R): 477tr win 28% -2,320, every year negative, 16/48 months +.
- All variants (SL below bottoms, 2R, higher-low only, tol 15) negative. PE double top ~ -1,700 (best variant +27). REJECTED.

## Gap-up -> PDH tap -> dip 30-100 below PDH -> reclaim PDH -> CE (user idea, 12 Dec) — gap_pdh_reclaim.py, Angel 5m 2023-2026
- Counts: 140 gap-ups >=100 from prev close; 105 opened above PDH; 52 touched PDH; dip>=30 below PDH on 40 -> closed back above PDH 18, below 22 (coin flip).
- Trade (5m close back above PDH after 30-100 dip): 14-16 trades in 4 yrs, all variants negative (-200..-260). Mirror gap-down/PDL PE: negative. REJECTED (rare + no edge).

## Intraday drift map + afternoon momentum (12 Dec) — time_drift.py, pm_momentum.py, bot_plus_pm.py
- Drift: 9:15-10:00 down (-18.7 / -8.8; gap-up days -20 / -11.7). After 12-1PM rise >40, 1-2PM continues (+12.7 / +16.3). Falls also continue in PM.
- PM momentum: at 13:00 if last 60 min move >80 -> same side, SL half of move, hold 15:12: 242tr avg +11.6, 15-22 +1,529, 23-26 +1,269, CE & PE both +, 8/12 yrs. Cost 8: still +; cost 10: 6/11 yrs.
- Combined (2016-26): Bot+FC3 +16,920/DD -1,268 (11/11 yrs) -> +PM +19,046/DD -1,598 (9/11 yrs). Risk-adjusted worse -> not added. Keep as candidate.

## First-candle retest on other indices (12 Dec) — fc_other_index.py (fc_engine unchanged, Angel 5m 2023-01..2026-12-11, NIFTY-equiv pts)
- NIFTY 153tr +6.6/tr +1,008 (4/4 yrs). BANKNIFTY 116tr win 49% +8.9/tr +1,028, 4/4 yrs, 32/47 months +, worst month -59. SENSEX 150tr +3.5, 2024 -126 (mostly same days as NIFTY).
- BankNIFTY: 75 trades on days NIFTY had none (+726). Cost 8: +5.9/tr (4/4 yrs), cost 10: +3.9 (4/4 yrs) -> more cost-robust than NIFTY FC.
- BN avg risk 30 BN pts; 1 lot (30) risk ~Rs586; 1 lot 2023-26 +Rs41,006. 3 lots ~ same risk as NIFTY FC 3 lots.
- Only 2022-09+ data (downloader start). CANDIDATE to add.
- NIFTY vs BN first candle (fc_nifty_vs_bn.py, 3 lots each, delta .65): 153 vs 116 trade days, only 41 common (40 same dir, entry <=10 min apart);
  common days: both won 9, both lost 16, split 15 (N Rs+8,647, BN Rs+34,830). Only-N days Rs+107,618, only-BN days Rs+88,189.
  2023-26: NIFTY Rs+1,16,265, BN Rs+1,23,019, total Rs+2,39,285; combined +months 37/48; every year +.

## PDH bot engine (unchanged) on other indices, 2023-10..2026-12 (bot_other_index.py, Angel 3m, Rs with engine lots, delta .7)
- NIFTY 243tr Rs+3,18,306 (30/38 months +). BANKNIFTY 180tr Rs+15,759 (17/38 months +, 2026 Rs-52,710): trades on NIFTY-days +36k, own-days -20k -> REJECTED.
- SENSEX 197tr Rs+1,58,341 but 154 trades = same day+dir as NIFTY (+1.60L), own 43 = -1.7k -> duplicate of NIFTY, adds nothing. REJECTED.

## !!! First candle on 1-MIN data (what live sees) — fc_1m_check.py, fc_confirm5.py (12 Dec)
- 5-min backtest had a bias: a 5m bar touching BOTH retest zone and SL was counted "no trade" (SL checked first). Live you get filled then stopped.
- NIFTY 1-min 2023-26: 213tr win 33% -95 (vs 5m +1,008). 60 extra 1m-only trades = -1,158.
- BANKNIFTY 1-min: 199tr -455 (vs 5m +1,028). 83 extra trades = -1,588.
- Live-safe "5m-confirmed then enter next open": NIFTY & BN strongly negative.
- => First-candle retest has NO real edge. The 12-yr FC results (3m->5m) carry the same bias. Recommend turning FC off.
- Entry at SL level (1-min, fc_at_sl.py): A) same dir deeper retest @lv-5/-10, SL lv-20/25, 3R: NIFTY -1,530..-1,640, BN -1,157..-1,391 (every year -).
  B) reverse when old SL level breaks (failed break): NIFTY -355..-1,147, BN -40..-752. All negative. First candle family closed.

## 1-min re-validation (12 Dec, after FC bias found)
- PDH bot exits replayed on 1-min (pdh_1m_check.py): 2023-10..2026-12 engine +7,293 vs 1-min +7,353 -> OK, live-safe.
- PM momentum on 1-min 2023-26 (pm_1m_check.py, market entry at 13:00): >80 maxR90 84tr avg +18.1 (+1,523, 3/4 yrs, 2023 -269); >40 maxR90 287tr +2,384.

## 2026 deep study (12 Dec) — y2026_day_study.py, y2026_fc_paths.py, fc_sl_grid.py, y2026_entry_types.py (1-min path, 5m decisions)
- Day behaviour 2026: avg range 154 (Aug) .. 384 (Mar); trend days 33-67%; day high made in 1st hour 17-67% depending on month; both sides of first 5m candle broken 32-68% of days; inside-PD days only 5-17%.
- FC paths: +3R before SL 43% (2026) vs 31% (2023-25). Many SL'd trades later go +3R, but wider SL (10-40 pts) x targets (1-3R): all negative 2023-25 -> not a fix.
- Generic 5m-close entries (first-5m break, 15m/1hr range break, PDH/PDL break, PDH/PDL wick rejection, 1hr H/L rejection) with SL=candle extreme, 1-3R: ALL negative after cost in 2023-25 AND 2026 (-1..-12/tr). No simple-level edge; PDH bot's filters are what create its edge.

## Regime split (user idea: classify up/down/consolidation the day before, trade only with it) — regime_study.py, 1-min path
- Yesterday's regime (EMA20+slope, 5d move 1%, HH-HL 3d) does NOT predict today's open->close: up-days 43-56% in every regime; 2023-25 'UP' regime days avg -10.5.
- 5m-close entries WITH regime (2R, SL candle extreme): 2026 positive for range breaks (EMA20: first-5m +7.6, 15m +6.0, 1hr +8.7) but 2023-25 negative (-2.4..-6.2). Only 2026 effect -> not robust. REJECTED as is.
- Next idea: intraday regime (decide at 10:15 from today's own action) instead of yesterday.

## FIRST-HOUR (9:15-10:15) RANGE BREAK — hr1_search.py / hr1_eval.py (1-min path, entry at next 1m open after signal close, cost 5, 2022-09..2026-12)
- 1,062 configs; 174 positive in both 2022-24 (train) and 2025-26 (test).
- Best simple: 15m close beyond first-hour H/L (10:15-14:00), SL = range MID, hold to 15:12, only when first-hour range = 0.4-0.9 x 20-day avg day range:
  519tr win 48% +8.6/tr, every year + (22:+279 23:+1466 24:+1011 25:+327 26:+1376). Extra cost +5 still + all years. Range <0.4 loses badly.
  0.5-0.8 version: 320tr +13.9/tr, 5/5 yrs, maxDD -815 (25k pts), avg R 79.
- With PDH bot (2023-10..): PDH Rs+3.18L DD -32k | 1hr 1 lot Rs+1.27L DD -44k | both Rs+4.45L DD -51k (months+ 27/39 vs PDH 30/39).
  1hr profit sits on PDH-bot days: same side as PDH trade 107tr Rs+1.36L; no-PDH days 265tr Rs+5.6k (~0).

## LAB CHECK (lab session 1 log, 7,392 variants, 135 PASS) — lab_verify.py, own 1-min engine, cost 5
- first_candle retest SHORT (first 15m candle <=0.3 ATR14, 5m close below its low, retest of low that closes back below, enter next bar, SL = first-15m high, hold EOD, signal until 11:00):
  134tr win49% PF1.74 +24.1/tr, all yrs + (22:+100 23:+464 24:+1142 25:+1063 26:+454). Market-order entry -> no fill bias.
  Neighbours: fc20 sz0.3 PF1.77 all yrs +; sz0.45/0.6 weak (2023 -); fc30 fails; LONG side fails 2022-24.
  With PDH bot (2023-10..): FC Rs+1.06L (99tr) DD-26k; both Rs+4.24L DD-26.6k (vs PDH alone 3.18L DD-31.7k).
- midday_break up-regime long: PF1.3-1.5 but 2022/2025 negative -> weaker than our midday momentum; not used.
- FC15 short filters (fc15_combo.py): gap down < -30 (25k pts) = 17tr PF0.52, loses 2022-24 -> SKIP. With skip: 117tr PF2.05 +31/tr, all yrs + (22:+216 23:+624 24:+1318 25:+1045 26:+434).
  Other filters (expiry, weekday, entry time, regime) have negative years -> not used (overfit risk).
- 3-strategy combo 2023-10.., 1 lot each: PDH 3.18L DD-31.7k | PDH+MID 3.92L DD-21.9k | PDH+FC15 4.30L DD-28.3k | PDH+MID+FC15 5.04L DD-32.3k, months+ 28/39. FC & MID same day only 7 times.

## "FINAL" from other session (PDF: Pivot Retest PE + Midday Breakout 15m) — final_csv_check.py, final_rebuild.py
- Their trade CSV re-simulated on our 1m: entries match, exits match (their cost 2). Cost 5: Midday 22(Sep-Dec):-95 23:+437 24:+1260 25:+594 26:+1760; PivRetest all yrs +.
- Independent rebuild from PDF rules (no look-ahead, 2022-09..): 486tr (435 same days, 372 same setup+time as file). cost5 PF1.57 all yrs + (22:+479 23:+179 24:+1476 25:+1048 26:+2425).
  Midday alone PF1.69 all yrs +; PivRetest PF1.40, 2023 -301 (weaker in my build).
- 4-combo (four_combo.py, 2023-10.., 1 lot each, PDH A+ 2 lots): PDH 3.18L | Midday 1.63L | Piv 0.60L | FC15 1.12L.
  All 4: Rs+6.54L DD-28k months+ 31/39 worst month -13.4k. Max 2 trades open at once: 6.46L (same DD). Max 1 open: 4.84L. Without Piv: 5.94L DD-30k.
  Days: 1 trade 329, 2 trades 133, 3 trades 25, 4 trades 4. Max lots open together: 1->344 days, 2->128, 3->17, 4->1.
- close_loc (other session CSV): yesterday close in top/bottom 15% of its range -> 15m close beyond first-30min H/L (till 11:00) same side; SL max(range other side, close -/+0.5ATR); target 1.5R.
  File trades replicate on 1m (0 entry mismatch). Rebuild: 135tr PF1.45, 22(Sep-Dec):-231 23:+421 24:+507 25:+715 26:+803 (cost5). fc15 neighbours weak (2022-23 -) -> moderate.
  Rs (2022-09..): +0.94L DD-26k. NEW4+CloseLoc: 7.86L (vs 6.92L), DD same -53k, months+ 39/52.
- VWAP Reclaim CE (other session): file 132 trades replicate on 1m, BUT rebuild from extra.py rule gives 407 signals (n4, until 14:30, 1R) PF0.87 all yrs -; file keeps 127 of them (+2428) and drops 280 (-3999) by a selection I can't reproduce. Legit "only when no other trade open" -> 248tr PF1.10, 2022 -. Not added.
- NIFTY_v2_system_trades.csv: my 5 setups (833 identical trades) + VWAP CE; drops 210 of my trades worth Rs-91k with no rule I can find (not side/regime/overlap/month-loss). Need the v2 rules before trusting its higher total (Rs9.2L).
- v2 PDF rules re-implemented (v2_filters.py) on my trade list, all inputs known at entry:
  filters drop 209 tr (205 same as v2) win36% Rs-76k; train -52k / test -24k; all 16 neighbour thresholds drop losers in BOTH periods.
  VWAP CE only on days with no earlier entry: 159tr win58% Rs+92k (22:-1k 23:+10k 24:+34k 25:+23k 26:+26k).
  OLD 5: 7.24L DD-43.9k lossM 13 | 5+filters: 8.00L DD-36k | 5+filters+VWAP: 8.92L DD-33.2k lossM 11/52. -> ACCEPT v2.
- Expiry Momentum (user rule, expiry_momo.py): expiry days (Thu, Tue from Sep-2025, holiday->prev day), 12:55 5m close vs open >0.2ATR & same side of day-avg -> 13:00 entry, SL 0.2ATR, exit 15:15.
  127tr win46% PF1.55, all yrs + (22:+118 23:+121 24:+309 25:+252 26:+735). Neighbours thr0.15-0.3 & SL0.3 all yrs +; SL0.15 & 13:30 weak. Non-expiry days PF1.00 -> expiry effect real.
  NEW v2 + ExpMom: Rs9.57L (vs 8.92L), DD -30.8k (vs -33.2k). 65/127 exp trades overlap an open NEW trade at 13:00.
- Rules_2 exits (trail_check.py): Pivot trailing (+0.5R start, 0.5ATR) PF1.90->2.41 but gain mostly 2026 (+1120->+2519); 2025 lower (+412->+229). Neighbours similar.
  VWAP trailing (+1R start, 0.3ATR) PF1.64->1.89, better 4/5 yrs. System (7 setups) old exits 9.57L DD-30.8k -> Rules_2 10.85L DD-32.1k, lossM 12/52.
- Rules_3 PE block (up-trend & ATR<180): blocks 63 PE tr Rs-21.7k (all in 2022-24, mostly 2023). FRAGILE: ATR<150 blocks +5k, <165 -9k, <200 +13k, <220 +55k (would hurt). Never fires 2025-26 (ATR 237-292). System 10.85L -> 11.07L, lossM 12->9. Curve-fit to 2023 -> not recommended.
- Rules_4 (rules4_check.py): Rules_3 PE block removed (good). CloseLoc CE skip on down-trend: -6k blocked at 2%, but +9k at 2.5% -> fragile; alone DD -32k -> -41k. Expiry CE only in up-trend: blocked -6k..-17k across thresholds (consistent), kept up-CE + all yrs; alone 10.91L DD -33.4k. Both: 10.97L DD -38.5k. Verdict: skip CloseLoc CE filter; Expiry CE filter OK but tiny effect.

## FINAL SYSTEM TEST (Rules_5) — research/final_system.py + final_tests.py (one place, all 7 setups, max 2 open)
- VWAP rule = skip if ANY setup-1..5 signal came earlier that day (even if a filter skipped it); reading with filtered entries adds 41 trades worth Rs-20k.
- BASE 1048tr win54% PF1.99 Rs10.23L DD-33k lossM 12/52 (22:+33k 23:+83k 24:+3.20L 25:+2.35L 26:+3.51L). Train PF1.80 / Test PF2.19.
- Stress: cost10 7.86L | cost15 5.49L (2023 -34k) | entry +1min 8.71L | +2min 8.82L | +1min & cost10 6.34L (all yrs +). Max-2 rule skips 36 tr (-Rs46k profit, same DD).
- Max losing streak 8, worst day -14.7k, worst month -14.7k, ~5 trades/week.

## BOT v2 BUILT (not live): v2_engine.py (6 setups + PDH filter + max-2) + bot_v2.py (live loop, Telegram) + .github/workflows/bot-v2.yml (manual only)
- v2_engine over 2022-09..2026-12 = research final_system: 1042/1042 same trades, 0 point diffs (6 extra research trades = Sep-2022 warm-up days).
- Fake-clock end-to-end test (research/bot_v2_sim.py) on real days: messages and trades match backtest. Trailing SL msg only every 25 pts.

## MISTAKES ANALYSIS (mistakes.py, improve_tests.py, nomove_exit.py) — realistic option model A, expiry>=4d, CL 12:00 rule
- PE trades in 20-day up-trend: 200 tr, win 34%, ~Rs0 total -> main drawdown source. Skip them: Rs5.55L (same), DD -62k -> -32k, 2023 -42k -> +2k.
  Neighbours (10/20/30d, 1-3%): all cut DD (-32..-56k), profit 4.6-5.7L. Best 20d 1.5-2.5%. Mirror (no CE in down-trend) adds nothing.
- Stop after first daily loss: worse (5.12L). No-move time exits (60-180m, 0.2-0.5R) on Piv/F15/VWAP/PDH: no real gain -> rejected.
- 'Decay victims' (moved <30 pts, held >2h): 119 tr -Rs92k, but cutting them also cuts winners (4h+ holds = +Rs4.2L).
- Predicting dead trades before entry (flat_predict.py, after rule 1): last-60min range < 0.15 ATR -> 37 tr -Rs24k (both periods -). Skip: 5.55L -> 5.80L, DD -32k -> -30k; 0.12-0.22 neighbours flat..+ -> small, optional. Mostly VWAP/Midday.
  Day range so far / prev-day range / distance from open / ATR level: no clean monotonic edge (filters cut profit).

## Dec-3 study (16 Dec; user: v7 rule 1 blocked Dec 3 PE winners) — realistic option model A, 1m 2022-09..2026-12
- Dec 3: gap-up +0.43% after -223 day, failed at 25,820, filled gap 9:45, slid to 25,480. 20d trend still UP (+9.5%) -> rule 1 skipped PDH PE (+6.1k), FC15 PE (+1.3k), Pivot (-0.3k).
- Rule-1 PE trades in Dec 2026 total +6.0k (Dec 1 -4.7k, Dec 3 +7.1k, Dec 10 +4.8k ...).
- Rule-1 refinements (PE allowed if short-term falling): 3d +17k/DD-37k, 5d +50k/DD-41k, 10d -28k, EMA10 +14k/DD-33k -> neighbours disagree, not robust. KEEP rule 1.
- gap_or_v7.py (gap >=G%, 15m OR break, both sides): all 15 variants negative (-4k..-245k). REJECTED.
- gap_fill_go.py (gap filled -> trade toward fill): 54 variants, all negative except one +4k; only 2026 positive. REJECTED.
- breakdown_cont.py (yesterday closed beyond day-before low/high -> OR break same side): 40 variants all negative. REJECTED.
- Uptrend PE by setup: PDH +27k (all from 2024 +47k; 22/23/25 negative), FC15 +3k, Pivot -15k, Midday -11k, CL -3k, Exp +1k.
  Allow PDH+FC15 PE in uptrend: 5.85L DD -41k 2023 -13k (vs 5.55L DD -32k). Not robust (one year). Not added.
- 16 Dec: user — test window now 2024-01..today only (NIFTY regime changed after 2024).
- level_reject.py (user idea: 26,000 concrete level): round 250/500/1000 and 20-day high/low rejection, PE and CE, 128 variants, 2024-26.
  Best: round1000 PE near20 buf10 SL0.5ATR TG2R: 71tr, ~0 (24:-20k 25:-9k 26:+29k). All others negative. REJECTED.
  Note: Dec 3 high was 25,820 (180 below 26,000); the 26,000 rejection was Nov 30-Dec 1.
- exhaustion.py (16 Dec, 2024-26): rally PE = 20d return >= R%, yesterday red candle, 15m close below 9:15-9:30 OR low (9:30-13:00) -> PE next open, SL max(last two 15m highs)+3 cap 0.3 ATR, exit 15:12.
  R1..3.5 all + (r3: 31tr win58% +49k DD-9k, 24:+36k 25:+17k 26:-4k). R5+: negative. With v7 (max2): 5.43L -> 5.92L, DD -31k -> -28k.
  Stress: cost x2 +45k; ENTRY 1 MIN LATE +19k (fragile); last 720/840 similar. 2026 negative, 31 trades. CANDIDATE, NOT PASSED.
- exhaustion2.py: R2 c15 delay1 -14k (breaks), c5 R3 +40k/+32k/+13k (delay 0/1/2), retest-limit R3 +41k (18tr). 2026 negative in every variant; R2 neighbour fails with delay.
  Edge mostly 2024 and tiny samples (17-37 trades). REJECTED as bot setup (keep idea: PE allowed after rally + red day; revisit with more 2026-27 data).
- up_ce.py (16 Dec, 2024-26, bot UP regime only, 216 days): CE families orb15/30, first-hour break, morning dip reclaim, VWAP reclaim — 82 variants ALL negative (best -19k). Up-trend days drift slowly intraday; option theta eats it. REJECTED.
