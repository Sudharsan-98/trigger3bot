# NIFTY option bot

ஒரே bot. 13 strategies. Entry, SL, exit மூணுக்கும் Telegram group-க்கு message அனுப்பும். **Order எதுவும் போடாது.**

Dashboard: https://sudharsan-98.github.io/trigger3bot

## எந்த file-ல என்ன இருக்கு?

| File | வேலை |
|---|---|
| `bot/settings.py` | **மாத்த வேண்டிய எண்கள்**: lot, அதிகபட்ச option விலை, ஒரு நாளைக்கு எத்தனை trade, SL limit, மாச நஷ்ட limit |
| `bot/strategies.py` | 12 strategies: எப்போ entry, SL எங்க, எப்போ exit |
| `bot/pdh.py` | 13-வது strategy: PDH bot (நேத்து high / low) |
| `bot/rules.py` | எந்த signal-ஐ எடுக்கணும், எதை விடணும் (ஒரே நேரத்துல ஒரு trade, நஷ்டத்துக்கு அப்புறம் நிறுத்தம்). **Hold rule**: trade open-ல இருக்கும்போது அதே பக்கம் இன்னொரு signal வந்தா, புதுசா வாங்காம இருக்கிறதை வெச்சிருந்து, ரெண்டுல கடைசியா எது சொல்லுதோ அப்போ விற்கும் |
| `bot/trades.py` | எந்த option, **Telegram message எழுத்து**, trade-ஐ பதிவு பண்றது |
| `bot/dashboard.py` | Dashboard-க்கு data ("ரெடியா இருங்க", ENTRY, SKIP) |
| `bot/angel.py` | Angel One: candle, option விலை |
| `bot/telegram.py` | Message அனுப்புறது. போகலன்னா அடுத்த நிமிஷம் திரும்ப அனுப்பும் |
| `bot/store.py` | இன்னைக்கு trade-ஐ GitHub-ல (`dash-new` branch, `state.json`) பத்திரமா வைக்கும் |
| `bot/main.py` | ஆரம்பம்: ஒவ்வொரு நிமிஷமும் மேல உள்ளதை வரிசையா ஓட்டும் |
| `bot/tools.py` | நேரம், log |
| `dhan/main.py` | **Auto order**: Dhan Cloud-ல ஓடுறது. `state.json`-ஐ படிச்சு BUY, SL / target மாத்துறது, SELL. `MODE = "TEST"` = order போகாது |
| `docs/index.html` | Dashboard page |
| `data/trades.csv` | Bot எடுத்த எல்லா trades |
| `data/nifty_one_minute.csv.gz` | பழைய NIFTY candles, test பண்ண |
| `tests/check.py` | மாத்தினதுக்கு அப்புறம் பழைய நாட்கள்ல test பண்ண |
| `tests/dhan_sim.py` | Auto order-ஐ போலி Dhan-ல test பண்ண |
| `.github/workflows/bot-v2.yml` | GitHub-ல bot-ஐ ஓட்டுறது. **பேரை மாத்தக்கூடாது** (cron-job.org இதை தான் கூப்பிடுது) |

## எதை மாத்தணும்னா எங்க போகணும்?

| மாத்த வேண்டியது | File |
|---|---|
| Lot, option விலை limit, SL limit | `bot/settings.py` |
| Message எழுத்து | `bot/trades.py` → `buy_text`, `hold_text`, `sl_text`, `sell_text` |
| ஒரு strategy-ஓட rule | `bot/strategies.py` → அந்த strategy பேர் |
| ஒரு நாளைக்கு எத்தனை trade | `bot/settings.py` → `MAX_TRADES` |
| Dashboard பார்வை | `docs/index.html` |

மாத்தினதும் test: `python tests/check.py 2026-01-01 2026-12-11`

## தினமும் எப்படி ஓடுது?

1. cron-job.org காலை 9:05-க்கு bot-ஐ ஆரம்பிக்கும் (அது வரலன்னா GitHub-ஏ 9:12-க்கு மேல ஆரம்பிக்கும்)
2. 9:16 முதல் 3:20 வரை ஒவ்வொரு நிமிஷமும் பார்க்கும்
3. 3:20-க்கு "இன்று: … trade" message, `data/trades.csv`-ல பதிவு

நடுவுல நின்னு போனா: அடுத்த job தானா ஆரம்பிச்சு, `state.json`-ஐ படிச்சு அதே trade-ஐ தொடரும்.

பழைய நாளை test பண்ண: Actions → NIFTY bot → Run workflow → `replay` + date.

பழைய bot, research files எல்லாம் `backup-24dec2026` branch-ல பத்திரமா இருக்கு.
