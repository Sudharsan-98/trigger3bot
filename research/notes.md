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
