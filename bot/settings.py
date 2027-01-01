# ============ SETTINGS: மாத்த வேண்டிய எண்கள் எல்லாம் இங்க மட்டும் தான் ============

# ---- Option ----
LOT = 65                    # 1 lot = 65 qty
MAX_PREMIUM = 450           # இதுக்கு மேல விலை இருக்கிற option வேண்டாம் (₹)
MIN_DAYS_TO_EXPIRY = 4      # expiry குறைஞ்சது இத்தனை நாள் தள்ளி இருக்கணும்
COST = 300                  # ஒரு trade-க்கு செலவு (₹)

# ---- ஒரு நாளைக்கு எத்தனை trade ----
MAX_OPEN = 1                # ஒரே நேரத்துல ஒரு trade தான்
MAX_TRADES = 3              # ஒரு நாளைக்கு அதிகபட்சம்
HOLD_RISK = 130             # Hold rule: சேர்ந்த trade-ல அதிகபட்சம் இத்தனை NIFTY points நஷ்டம் வரலாம்
LAST_ENTRY = 840            # 14:00-க்கு மேல புது entry இல்ல   (நேரம் = மணி x 60 + நிமிஷம்)
SECOND_CHANCE = ("pdh", "gapc", "gapp")     # முதல் நஷ்டத்துக்கு அப்புறம் இவை மட்டும் இன்னொரு தடவை

# ---- Stop loss ----
MAX_SL_POINTS = 100         # SL எப்பவும் 100 NIFTY points-க்கு மேல போகாது
MONTH_STOP = 8000           # ஒரு மாசத்துல ₹8,000 நஷ்டம் வந்தா அந்த மாசம் நிறுத்தம்
SL_MESSAGE_STEP = 25        # SL இத்தனை points மாறினா தான் message

# ---- நேரம் ----
MORNING_END = 752           # காலை job 12:32 வரை
DAY_END = 920               # மதிய job 15:20 வரை
LAST_SL_MESSAGE = 905       # Hold trade-ல 15:05-க்கு அப்புறம் SL message வேண்டாம், விற்கிற நேரம் வந்துடுச்சு
LATE_MINUTES = 3            # இதை விட பழைய signal-க்கு message போகாது

# ---- Strategy பேர் (message, dashboard ரெண்டுலயும்) ----
NAMES = {
    "pdh": "PDH bot", "fc": "First 15m PE", "cl": "Close Location", "piv": "Pivot Retest", "mid": "Midday Breakout",
    "vwap": "VWAP Reclaim CE", "exp": "Expiry Momentum", "morn": "Morning Turn", "quiet": "Quiet Day Push",
    "uturn": "U-Turn 12:15", "gapc": "Big Gap Wake-Up", "gapp": "Big Gap Wake-Up", "burst": "Big Candle Scalp", "n3": "Counter Trend",
}
