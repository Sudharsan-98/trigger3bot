# GitHub branch dash-new-ல இரண்டு file: dash.json (dashboard page படிக்கும்), state.json (இன்னைக்கு வந்த trades).
# ஒரு job நடுவுல நின்னு போனாலும், அடுத்த job state.json-ஐ படிச்சு அந்த trade-ஐ தொடர்ந்து பார்க்கும் (SL, SELL message வரும்).
import base64, json, os
import requests
from tools import log

TOKEN = os.environ.get("GITHUB_TOKEN", "")
URL = f"https://api.github.com/repos/{os.environ.get('GITHUB_REPOSITORY', 'Sudharsan-98/trigger3bot')}/contents/"
HEAD = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
sha = {}

def read(name):
    """the saved data, None when there is none"""
    if not TOKEN:
        return None
    for _ in range(3):
        try:
            r = requests.get(URL + name, headers=HEAD, params={"ref": "dash-new"}, timeout=10)
            if r.status_code == 200:
                sha[name] = r.json()["sha"]; return json.loads(base64.b64decode(r.json()["content"]))
            if r.status_code == 404:
                return None
        except Exception as e:
            log(f"read {name}: {type(e).__name__}")
    return None

def write(name, data):
    """True when saved"""
    if not TOKEN:
        return False
    p = dict(message=name, branch="dash-new", content=base64.b64encode(json.dumps(data, ensure_ascii=False, default=str).encode()).decode()); why = ""
    for _ in range(2):
        try:
            if name not in sha:
                r = requests.get(URL + name, headers=HEAD, params={"ref": "dash-new"}, timeout=10)
                if r.status_code == 200: sha[name] = r.json()["sha"]
            r = requests.put(URL + name, headers=HEAD, json=dict(p, **({"sha": sha[name]} if name in sha else {})), timeout=10)
            if r.status_code in (200, 201):
                sha[name] = r.json()["content"]["sha"]; return True
            why = r.status_code
        except Exception as e:
            why = type(e).__name__
        sha.pop(name, None)
    log(f"write {name}: {why}")
    return False
