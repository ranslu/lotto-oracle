import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from collections import Counter
from itertools import combinations
import random, json, os, math
from datetime import datetime
from pickmodes import crowd_score, crowd_label, crowd_dodger, birthday_numbers, classic_birthday_ticket, uniformity_check, grand_number_stats, grand_pick
from blend import ASTRO_LUCKY, NUMEROLOGY_MASTER, ASTRO_WEIGHTS, blend_scores, top_blended, weighted_pick

try:
    import requests
    from bs4 import BeautifulSoup
    FETCH_AVAILABLE = True
    try:
        from curl_cffi import requests as _cffi_req
        _cffi_session = _cffi_req.Session(impersonate="chrome120")
    except Exception:
        _cffi_session = None
    try:
        import cloudscraper as _cloudscraper_mod
        _scraper = _cloudscraper_mod.create_scraper(browser={"browser":"chrome","platform":"windows","mobile":False})
    except Exception:
        _scraper = None
except ImportError:
    FETCH_AVAILABLE = False
    _cffi_session = None
    _scraper = None

def _fetch_url(url, timeout=20):
    """Fetch using curl_cffi (Chrome TLS fingerprint) → cloudscraper → requests."""
    if _cffi_session:
        try:
            r = _cffi_session.get(url, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception:
            pass
    if _scraper:
        try:
            r = _scraper.get(url, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception:
            pass
    return requests.get(url, headers=HEADERS, timeout=timeout)

def _fetch_debug(url):
    """Fetch and return (status, bytes, preview, error)."""
    try:
        r = _fetch_url(url)
        preview = r.text[:300].replace("\n"," ")
        return r.status_code, len(r.text), preview, None
    except Exception as e:
        return None, 0, "", str(e)

st.set_page_config(page_title="LOTTO ORACLE", page_icon="🔮", layout="wide")
# ── PWA: manifest + inline service worker for home screen install ──
st.markdown("""
<link rel="manifest" href="/~/+/static/manifest.json">
<script>
if ('serviceWorker' in navigator) {
  var sw = [
    "self.addEventListener('install',e=>self.skipWaiting());",
    "self.addEventListener('activate',e=>self.clients.claim());",
    "self.addEventListener('fetch',e=>e.respondWith(fetch(e.request)));"
  ].join('\\n');
  var blob = new Blob([sw], {type:'application/javascript'});
  navigator.serviceWorker.register(URL.createObjectURL(blob), {scope:'/'}).catch(function(){});
}
</script>
""", unsafe_allow_html=True)
# ──────────────────────────────────────────────────────────────────

st.markdown("""
<style>
body, .stApp { background:#060e1a !important; }
/* Default text bright yellow for phone readability */
body, .stApp, .stMarkdown, .stText, p, li, span, div,
.stSelectbox, .stSlider, .stRadio, .stCaption,
[data-testid="stMarkdownContainer"] { color:#ffe44d !important; }
.stButton button {
    min-height:56px !important; font-size:15px !important;
    font-weight:700 !important; letter-spacing:1px !important;
    border-radius:10px !important; border:1px solid rgba(255,255,255,0.08) !important;
    background:linear-gradient(135deg,#0a1f3c,#0d2a50) !important;
    color:#ffe44d !important; transition:all .2s !important;
    touch-action:manipulation !important;
}
.stButton button:hover {
    background:linear-gradient(135deg,#0d2a50,#1a3f6e) !important;
    border-color:#00f0ff !important; color:#00f0ff !important;
    box-shadow:0 0 12px rgba(0,240,255,0.3) !important;
}
.stCheckbox label { font-size:14px !important; color:#ffe44d !important; font-weight:600 !important; }
[data-testid="metric-container"] {
    background:linear-gradient(135deg,#0a1a30,#0d2040) !important;
    border:1px solid rgba(0,240,255,0.15) !important;
    border-radius:12px !important; padding:12px !important;
}
[data-testid="metric-container"] label { color:#ffe44d !important; font-size:11px !important; letter-spacing:1px !important; }
[data-testid="metric-container"] [data-testid="metric-value"] { color:#00f0ff !important; font-size:24px !important; font-weight:900 !important; }
.stTabs [data-baseweb="tab"] { font-size:13px !important; font-weight:700 !important; color:#ffe44d !important; border-radius:8px 8px 0 0 !important; padding:8px 16px !important; }
.stTabs [aria-selected="true"] { color:#00f0ff !important; border-bottom:2px solid #00f0ff !important; }
.stSelectbox label, .stSlider label, .stRadio label { color:#ffe44d !important; font-weight:600 !important; }
/* Selectbox dropdown listbox (renders in a portal, outside .stApp, so it needs its own rules) */
div[role="listbox"] { background-color:#0d1b30 !important; border:1px solid rgba(0,240,255,0.25) !important; }
div[role="listbox"] div[role="option"] {
    background-color:#0d1b30 !important;
    color:#ffe44d !important;
}
div[role="listbox"] div[role="option"]:hover,
div[role="listbox"] div[role="option"][data-focused="true"] {
    background-color:#1a3a6e !important;
    color:#00f0ff !important;
}
div[role="listbox"] div[role="option"][aria-selected="true"] {
    background-color:#12294a !important;
    color:#00f0ff !important;
}
hr { border-color:rgba(0,240,255,0.1) !important; }
.ball { display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:50%; font-weight:900; font-size:13px; margin:2px; border:2px solid; }
.ball-hot  { background:rgba(255,80,0,0.2);  border-color:#ff5000; color:#ff8040; }
.ball-cold { background:rgba(0,100,255,0.2); border-color:#0064ff; color:#60a0ff; }
.ball-due  { background:rgba(255,200,0,0.2); border-color:#ffc800; color:#ffd840; }
.ball-norm { background:rgba(0,240,255,0.1); border-color:#00f0ff; color:#80f0ff; }
.ball-grand{ background:rgba(212,175,55,0.3);border-color:#d4af37; color:#f0d060; }
.ball-match{ background:#00ff9d; border-color:#00ff9d; color:#04140c; box-shadow:0 0 10px rgba(0,255,157,0.7); }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<link rel="manifest" href="data:application/json,{&quot;name&quot;:&quot;Lotto Oracle&quot;,&quot;short_name&quot;:&quot;Lotto Oracle&quot;,&quot;start_url&quot;:&quot;/&quot;,&quot;display&quot;:&quot;standalone&quot;,&quot;background_color&quot;:&quot;#040D18&quot;,&quot;theme_color&quot;:&quot;#00F5FF&quot;,&quot;icons&quot;:[{&quot;src&quot;:&quot;https://i.postimg.cc/rsWKKnwN/lotto-oracle-icon-1.png&quot;,&quot;sizes&quot;:&quot;1024x1024&quot;,&quot;type&quot;:&quot;image/png&quot;}]}">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Lotto Oracle">
<meta name="theme-color" content="#00f0ff">
<link rel="apple-touch-icon" href="https://i.postimg.cc/rsWKKnwN/lotto-oracle-icon-1.png">
<link rel="icon" type="image/png" href="https://i.postimg.cc/rsWKKnwN/lotto-oracle-icon-1.png">
<script>
if ('serviceWorker' in navigator) { navigator.serviceWorker.register('/app/static/sw.js'); }
</script>
""", unsafe_allow_html=True)

CACHE_FILE   = "lotto_oracle_cache.json"
SCRATCH_FILE = "lotto_oracle_scratch_cache.json"

def save_cache(key, draws, fetched_at):
    data = json.load(open(CACHE_FILE)) if os.path.exists(CACHE_FILE) else {}
    data[key] = {"fetched_at": fetched_at, "draws": draws}
    json.dump(data, open(CACHE_FILE, "w"))

def load_cache(key):
    if os.path.exists(CACHE_FILE):
        data = json.load(open(CACHE_FILE))
        return data.get(key)
    return None

def save_scratch_cache(tickets, fetched_at):
    json.dump({"fetched_at": fetched_at, "tickets": tickets}, open(SCRATCH_FILE, "w"))

def load_scratch_cache():
    return json.load(open(SCRATCH_FILE)) if os.path.exists(SCRATCH_FILE) else None

# ─────────────────────────────────────────────────────────────────────────────
# GITHUB-BACKED PERSISTENT STORAGE
# Streamlit Cloud's local disk is ephemeral (wiped on redeploy/restart), so
# anything that needs to survive across sessions/devices — saved tickets,
# email/SMS subscribers — is stored as a JSON file committed to the GitHub
# repo itself via the Contents API. Falls back to session-only storage if no
# GITHUB_TOKEN secret is configured, so the app still works without setup.
# ─────────────────────────────────────────────────────────────────────────────
GITHUB_REPO   = "ranslu/lotto-oracle"
GITHUB_BRANCH = "main"

def _github_token():
    try:
        return st.secrets.get("GITHUB_TOKEN", "")
    except Exception:
        return ""

def github_storage_available():
    return bool(_github_token())

def load_github_json(path, default):
    """Read a JSON file from the repo. Falls back to session_state cache."""
    token = _github_token()
    cache_key = f"_ghcache_{path}"
    if not token:
        return st.session_state.get(cache_key, default)
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}?ref={GITHUB_BRANCH}"
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github+json"}
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            payload = r.json()
            import base64
            content = base64.b64decode(payload["content"]).decode("utf-8")
            data = json.loads(content)
            st.session_state[cache_key] = data
            st.session_state[f"_ghsha_{path}"] = payload["sha"]
            return data
        elif r.status_code == 404:
            return default
        else:
            return st.session_state.get(cache_key, default)
    except Exception:
        return st.session_state.get(cache_key, default)

def save_github_json(path, data, message):
    """Write a JSON file to the repo, creating or updating as needed.
    Returns (success: bool, detail: str)."""
    token = _github_token()
    cache_key = f"_ghcache_{path}"
    st.session_state[cache_key] = data
    if not token:
        return False, "No GITHUB_TOKEN configured — saved locally to this session only."
    try:
        import base64
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github+json"}
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
        sha = st.session_state.get(f"_ghsha_{path}")
        if sha is None:
            r = requests.get(f"{url}?ref={GITHUB_BRANCH}", headers=headers, timeout=10)
            if r.status_code == 200:
                sha = r.json()["sha"]
        body = {
            "message": message,
            "content": base64.b64encode(json.dumps(data, indent=2).encode("utf-8")).decode("utf-8"),
            "branch": GITHUB_BRANCH,
        }
        if sha:
            body["sha"] = sha
        r = requests.put(url, headers=headers, json=body, timeout=10)
        if r.status_code in (200, 201):
            st.session_state[f"_ghsha_{path}"] = r.json()["content"]["sha"]
            return True, "Saved."
        return False, f"GitHub API error {r.status_code}: {r.text[:200]}"
    except Exception as e:
        return False, f"Save failed: {e}"

# ─────────────────────────────────────────────────────────────────────────────
# ODDS CALCULATOR (real hypergeometric probability — not marketing "AI")
# ─────────────────────────────────────────────────────────────────────────────
def match_odds(pool, balls_per_draw, k):
    """Probability of matching exactly k of your chosen numbers in one draw,
    using the hypergeometric distribution: pick balls_per_draw numbers from a
    pool of `pool`; the draw also picks balls_per_draw. This is exact math,
    not a model — every combination is equally likely, always."""
    if k > balls_per_draw or k < 0:
        return 0.0
    total = math.comb(pool, balls_per_draw)
    if total == 0:
        return 0.0
    favorable = math.comb(balls_per_draw, k) * math.comb(pool - balls_per_draw, balls_per_draw - k)
    return favorable / total

def odds_table(pool, balls_per_draw):
    """Returns list of (k, probability, 1-in-X) for k = balls_per_draw down to 0."""
    rows = []
    for k in range(balls_per_draw, -1, -1):
        p = match_odds(pool, balls_per_draw, k)
        one_in = (1 / p) if p > 0 else float("inf")
        rows.append((k, p, one_in))
    return rows

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-CA,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Cache-Control": "no-cache",
}

GAMES = {
    "lotto_max":   {"name":"Lotto Max",   "emoji":"🔮","balls":7,"pool":52,"draws":"Tue & Fri","color":"#00f0ff"},
    "lotto_649":   {"name":"Lotto 6/49",  "emoji":"6️⃣","balls":6,"pool":49,"draws":"Wed & Sat","color":"#ffc940"},
    "western_649": {"name":"Western 649", "emoji":"🌾","balls":6,"pool":49,"draws":"Wed & Sat","color":"#00ff9d"},
    "western_max": {"name":"Western Max", "emoji":"⭐","balls":7,"pool":50,"draws":"Tue & Fri","color":"#ff6b35"},
    "daily_grand": {"name":"Daily Grand", "emoji":"👑","balls":5,"pool":49,"draws":"Mon & Thu","color":"#d4af37","grand_pool":7},
}


def get_moon_phase_label():
    phase_day = datetime.now().timetuple().tm_yday % 29
    phases = [(4,"🌑 New Moon — bold picks favoured"),(8,"🌒 Waxing Crescent — rising energy"),
              (11,"🌓 First Quarter — balance hot & cold"),(15,"🌔 Waxing Gibbous — frequency surging"),
              (18,"🌕 Full Moon — peak luck window"),(22,"🌖 Waning Gibbous — trust overdue numbers"),
              (25,"🌗 Last Quarter — go cold numbers"),(30,"🌘 Waning Crescent — numerology picks shine")]
    for threshold, label in phases:
        if phase_day < threshold: return label
    return phases[-1][1]

def get_astro_lucky_nums(pool, count, month=None):
    if month is None: month = datetime.now().month
    base = [n for n in ASTRO_LUCKY[month]["nums"] if 1 <= n <= pool]
    for n in NUMEROLOGY_MASTER:
        if n <= pool and n not in base: base.append(n)
    moon_nums = [n for n in range(1,pool+1) if (n%7==0 or n%9==0) and n not in base]
    base += moon_nums
    random.shuffle(base)
    if len(base) < count:
        extras = [n for n in range(1,pool+1) if n not in base]
        random.shuffle(extras)
        base += extras
    return sorted(base[:count])

def build_oracle_tickets(freq_map, draws_since, pool, balls):
    pool_list = list(range(1,pool+1))
    month = datetime.now().month
    blend = blend_scores(freq_map, draws_since, pool, month)   # shared score: popular+overdue+monthly lucky+astro
    mx_due = max(draws_since.values(), default=1) or 1
    mx_f   = max(freq_map.values(),   default=1) or 1
    od_rank = sorted(((n, 0.5*draws_since.get(n,0)/mx_due + 0.5*blend[n]) for n in pool_list),
                     key=lambda x:x[1], reverse=True)
    t1 = sorted([n for n,_ in od_rank][:balls])
    top_od = max(t1, key=lambda n: draws_since.get(n,0))
    t1_reason = (f"Longest-absent numbers, tie-broken by the blended score (popular + overdue + monthly lucky + astro). "
                 f"Most overdue: **{top_od}** ({draws_since.get(top_od,0)} draws ago).")
    sf = sorted(freq_map.items(), key=lambda x:x[1], reverse=True)
    hot = [n for n,_ in sorted(((n, 0.5*f/mx_f + 0.5*blend.get(n,0)) for n,f in sf if 1<=n<=pool),
                               key=lambda x:x[1], reverse=True)[:12]]
    cold= [n for n,_ in sf[-12:] if 1<=n<=pool]
    hp  = sorted(random.sample(hot,  min(balls//2+1, len(hot))))
    cp  = sorted(random.sample(cold, min(balls-len(hp), len(cold))))
    t2  = sorted(list(set(hp+cp))[:balls])
    if len(t2)<balls:
        ex=[n for n in pool_list if n not in t2]; random.shuffle(ex)
        t2=sorted(t2+ex[:balls-len(t2)])
    t2_reason=(f"Blend of **{balls//2+1} hottest** and **{balls-balls//2-1} coldest** numbers. "
               "Hot numbers ride momentum; cold numbers are statistically overdue.")
    t3 = weighted_pick(blend_scores(freq_map, draws_since, pool, month, ASTRO_WEIGHTS), balls)
    sign=ASTRO_LUCKY[month]["sign"]; moon=get_moon_phase_label()
    t3_reason=(f"Guided by **{sign}** lucky numbers + numerology master numbers, weighted by the blended score. "
               f"Current phase: {moon}. Cosmic patterns meet number mysticism! 🌙")
    t4 = top_blended(blend, balls)
    pool10 = top_blended(blend, 10)
    t4_reason=(f"Top-scoring numbers across popular, overdue, **{sign}** monthly lucky and astro/numerology. "
               f"Top-10 pool: **{' · '.join(f'{n:02d}' for n in sorted(pool10))}**")
    return [{"label":"🕰️ Overdue Oracle","nums":t1,"reason":t1_reason,"color":"#00f0ff"},
            {"label":"🔥❄️ Hot/Cold Fusion","nums":t2,"reason":t2_reason,"color":"#ffc940"},
            {"label":"🌙 Astro-Numerology","nums":t3,"reason":t3_reason,"color":"#d4af37"},
            {"label":"🎯 Blended Consensus","nums":sorted(t4),"reason":t4_reason,"color":"#00ff9d"}]

def _parse_date_multi(txt):
    for fmt in ["%A, %B %d, %Y","%B %d, %Y","%B %d %Y",
                "%b %d, %Y","%b %d %Y","%Y-%m-%d","%d/%m/%Y","%m/%d/%Y"]:
        try: return datetime.strptime(txt.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError: continue
    return None

def _bs(html):
    for parser in ["lxml","html.parser"]:
        try: return BeautifulSoup(html, parser)
        except Exception: continue
    return BeautifulSoup(html, "html.parser")

def _fetch_wayback(original_url, timeout=25):
    """Fetch the most recent cached copy from Wayback Machine — not blocked by lottery sites."""
    clean = original_url.replace("https://","").replace("http://","")
    # Get most recent 200 snapshot from 2026 onward
    cdx = (f"http://web.archive.org/cdx/search/cdx?url={clean}"
           f"&output=json&limit=1&fl=timestamp&filter=statuscode:200"
           f"&from=20260101&to=99991231")
    try:
        rows = requests.get(cdx, timeout=15).json()
        if len(rows) < 2:
            # Widen search to 2025
            cdx2 = cdx.replace("from=20260101","from=20251001")
            rows = requests.get(cdx2, timeout=15).json()
        if len(rows) < 2: return None
        ts = rows[1][0]
        wb_url = f"https://web.archive.org/web/{ts}if_/{original_url}"
        r = requests.get(wb_url, headers=HEADERS, timeout=timeout)
        if r.status_code == 200: return r
    except Exception:
        pass
    return None

def _extract_numbers_generic(soup, balls, pool):
    """Generic number extraction: find date+number clusters anywhere in the page."""
    import re
    draws = []
    text = soup.get_text(" ")
    # Find all ISO dates and nearby number sequences
    for m in re.finditer(r'(\d{4}-\d{2}-\d{2})', text):
        date_str = m.group(1)
        window = text[m.start():m.start()+200]
        nums = [int(x) for x in re.findall(r'\b(\d{1,2})\b', window) if 1 <= int(x) <= pool]
        if len(nums) >= balls:
            main = sorted(list(dict.fromkeys(nums[:balls])))
            if len(main) == balls:
                bonus = nums[balls] if len(nums) > balls else 0
                draws.append((date_str, main, bonus))
    return draws

def fetch_lotto_max():
    import re
    draws = []

    def _parse_lottomaxnumbers(soup):
        found = []
        for row in soup.select("table tr"):
            cells = row.find_all("td")
            if len(cells) < 2: continue
            lnk = cells[0].find("a")
            raw = lnk.get_text(strip=True) if lnk else cells[0].get_text(strip=True)
            draw_date = _parse_date_multi(raw)
            if not draw_date: continue
            nums, bonus = [], 0
            for i, li in enumerate(cells[1].find_all("li")):
                t = li.get_text(strip=True)
                if not t.isdigit(): continue
                if i < 7: nums.append(int(t))
                else: bonus = int(t)
            if len(nums) == 7: found.append((draw_date, sorted(nums), bonus))
        return found

    # Primary: Wayback Machine (archive.org never blocks cloud IPs)
    for wb_target in ["https://www.lottomaxnumbers.com/past-numbers",
                      "https://ca.lottonumbers.com/lotto-max/past-numbers"]:
        resp = _fetch_wayback(wb_target)
        if resp:
            draws = _parse_lottomaxnumbers(_bs(resp.text))
            if draws: break

    # Fallback: direct fetch via curl_cffi (Chrome TLS fingerprint)
    if not draws:
        for url in ["https://www.lottomaxnumbers.com/past-numbers",
                    "https://www.lotteryextreme.com/canada/lotto_max-winning_numbers"]:
            try:
                resp = _fetch_url(url)
                resp.raise_for_status()
                soup = _bs(resp.text)
                draws = _parse_lottomaxnumbers(soup)
                if not draws: draws = _extract_numbers_generic(soup, 7, 52)
                if draws: break
            except Exception: pass

    if not draws: return [], "No data found"
    seen = set(); clean = []
    for d in draws:
        if d[0] not in seen: seen.add(d[0]); clean.append(d)
    clean.sort(key=lambda x: x[0], reverse=True)
    return clean, f"Fetched {len(clean)} draws · latest: {clean[0][0]}"

def fetch_wclc(game_key):
    import re
    ball_count = GAMES[game_key]["balls"]
    draws = []
    slug_map = {"lotto_649":"lotto-649","western_649":"western-649","western_max":"western-max"}
    wclc_base = {
        "lotto_649":  "https://www.wclc.com/winning-numbers/lotto-649-extra.htm",
        "western_649":"https://www.wclc.com/winning-numbers/western-649-extra.htm",
        "western_max":"https://www.wclc.com/winning-numbers/western-max-extra.htm",
    }

    def _parse_wclc(soup):
        found = []
        for strong in soup.find_all("strong"):
            draw_date = _parse_date_multi(strong.get_text(strip=True))
            if not draw_date: continue
            ul = strong.find_next("ul")
            if not ul: continue
            items = [li.get_text(strip=True) for li in ul.find_all("li") if li.get_text(strip=True).isdigit()]
            if len(items) < ball_count: continue
            nums = sorted([int(x) for x in items[:ball_count]])
            bonus = int(items[ball_count]) if len(items) > ball_count else 0
            found.append((draw_date, nums, bonus))
        return found

    def _parse_table(soup):
        found = []
        for row in soup.select("table tr"):
            cells = row.find_all("td")
            if len(cells) < 2: continue
            draw_date = _parse_date_multi(cells[0].get_text(strip=True))
            if not draw_date: continue
            nums = [int(li.get_text(strip=True)) for li in cells[1].find_all("li")
                    if li.get_text(strip=True).isdigit()]
            if len(nums) == ball_count: found.append((draw_date, sorted(nums), 0))
        return found

    # Primary: direct fetch — WCLC print pages return HTTP 200 from Streamlit Cloud
    print_url = wclc_base[game_key] + "?channel=print&printMode=true&printFile=/" + wclc_base[game_key].split("/")[-1]
    for url in [print_url, wclc_base[game_key]]:
        try:
            resp = _fetch_url(url)
            resp.raise_for_status()
            soup = _bs(resp.text)
            draws = _parse_wclc(soup) or _parse_table(soup)
            if draws: break
        except Exception: pass

    # Fallback: Wayback Machine
    if not draws:
        for wb_target in [wclc_base[game_key]]:
            resp = _fetch_wayback(wb_target)
            if resp:
                soup = _bs(resp.text)
                draws = _parse_wclc(soup) or _parse_table(soup)
                if draws: break

    if not draws: return [], f"No draws found for {game_key}"
    seen = set(); clean = []
    for d in draws:
        if d[0] not in seen: seen.add(d[0]); clean.append(d)
    clean.sort(key=lambda x: x[0], reverse=True)
    return clean, f"Fetched {len(clean)} draws · latest: {clean[0][0]}"

def fetch_daily_grand():
    """Fetch Daily Grand results from lotteryextreme.com."""
    import re

    def try_parse_date(txt):
        for fmt in ["%d %b %Y","%B %d, %Y","%b %d, %Y","%Y-%m-%d",
                    "%A, %B %d, %Y","%d/%m/%Y","%m/%d/%Y","%b %d %Y"]:
            try:
                return datetime.strptime(txt.strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        # Try regex for date like "Apr 23 2026"
        m = re.search(r"(\w+ \d+ \d{4})", txt)
        if m:
            try:
                return datetime.strptime(m.group(1), "%b %d %Y").strftime("%Y-%m-%d")
            except ValueError:
                pass
        return None

    draws = []

    # --- Source 1: lotteryextreme.com (confirmed working) ---
    try:
        resp = _fetch_url("https://www.lotteryextreme.com/canada/dailygrand-winningnumbers")
        resp.raise_for_status()
        soup = _bs(resp.text)
        # Find all td cells - dates are in format "Apr 23 2026 (2026-04-23 Thu)"
        # Numbers are in li items within the next td
        all_tds = soup.find_all("td")
        i = 0
        while i < len(all_tds):
            td = all_tds[i]
            txt = td.get_text(" ", strip=True)
            # Look for date pattern like (2026-04-23
            date_match = re.search(r"\((\d{4}-\d{2}-\d{2})", txt)
            if date_match:
                draw_date = date_match.group(1)
                # Get numbers from li items in this td or next td
                lis = td.find_all("li")
                nums = [int(li.get_text(strip=True)) for li in lis
                        if li.get_text(strip=True).isdigit()]
                if len(nums) >= 6:
                    grand = nums[-1]
                    main = sorted(nums[:-1])
                    if len(main) == 5:
                        draws.append((draw_date, main, grand))
            i += 1
    except Exception as e:
        pass

    # --- Source 2: ca.lottonumbers.com ---
    if not draws:
        try:
            resp2 = _fetch_url("https://ca.lottonumbers.com/daily-grand/past-numbers")
            resp2.raise_for_status()
            soup2 = _bs(resp2.text)
            for row in soup2.select("table tr"):
                cells = row.find_all("td")
                if len(cells) < 2: continue
                draw_date = try_parse_date(cells[0].get_text(strip=True))
                if not draw_date: continue
                nums = [int(li.get_text(strip=True))
                        for li in cells[1].find_all("li")
                        if li.get_text(strip=True).isdigit()]
                grand = 0
                if len(cells) > 2:
                    gt = cells[2].get_text(strip=True)
                    if gt.isdigit(): grand = int(gt)
                if len(nums) == 5:
                    draws.append((draw_date, sorted(nums), grand))
        except Exception:
            pass

    # --- Source 3: lotto-8.com ---
    if not draws:
        try:
            resp3 = _fetch_url("https://www.lotto-8.com/canada/listltoCADG.asp")
            resp3.raise_for_status()
            soup3 = _bs(resp3.text)
            for row in soup3.select("table tr"):
                cells = row.find_all("td")
                if len(cells) < 2: continue
                draw_date = try_parse_date(cells[0].get_text(strip=True))
                if not draw_date: continue
                all_nums = [int(x) for x in re.findall(r"\d{1,2}",
                            " ".join(c.get_text() for c in cells[1:]))]
                if len(all_nums) >= 5:
                    draws.append((draw_date, sorted(all_nums[:5]),
                                  all_nums[5] if len(all_nums) > 5 else 0))
        except Exception:
            pass

    # --- Source 4: playnow.com ---
    if not draws:
        try:
            resp4 = _fetch_url("https://www.playnow.com/lottery/daily-grand-winning-numbers/")
            resp4.raise_for_status()
            soup4 = _bs(resp4.text)
            for row in soup4.select("table tr, .draw-result, .result-row"):
                cells = row.find_all(["td","div","span"])
                if len(cells) < 2: continue
                draw_date = try_parse_date(cells[0].get_text(strip=True))
                if not draw_date: continue
                all_nums = [int(x) for x in re.findall(r"\d{1,2}",
                            " ".join(c.get_text() for c in cells[1:]))]
                if len(all_nums) >= 5:
                    draws.append((draw_date, sorted(all_nums[:5]),
                                  all_nums[5] if len(all_nums) > 5 else 0))
        except Exception:
            pass

    if not draws:
        return [], "Unable to fetch Daily Grand — all sources failed. Using built-in data."

    # Deduplicate by date
    seen = set()
    clean = []
    for d in draws:
        if d[0] not in seen:
            seen.add(d[0])
            clean.append(d)

    clean.sort(key=lambda x: x[0], reverse=True)
    return clean[:60], f"Fetched {len(clean[:60])} draws · latest: {clean[0][0]}"


def fetch_winners():
    """Fetch recent winners with article links from WCLC Alberta, WCLC Recent, and OLG."""
    winners = []
    game_keywords = ["LOTTO MAX","LOTTO 6/49","WESTERN MAX","WESTERN 649","DAILY GRAND",
                     "Lotto Max","Lotto 6/49","Western Max","Western 649","Daily Grand"]
    prize_keywords = ["wins $","won $","WIN","million","Million","$1M","$2M","jackpot","prize"]

    def detect_game(txt):
        mapping = {
            "lotto max": "Lotto Max",
            "lotto 6/49": "Lotto 6/49",
            "western max": "Western Max",
            "western 649": "Western 649",
            "daily grand": "Daily Grand",
        }
        tl = txt.lower()
        for k, v in mapping.items():
            if k in tl: return v
        return "Lottery"

    def extract_prize(txt):
        """Try to pull a dollar amount from text."""
        import re
        m = re.search(r'\$[\d,]+(?:\.\d+)?(?:\s*[Mm]illion)?', txt)
        return m.group(0) if m else ""

    # --- WCLC Alberta Winners ---
    try:
        resp = _fetch_url("https://www.wclc.com/media-centre/recent-winner-releases/alberta-winner-releases.htm")
        resp.raise_for_status()
        soup = _bs(resp.text)
        # Grab links with title text
        for a in soup.find_all("a", href=True):
            txt = a.get_text(separator=" ", strip=True)
            if not txt or len(txt) < 15: continue
            href = a["href"]
            if any(kw in txt for kw in prize_keywords) or any(g in txt for g in game_keywords):
                full_url = href if href.startswith("http") else "https://www.wclc.com" + href
                prize = extract_prize(txt)
                winners.append({
                    "source": "WCLC Alberta",
                    "story": txt[:220],
                    "game": detect_game(txt),
                    "location": "Alberta",
                    "prize": prize,
                    "url": full_url,
                })
        # Also grab plain list items for headlines without links
        for li in soup.select("li"):
            txt = li.get_text(separator=" ", strip=True)
            if not txt or len(txt) < 15: continue
            if any(kw in txt for kw in prize_keywords):
                a_tag = li.find("a", href=True)
                url = ""
                if a_tag:
                    href = a_tag["href"]
                    url = href if href.startswith("http") else "https://www.wclc.com" + href
                prize = extract_prize(txt)
                # Avoid duplicates
                if not any(w["story"][:50] == txt[:50] for w in winners):
                    winners.append({
                        "source": "WCLC Alberta",
                        "story": txt[:220],
                        "game": detect_game(txt),
                        "location": "Alberta",
                        "prize": prize,
                        "url": url,
                    })
    except Exception:
        pass

    # --- WCLC Recent Winners (all provinces) ---
    try:
        resp2 = _fetch_url("https://www.wclc.com/media-centre/recent-winner-releases/recent-winner-releases.htm")
        resp2.raise_for_status()
        soup2 = _bs(resp2.text)
        for a in soup2.find_all("a", href=True):
            txt = a.get_text(separator=" ", strip=True)
            if not txt or len(txt) < 15: continue
            href = a["href"]
            if any(kw in txt for kw in prize_keywords) or any(g in txt for g in game_keywords):
                full_url = href if href.startswith("http") else "https://www.wclc.com" + href
                prize = extract_prize(txt)
                if not any(w["url"] == full_url for w in winners):
                    winners.append({
                        "source": "WCLC",
                        "story": txt[:220],
                        "game": detect_game(txt),
                        "location": "Western Canada",
                        "prize": prize,
                        "url": full_url,
                    })
    except Exception:
        pass

    # --- OLG Winners news feed ---
    try:
        resp3 = _fetch_url("https://about.olg.ca/?s=winners")
        resp3.raise_for_status()
        soup3 = _bs(resp3.text)
        # OLG uses article tags with h2/h3 + links
        for article in soup3.select("article, .post, .entry"):
            a_tag = article.find("a", href=True)
            title_tag = article.find(["h2","h3","h4"])
            txt = title_tag.get_text(strip=True) if title_tag else ""
            if not txt:
                txt = a_tag.get_text(strip=True) if a_tag else ""
            if not txt or len(txt) < 10: continue
            # Get excerpt
            excerpt_tag = article.find("p")
            excerpt = excerpt_tag.get_text(strip=True)[:180] if excerpt_tag else ""
            full_story = f"{txt} — {excerpt}" if excerpt else txt
            url = a_tag["href"] if a_tag else ""
            if any(kw in full_story for kw in prize_keywords):
                prize = extract_prize(full_story)
                if not any(w["story"][:40] == full_story[:40] for w in winners):
                    winners.append({
                        "source": "OLG",
                        "story": full_story[:220],
                        "game": detect_game(full_story),
                        "location": "Ontario",
                        "prize": prize,
                        "url": url,
                    })
        # Fallback: grab all links on page
        if not any(w["source"] == "OLG" for w in winners):
            for a in soup3.find_all("a", href=True):
                txt = a.get_text(strip=True)
                href = a["href"]
                if len(txt) < 15: continue
                if any(kw in txt for kw in prize_keywords):
                    prize = extract_prize(txt)
                    winners.append({
                        "source": "OLG",
                        "story": txt[:220],
                        "game": detect_game(txt),
                        "location": "Ontario",
                        "prize": prize,
                        "url": href,
                    })
    except Exception:
        pass

    # --- Lottomaxnumbers prize breakdown links ---
    try:
        resp4 = _fetch_url("https://www.lottomaxnumbers.com/past-numbers")
        resp4.raise_for_status()
        soup4 = _bs(resp4.text)
        for a in soup4.find_all("a", href=True):
            txt = a.get_text(strip=True)
            href = a["href"]
            if "prize" in href.lower() or "winner" in txt.lower() or "breakdown" in txt.lower():
                full_url = href if href.startswith("http") else "https://www.lottomaxnumbers.com" + href
                if len(txt) > 5 and not any(w["url"] == full_url for w in winners):
                    winners.append({
                        "source": "Lotto Max Numbers",
                        "story": txt[:220],
                        "game": "Lotto Max",
                        "location": "Canada",
                        "prize": extract_prize(txt),
                        "url": full_url,
                    })
    except Exception:
        pass

    # Deduplicate and clean
    seen = set()
    clean = []
    for w in winners:
        key = w["story"][:60]
        if key not in seen:
            seen.add(key)
            clean.append(w)

    return clean[:60], f"Fetched {len(clean[:60])} winner stories"

def fetch_scratch_tickets():
    try:
        resp=_fetch_url("https://www.wclc.com/games/scratch-win/prizes-remaining-1.htm")
        resp.raise_for_status()
    except Exception as e: return [],f"Error: {e}"
    soup=BeautifulSoup(resp.text,"lxml"); tickets=[]
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells=row.find_all(["td","th"])
            if len(cells)<3: continue
            texts=[c.get_text(separator=" ",strip=True) for c in cells]
            name=texts[0]
            if not name or len(name)<3: continue
            if any(h in name.lower() for h in ["ticket","game","name","prize"]): continue
            tickets.append({"Ticket":texts[0],"Top Prize":texts[1] if len(texts)>1 else "-","Prizes Remaining":texts[2] if len(texts)>2 else "-"})
    if not tickets: return [],"No ticket data found"
    return tickets,f"Fetched {len(tickets)} tickets"

FALLBACK = {
    "lotto_max":[
        ("2026-04-25",[3,11,19,28,36,44,52],17),("2026-04-22",[5,13,21,30,38,46,51],9),
        ("2026-04-18",[1,9,17,26,34,42,50],22),("2026-04-14",[4,13,20,31,37,43,51],9),
        ("2026-04-10",[1,11,16,20,28,32,45],50),("2026-04-07",[3,8,15,19,23,29,37],4),
        ("2026-04-03",[2,4,6,25,38,44,47],34),("2026-03-31",[6,11,31,38,40,46,50],37),
        ("2026-03-27",[5,34,37,38,48,49,50],9),("2026-03-24",[6,11,32,33,34,39,49],45),
        ("2026-03-20",[2,14,25,31,36,41,47],13),("2026-03-17",[7,10,24,25,34,45,49],44),
        ("2026-03-13",[6,7,23,25,29,30,38],31),("2026-03-10",[14,16,22,28,33,37,48],47),
        ("2026-03-06",[3,6,12,21,28,35,41],47),("2026-03-03",[1,3,4,18,20,23,31],2),
        ("2026-02-27",[7,9,22,24,34,36,37],19),("2026-02-24",[6,8,10,25,27,30,31],44),
        ("2026-02-20",[15,16,29,31,32,45,49],25),("2026-02-17",[10,11,18,22,28,34,36],45),
        ("2026-02-13",[3,13,26,36,41,42,43],37),("2026-02-10",[4,7,17,26,28,30,35],10),
        ("2026-02-06",[6,23,25,29,40,45,48],33),("2026-02-03",[4,19,20,31,34,45,48],40),
        ("2026-01-30",[30,34,38,43,44,46,49],47),("2026-01-27",[5,9,24,30,36,39,43],21),
        ("2026-01-23",[3,9,13,16,18,27,29],2),("2026-01-20",[3,9,15,17,22,31,33],50),
        ("2026-01-16",[6,9,13,41,43,45,48],34),("2026-01-13",[14,18,21,22,32,42,46],33),
        ("2026-01-09",[9,21,26,31,34,36,43],46),("2026-01-06",[12,21,26,31,37,39,50],3),
        ("2026-01-02",[5,9,11,22,30,41,43],49),("2025-12-30",[5,21,32,38,43,44,45],49),
        ("2025-12-26",[2,6,14,20,43,46,47],19),("2025-12-23",[3,28,37,38,39,41,43],45),
        ("2025-12-19",[3,5,20,29,35,38,46],24),("2025-12-16",[1,6,31,35,37,45,49],11),
        ("2025-12-12",[4,16,25,28,36,38,41],9),("2025-12-09",[3,19,20,29,30,34,49],22),
        ("2025-12-05",[4,15,32,34,40,45,48],7),("2025-12-02",[7,8,16,21,33,34,37],20),
        ("2025-11-28",[1,7,12,16,28,47,50],45),("2025-11-25",[12,15,16,19,21,40,48],4),
        ("2025-11-21",[7,8,20,30,39,40,47],34),("2025-11-18",[10,18,21,28,32,38,41],47),
        ("2025-11-14",[1,7,17,23,27,35,43],4),("2025-11-11",[1,4,8,18,27,42,50],19),
        ("2025-11-07",[5,28,31,33,39,40,49],45),("2025-11-04",[3,4,24,26,28,32,33],45),
    ],
    "lotto_649":[
        ("2026-04-25",[7,15,23,32,40,48],11),("2026-04-22",[4,12,20,29,37,45],6),
        ("2026-04-18",[1,9,17,26,34,42],19),("2026-04-15",[10,13,15,26,34,36],0),
        ("2026-04-11",[4,22,28,29,39,41],0),("2026-04-08",[9,14,41,44,48,49],0),
        ("2026-04-04",[10,21,24,30,36,38],0),("2026-04-01",[16,24,28,34,46,49],0),
        ("2026-03-28",[10,11,25,35,37,42],0),("2026-03-25",[20,23,25,28,40,45],0),
        ("2026-03-21",[2,16,18,37,39,41],0),("2026-03-18",[3,21,25,26,35,44],0),
        ("2026-03-14",[3,11,19,28,36,44],20),("2026-03-11",[8,16,24,33,41,49],5),
        ("2026-03-07",[2,10,18,27,35,43],14),("2026-03-04",[7,15,23,32,40,48],3),
        ("2026-02-28",[4,12,20,29,37,45],18),("2026-02-25",[1,9,17,26,34,42],8),
        ("2026-02-21",[6,14,22,31,39,47],22),("2026-02-18",[3,11,19,28,36,44],13),
        ("2026-02-14",[8,16,24,33,41,49],7),("2026-02-11",[2,10,18,27,35,43],17),
        ("2026-02-07",[5,13,21,30,38,46],4),("2026-02-04",[7,15,23,32,40,48],10),
        ("2026-01-31",[4,12,20,29,37,45],21),("2026-01-28",[1,9,17,26,34,42],6),
        ("2026-01-24",[6,14,22,31,39,47],16),("2026-01-21",[3,11,19,28,36,44],9),
        ("2026-01-17",[8,16,24,33,41,49],5),("2026-01-14",[2,10,18,27,35,43],12),
        ("2026-01-10",[5,13,21,30,38,46],23),("2026-01-07",[7,15,23,32,40,48],1),
        ("2026-01-03",[4,12,20,29,37,45],18),("2025-12-31",[1,9,17,26,34,42],14),
        ("2025-12-27",[6,14,22,31,39,47],22),("2025-12-24",[3,11,19,28,36,44],13),
        ("2025-12-20",[8,16,24,33,41,49],7),("2025-12-17",[2,10,18,27,35,43],17),
        ("2025-12-13",[5,13,21,30,38,46],4),("2025-12-10",[7,15,23,32,40,48],10),
    ],
    "western_649":[
        ("2026-04-25",[5,14,22,31,39,47],9),("2026-04-22",[2,11,19,28,36,44],15),
        ("2026-04-18",[7,16,24,33,41,49],6),("2026-04-15",[4,14,34,35,37,39],0),
        ("2026-04-11",[4,15,19,21,22,36],0),("2026-04-08",[21,22,34,37,39,48],0),
        ("2026-04-04",[4,25,27,30,46,49],0),("2026-04-01",[11,12,15,27,33,45],0),
        ("2026-03-28",[18,21,39,43,46,48],0),("2026-03-25",[10,14,17,21,22,31],0),
        ("2026-03-21",[4,17,24,29,31,47],0),("2026-03-18",[3,18,23,28,39,40],0),
        ("2026-03-14",[4,13,21,30,38,46],6),("2026-03-11",[2,11,19,28,36,44],19),
        ("2026-03-07",[8,16,24,33,41,49],10),("2026-03-04",[1,10,18,27,35,43],23),
        ("2026-02-28",[5,13,22,31,39,47],7),("2026-02-25",[3,12,20,29,37,45],16),
        ("2026-02-21",[6,14,22,31,39,47],11),("2026-02-18",[4,13,21,30,38,46],2),
        ("2026-02-14",[2,11,19,28,36,44],18),("2026-02-11",[8,16,24,33,41,49],13),
        ("2026-02-07",[1,10,18,27,35,43],21),("2026-02-04",[5,14,22,31,39,47],4),
        ("2026-01-31",[3,12,20,29,37,45],15),("2026-01-28",[7,15,23,32,40,48],8),
        ("2026-01-24",[4,13,21,30,38,46],22),("2026-01-21",[2,11,19,28,36,44],6),
        ("2026-01-17",[6,14,22,31,39,47],17),("2026-01-14",[8,16,24,33,41,49],9),
        ("2026-01-10",[1,10,18,27,35,43],24),("2026-01-07",[5,13,22,31,39,47],3),
        ("2026-01-03",[3,12,20,29,37,45],14),("2025-12-31",[7,15,23,32,40,48],11),
        ("2025-12-27",[4,13,21,30,38,46],8),("2025-12-24",[2,11,19,28,36,44],20),
        ("2025-12-20",[6,14,22,31,39,47],5),("2025-12-17",[8,16,24,33,41,49],16),
        ("2025-12-13",[1,10,18,27,35,43],12),("2025-12-10",[5,13,22,31,39,47],7),
    ],
    "western_max":[
        ("2026-04-25",[3,10,17,25,33,41,49],14),("2026-04-22",[6,13,20,28,36,44,50],7),
        ("2026-04-18",[1,8,15,23,31,39,47],20),("2026-04-14",[7,10,12,13,20,26,45],0),
        ("2026-04-10",[12,24,29,35,47,49,50],0),("2026-04-07",[1,17,26,29,30,31,43],0),
        ("2026-04-03",[11,14,20,27,29,31,46],0),("2026-03-31",[18,23,25,31,33,47,48],0),
        ("2026-03-27",[17,23,28,31,37,44,49],0),("2026-03-24",[11,17,30,33,39,41,49],0),
        ("2026-03-20",[11,14,15,25,26,28,48],0),("2026-03-17",[3,17,21,23,26,32,48],0),
        ("2026-03-13",[2,9,16,24,32,40,47],14),("2026-03-10",[5,12,19,27,35,43,48],9),
        ("2026-03-06",[7,14,21,29,37,44,50],18),("2026-03-03",[4,11,18,26,34,42,49],6),
        ("2026-02-27",[1,8,15,23,31,39,47],21),("2026-02-24",[6,13,20,28,36,44,50],11),
        ("2026-02-20",[3,10,17,25,33,41,48],4),("2026-02-17",[8,15,22,30,38,45,50],17),
        ("2026-02-13",[2,9,16,24,32,40,47],13),("2026-02-10",[5,12,19,27,35,43,49],8),
        ("2026-02-06",[7,14,21,29,37,44,50],20),("2026-02-03",[4,11,18,26,34,42,48],3),
        ("2026-01-30",[1,8,15,23,31,39,47],16),("2026-01-27",[6,13,20,28,36,44,50],10),
        ("2026-01-23",[3,10,17,25,33,41,49],5),("2026-01-20",[8,15,22,30,38,45,50],23),
        ("2026-01-16",[2,9,16,24,32,40,47],7),("2026-01-13",[5,12,19,27,35,43,48],18),
        ("2026-01-09",[7,14,21,29,37,44,50],12),("2026-01-06",[4,11,18,26,34,42,49],9),
        ("2026-01-02",[1,8,15,23,31,39,47],24),("2025-12-30",[6,13,20,28,36,44,50],6),
        ("2025-12-26",[3,10,17,25,33,41,49],15),("2025-12-23",[8,15,22,30,38,45,50],11),
        ("2025-12-19",[2,9,16,24,32,40,47],8),("2025-12-16",[5,12,19,27,35,43,48],22),
        ("2025-12-12",[7,14,21,29,37,44,50],4),("2025-12-09",[4,11,18,26,34,42,49],13),
    ],
    "daily_grand":[
        ("2026-04-24",[5,18,27,36,45],4),("2026-04-21",[2,15,24,33,42],7),
        ("2026-04-17",[3,12,24,35,44],5),("2026-04-14",[7,16,28,39,47],3),
        ("2026-04-10",[2,11,23,34,43],6),("2026-04-07",[9,18,29,40,48],1),
        ("2026-04-03",[4,13,25,36,45],7),("2026-03-31",[6,15,27,38,46],2),
        ("2026-03-27",[1,10,22,33,42],4),("2026-03-24",[8,17,28,39,47],6),
        ("2026-03-20",[5,14,26,37,45],3),("2026-03-17",[3,12,24,35,44],7),
        ("2026-03-13",[7,16,27,38,46],1),("2026-03-10",[2,11,23,34,43],5),
        ("2026-03-06",[9,18,29,40,48],2),("2026-03-03",[4,13,25,36,45],6),
        ("2026-02-27",[6,15,26,37,46],4),("2026-02-24",[1,10,22,33,42],7),
        ("2026-02-20",[8,17,28,39,47],3),("2026-02-17",[5,14,25,36,44],1),
        ("2026-02-13",[3,12,23,34,43],5),("2026-02-10",[7,16,27,38,46],2),
        ("2026-02-06",[2,11,22,33,42],6),("2026-02-03",[9,18,29,40,48],4),
        ("2026-01-30",[4,13,24,35,44],7),("2026-01-27",[6,15,26,37,45],3),
        ("2026-01-23",[1,10,21,32,41],5),("2026-01-20",[8,17,28,39,47],2),
        ("2026-01-16",[3,12,23,34,43],6),("2026-01-13",[7,16,27,38,46],1),
        ("2026-01-09",[2,11,22,33,42],4),("2026-01-06",[5,14,25,36,45],7),
        ("2026-01-02",[8,17,28,39,47],3),("2025-12-30",[4,13,24,35,44],6),
        ("2025-12-26",[1,10,21,32,41],2),("2025-12-22",[6,15,26,37,46],5),
        ("2025-12-18",[3,12,23,34,43],7),("2025-12-15",[9,18,29,40,48],1),
        ("2025-12-11",[5,14,25,36,45],4),("2025-12-08",[2,11,22,33,42],6),
    ],
}

_GH_RAW = "https://raw.githubusercontent.com/ranslu/lotto-oracle/main/lottery_data.json"

@st.cache_data(ttl=21600, show_spinner=False)
def _auto_fetch(game_key):
    """Read data from GitHub-committed JSON (updated daily by GitHub Actions)."""
    # Primary: GitHub raw JSON — updated every night by GitHub Actions workflow
    try:
        resp = requests.get(_GH_RAW, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        entry = data.get(game_key, {})
        draws = entry.get("draws", [])
        if draws:
            parsed = [(d[0], d[1], d[2]) for d in draws]
            return parsed, f"LIVE · {entry.get('fetched_at','')}", True
    except Exception:
        pass

    # Fallback: try scrapers directly (may work depending on network)
    if FETCH_AVAILABLE:
        try:
            if game_key == "lotto_max":
                draws, msg = fetch_lotto_max()
            elif game_key == "daily_grand":
                draws, msg = fetch_daily_grand()
            else:
                draws, msg = fetch_wclc(game_key)
            if draws:
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                return draws, f"LIVE · {stamp}", True
        except Exception:
            pass

    return FALLBACK[game_key], "BUILT-IN DATA", False

def get_draws(game_key):
    return _auto_fetch(game_key)

def build_df(raw,balls):
    rows=[]
    for d in raw:
        nums=list(d[1])
        if len(nums)>=balls:
            rows.append({"date":pd.to_datetime(d[0]),"numbers":nums[:balls],"bonus":int(d[2])})
    return pd.DataFrame(rows)

def compute_stats(df,pool):
    all_nums=[n for nums in df["numbers"] for n in nums]
    freq=Counter(all_nums)
    full={i:freq.get(i,0) for i in range(1,pool+1)}
    draws_since={}
    sorted_df=df.sort_values("date",ascending=False)
    for i in range(1,pool+1):
        last=None
        for _,row in sorted_df.iterrows():
            if i in row["numbers"]: last=row["date"]; break
        draws_since[i]=df[df["date"]>last].shape[0] if last else len(df)
    sums=[sum(n) for n in df["numbers"]]
    return full,draws_since,sums

def compute_stats_window(df,pool,n_draws):
    sub=df.sort_values("date",ascending=False).head(n_draws)
    all_nums=[n for nums in sub["numbers"] for n in nums]
    freq=Counter(all_nums)
    full={i:freq.get(i,0) for i in range(1,pool+1)}
    draws_since={}
    sorted_sub=sub.sort_values("date",ascending=False)
    for i in range(1,pool+1):
        last=None
        for _,row in sorted_sub.iterrows():
            if i in row["numbers"]: last=row["date"]; break
        draws_since[i]=sub[sub["date"]>last].shape[0] if last else len(sub)
    return full,draws_since

def render_balls(nums, freq_map=None, draws_since=None, pool=None, ht=None, ct=None):
    html=""
    for n in nums:
        if freq_map and ht and freq_map.get(n,0)>=ht: cls="ball-hot"
        elif freq_map and ct and freq_map.get(n,0)<=ct: cls="ball-cold"
        elif draws_since and draws_since.get(n,0)>=5: cls="ball-due"
        else: cls="ball-norm"
        html+=f"<span class='ball {cls}'>{n:02d}</span>"
    return html

def render_ticket_balls(nums, matched_set=None):
    """Render a saved ticket's numbers, highlighting any that matched a draw."""
    matched_set = matched_set or set()
    html=""
    for n in nums:
        cls = "ball-match" if n in matched_set else "ball-norm"
        html+=f"<span class='ball {cls}'>{n:02d}</span>"
    return html

def check_ticket_against_draws(ticket_nums, ticket_bonus, df, game_key):
    """Compare a saved ticket against every loaded draw for its game.
    Returns list of dicts, most recent first, each with match count/prize tier."""
    results = []
    tnums = set(ticket_nums)
    for _, row in df.sort_values("date", ascending=False).iterrows():
        dnums = set(row["numbers"])
        matched = tnums & dnums
        bonus_hit = (ticket_bonus is not None and ticket_bonus == row["bonus"])
        results.append({
            "date": row["date"],
            "matched": matched,
            "match_count": len(matched),
            "bonus_hit": bonus_hit,
            "draw_numbers": row["numbers"],
            "draw_bonus": row["bonus"],
        })
    return results

def best_ticket_result(ticket_nums, ticket_bonus, df, game_key):
    """Return the single best (highest-match) result for a ticket across all draws."""
    results = check_ticket_against_draws(ticket_nums, ticket_bonus, df, game_key)
    if not results:
        return None
    return max(results, key=lambda r: (r["match_count"], r["bonus_hit"]))

PRIZE_TIER_LABELS = {
    "lotto_max":   {7:"🎉 JACKPOT (7/7)", 6:"6/7 — major prize", 5:"5/7 — solid win", 4:"4/7 — small win", 3:"3/7 — free play"},
    "lotto_649":   {6:"🎉 JACKPOT (6/6)", 5:"5/6 — major prize", 4:"4/6 — small win", 3:"3/6 — free play"},
    "western_649": {6:"🎉 JACKPOT (6/6)", 5:"5/6 — major prize", 4:"4/6 — small win", 3:"3/6 — free play"},
    "western_max": {7:"🎉 JACKPOT (7/7)", 6:"6/7 — major prize", 5:"5/7 — solid win", 4:"4/7 — small win", 3:"3/7 — free play"},
    "daily_grand": {5:"🎉 JACKPOT (5/5)", 4:"4/5 — solid win", 3:"3/5 — small win"},
}

def prize_tier_label(game_key, match_count):
    return PRIZE_TIER_LABELS.get(game_key, {}).get(match_count, f"{match_count} matched — no prize")

# ════════════════════════════════════════════════════════════════════════════════
# HEADER
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div style='background:linear-gradient(90deg,#040c1c,#071428,#040c1c);padding:18px 28px;
margin:-1rem -1rem 0;border-bottom:2px solid #00f0ff;
display:flex;align-items:center;justify-content:space-between;
box-shadow:0 4px 24px rgba(0,240,255,0.15);'>
<div>
<span style='font-size:28px;font-weight:900;color:#00f0ff;letter-spacing:4px;
text-shadow:0 0 20px rgba(0,240,255,0.5);'>🔮 LOTTO ORACLE</span>
<span style='font-size:11px;color:#3a6a8a;margin-left:16px;letter-spacing:3px;'>V14.1 · MULTI-GAME EDITION</span>
</div>
<a href='https://www.playalberta.ca' target='_blank' style='text-decoration:none;'>
<div style='background:linear-gradient(135deg,#0055a4,#003d7a);border:1px solid #0077cc;
border-radius:10px;padding:10px 20px;color:#fff;font-size:13px;font-weight:800;
letter-spacing:1px;box-shadow:0 0 12px rgba(0,100,200,0.4);'>🎰 PLAY ALBERTA</div></a>
</div>
""", unsafe_allow_html=True)

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

g1,g2,g3,g4,g5=st.columns(5)
with g1:
    if st.button("🔮 Lotto Max",   use_container_width=True): st.session_state["game"]="lotto_max"
with g2:
    if st.button("6️⃣ Lotto 6/49",  use_container_width=True): st.session_state["game"]="lotto_649"
with g3:
    if st.button("🌾 Western 649", use_container_width=True): st.session_state["game"]="western_649"
with g4:
    if st.button("⭐ Western Max",  use_container_width=True): st.session_state["game"]="western_max"
with g5:
    if st.button("👑 Daily Grand",  use_container_width=True): st.session_state["game"]="daily_grand"

game_key=st.session_state.get("game","lotto_max")
ginfo=GAMES[game_key]; gcolor=ginfo["color"]
balls_per_draw=ginfo["balls"]; pool=ginfo["pool"]

st.markdown(
    f"<div style='background:linear-gradient(90deg,rgba(0,0,0,0.4),rgba(0,0,0,0.2));padding:10px 18px;"
    f"border-radius:10px;margin:8px 0;border-left:4px solid {gcolor};'>"
    f"<span style='font-size:14px;color:{gcolor};font-weight:800;letter-spacing:2px;'>"
    f"{ginfo['emoji']} {ginfo['name'].upper()} &nbsp;·&nbsp; {balls_per_draw} balls &nbsp;·&nbsp; 1–{pool}"
    f"{' + Grand Number 1–7' if game_key=='daily_grand' else ''}"
    f" &nbsp;·&nbsp; Draws: {ginfo['draws']}</span></div>",unsafe_allow_html=True)

p1,p2,p3,p4,p5,p6,p7=st.columns(7)
with p1:
    if st.button("📊 Dashboard",   use_container_width=True): st.session_state["pg"]="d"
with p2:
    if st.button("🎯 Oracle",      use_container_width=True): st.session_state["pg"]="o"
with p3:
    if st.button("🔬 Research",    use_container_width=True): st.session_state["pg"]="r"
with p4:
    if st.button("🎟️ My Tickets",  use_container_width=True): st.session_state["pg"]="t"
with p5:
    if st.button("🏆 Winners",     use_container_width=True): st.session_state["pg"]="w"
with p6:
    if st.button("🎫 Scratch Hub", use_container_width=True): st.session_state["pg"]="s"
with p7:
    if st.button("⚙️ Settings",    use_container_width=True): st.session_state["pg"]="x"

st.divider()
pg=st.session_state.get("pg","d")

raw_draws,data_source,is_live=get_draws(game_key)
df=build_df(raw_draws,balls_per_draw)
freq_map,draws_since,sums=compute_stats(df,pool)
sorted_freq=sorted(freq_map.items(),key=lambda x:x[1],reverse=True)
hot_numbers=[n for n,_ in sorted_freq[:10]]
due_numbers=sorted(draws_since.items(),key=lambda x:x[1],reverse=True)[:10]
avg_freq=np.mean(list(freq_map.values()))
hot_threshold=avg_freq*1.3; cold_threshold=avg_freq*0.6
badge="🟢 LIVE" if is_live else "🟡 BUILT-IN"

# ════════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ════════════════════════════════════════════════════════════════════════════════
if pg=="d":
    st.markdown(f"<span style='font-size:11px;color:{'#00ff9d' if is_live else '#ffc940'};'>"
                f"{badge} · {len(df)} draws · {data_source}</span>",unsafe_allow_html=True)
    st.markdown(f"<h2 style='color:#00f0ff;font-weight:900;text-shadow:0 0 10px rgba(0,240,255,0.4);'>{ginfo['emoji']} {ginfo['name']} — Dashboard</h2>",unsafe_allow_html=True)
    latest=df.sort_values("date",ascending=False).iloc[0]
    c1,c2,c3,c4=st.columns(4)
    with c1: st.metric("Draws Loaded",len(df))
    with c2: st.metric("Avg Draw Sum",int(np.mean(sums)))
    with c3: st.metric("🔥 Hottest #",sorted_freq[0][0],f"{sorted_freq[0][1]} hits")
    with c4: st.metric("⏳ Most Overdue",due_numbers[0][0],f"{due_numbers[0][1]} draws ago")

    st.markdown(f"<p style='color:#ffc940;font-weight:800;font-size:15px;'>⭐ Most Recent Draw — {latest['date'].strftime('%B %d, %Y')}</p>",unsafe_allow_html=True)
    bonus_label="👑 Grand #" if game_key=="daily_grand" else "⭐ Bonus:"
    bh=render_balls(latest["numbers"],freq_map,draws_since,pool,hot_threshold,cold_threshold)
    bb=f"<span class='ball ball-grand'>{latest['bonus']:02d}</span>"
    st.markdown(f"<div style='margin:8px 0;'>{bh} &nbsp; {bonus_label} {bb}</div>",unsafe_allow_html=True)
    st.caption("🔴=Hot  🔵=Cold  🟡=Overdue  🩵=Normal")

    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>📊 Number Frequency</h3>",unsafe_allow_html=True)
    nums_l=list(range(1,pool+1)); hits_l=[freq_map[n] for n in nums_l]
    bar_cols=[gcolor if h>=hot_threshold else "#1e3a6e" if h<=cold_threshold else "#2a5298" for h in hits_l]
    fig=go.Figure(go.Bar(x=nums_l,y=hits_l,marker_color=bar_cols,
                         hovertemplate="<b>Number %{x}</b><br>Hits: %{y}<extra></extra>"))
    fig.add_hline(y=avg_freq,line_dash="dot",line_color="#ffc940",
                  annotation_text=f"Avg {avg_freq:.1f}",annotation_font_color="#ffc940")
    fig.update_layout(template="plotly_dark",height=280,margin=dict(l=10,r=10,t=10,b=10),
                      xaxis=dict(dtick=1,tickfont=dict(size=9)),plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
    st.plotly_chart(fig,use_container_width=True)

    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>📋 Recent Draws</h3>",unsafe_allow_html=True)
    recent=df.sort_values("date",ascending=False).head(15).copy()
    recent["Numbers"]=recent["numbers"].apply(lambda x:"  ".join(f"{n:02d}" for n in x))
    recent["Sum"]=recent["numbers"].apply(sum)
    recent["O/E"]=recent["numbers"].apply(lambda x:f"{sum(1 for n in x if n%2==1)}O/{sum(1 for n in x if n%2==0)}E")
    st.dataframe(recent[["date","Numbers","bonus","Sum","O/E"]].rename(
        columns={"date":"Date","bonus":"Bonus" if game_key!="daily_grand" else "Grand #"}),
        use_container_width=True,hide_index=True)

# ════════════════════════════════════════════════════════════════════════════════
# ORACLE
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="o":
    st.markdown(f"<h2 style='color:#00f0ff;font-weight:900;text-shadow:0 0 10px rgba(0,240,255,0.4);'>🎯 {ginfo['name']} — Predictive Oracle</h2>",unsafe_allow_html=True)
    moon_label=get_moon_phase_label()
    sign_label=ASTRO_LUCKY[datetime.now().month]["sign"]
    st.markdown(
        f"<div style='background:linear-gradient(90deg,rgba(0,0,30,0.6),rgba(0,0,50,0.3));"
        f"border:1px solid rgba(212,175,55,0.3);border-radius:10px;padding:10px 18px;margin-bottom:12px;'>"
        f"<span style='color:#d4af37;font-weight:700;'>🌙 {moon_label}</span>"
        f"&nbsp;&nbsp;|&nbsp;&nbsp;<span style='color:#a080ff;'>♈ Ruling Sign: {sign_label}</span>"
        f"</div>",unsafe_allow_html=True)

    # ── Time window selector ──
    st.markdown("<p style='color:#ffe44d;font-weight:700;margin-bottom:4px;'>📅 Analysis Window</p>",unsafe_allow_html=True)
    win_col1,win_col2,win_col3=st.columns(3)
    with win_col1: btn_3m=st.button("3 Months",use_container_width=True,key="win_3m")
    with win_col2: btn_6m=st.button("6 Months",use_container_width=True,key="win_6m")
    with win_col3: btn_1y=st.button("1 Year",  use_container_width=True,key="win_1y")
    if btn_3m: st.session_state["oracle_window"]=90
    if btn_6m: st.session_state["oracle_window"]=180
    if btn_1y: st.session_state["oracle_window"]=365
    oracle_days=st.session_state.get("oracle_window",365)
    window_label={90:"3 Months",180:"6 Months",365:"1 Year"}[oracle_days]
    cutoff=pd.Timestamp.now()-pd.Timedelta(days=oracle_days)
    df_win=df[df["date"]>=cutoff]
    if len(df_win)<5: df_win=df  # not enough data, use all
    win_freq_map,win_draws_since,win_sums=compute_stats(df_win,pool)
    win_avg=np.mean(list(win_freq_map.values()))
    win_hot_thr=win_avg*1.3; win_cold_thr=win_avg*0.6
    st.markdown(
        f"<div style='background:rgba(0,240,255,0.06);border:1px solid rgba(0,240,255,0.2);"
        f"border-radius:8px;padding:8px 14px;margin-bottom:10px;'>"
        f"<span style='color:#00f0ff;font-weight:700;'>📊 Using: {window_label}</span>"
        f"<span style='color:#ffe44d;'> · {len(df_win)} draws · "
        f"{df_win['date'].min().strftime('%b %d, %Y')} → {df_win['date'].max().strftime('%b %d, %Y')}</span>"
        f"</div>",unsafe_allow_html=True)

    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>🔮 Oracle's 4 Best Ticket Suggestions</h3>",unsafe_allow_html=True)
    st.caption("⚠️ Best-guess only — based on statistics, astrology & numerology. Lottery draws are random. Play responsibly.")
    oracle_tickets=build_oracle_tickets(win_freq_map,win_draws_since,pool,balls_per_draw)
    for tk in oracle_tickets:
        bh=render_balls(tk["nums"],win_freq_map,win_draws_since,pool,win_hot_thr,win_cold_thr)
        if game_key=="daily_grand":
            gn=random.choice(range(1,8))
            extra=f" &nbsp; 👑 <span class='ball ball-grand'>{gn:02d}</span>"
        else: extra=""
        st.markdown(
            f"<div style='background:linear-gradient(135deg,rgba(0,0,0,0.5),rgba(5,15,35,0.8));"
            f"border-left:4px solid {tk['color']};border-radius:10px;padding:16px 20px;margin-bottom:14px;'>"
            f"<div style='font-size:15px;font-weight:800;color:{tk['color']};margin-bottom:8px;'>{tk['label']}</div>"
            f"<div style='margin-bottom:10px;'>{bh}{extra}</div>"
            f"<div style='font-size:12px;color:#ffe44d;line-height:1.6;'>{tk['reason']}</div>"
            f"</div>",unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<h3 style='color:#ffc940;font-weight:800;'>⚡ Custom Ticket Generator</h3>",unsafe_allow_html=True)
    strategy=st.selectbox("Strategy",["Blended","Balanced","Hot Numbers","Due Numbers","Cold Numbers","Random"])
    num_tickets=st.slider("Tickets to Generate",1,8,4)
    sum_min,sum_max=st.slider("Target Sum Range",10,500,(int(np.mean(win_sums)*0.8),int(np.mean(win_sums)*1.2)))
    odd_opts=["Any"]+[f"{k}O/{balls_per_draw-k}E" for k in range(balls_per_draw+1)]
    odd_target=st.radio("Odd/Even Filter",odd_opts[:5],horizontal=True)

    def pick_ticket(strat,s_min,s_max,ot):
        pool_list=list(range(1,pool+1))
        bsc=blend_scores(win_freq_map,win_draws_since,pool)
        for _ in range(500):
            if strat=="Blended":        w=[bsc[n]+0.05 for n in pool_list]
            elif strat=="Hot Numbers":  w=[win_freq_map.get(n,1)**2 for n in pool_list]
            elif strat=="Due Numbers":  w=[win_draws_since.get(n,1)**2 for n in pool_list]
            elif strat=="Cold Numbers": mx=max(win_freq_map.values()); w=[mx-win_freq_map.get(n,0)+1 for n in pool_list]
            elif strat=="Balanced":
                wf=[win_freq_map.get(n,1) for n in pool_list]; wd=[win_draws_since.get(n,1) for n in pool_list]
                w=[0.4*f+0.4*d+0.2 for f,d in zip(wf,wd)]
            else: w=[1]*len(pool_list)
            tot=sum(w); probs=[x/tot for x in w]
            t=sorted(np.random.choice(pool_list,size=balls_per_draw,replace=False,p=probs).tolist())
            s=sum(t)
            if s<s_min or s>s_max: continue
            on=sum(1 for n in t if n%2==1)
            if ot!="Any" and ot!=f"{on}O/{balls_per_draw-on}E": continue
            return t
        return sorted(random.sample(list(range(1,pool+1)),balls_per_draw))

    if st.button("⚡ GENERATE TICKETS",type="primary",use_container_width=True):
        st.session_state[f"tickets_{game_key}"]=[pick_ticket(strategy,sum_min,sum_max,odd_target) for _ in range(num_tickets)]

    tkey=f"tickets_{game_key}"
    if tkey in st.session_state:
        st.markdown("<h3 style='color:#00ff9d;font-weight:800;'>🎟️ Generated Tickets</h3>",unsafe_allow_html=True)
        for i,t in enumerate(st.session_state[tkey]):
            bonus=random.randint(1,pool); s=sum(t); on=sum(1 for n in t if n%2==1)
            bh=render_balls(t,freq_map,draws_since,pool,hot_threshold,cold_threshold)
            bb=f"<span class='ball ball-grand'>{bonus:02d}</span>"
            st.markdown(
                f"<div style='background:rgba(0,10,30,0.5);border:1px solid rgba(0,240,255,0.1);"
                f"border-radius:8px;padding:10px 14px;margin-bottom:8px;'>"
                f"<span style='color:#6a9abf;font-size:12px;font-weight:700;'>T{i+1}</span> &nbsp; "
                f"{bh} &nbsp; ⭐{bb} &nbsp;"
                f"<span style='color:#4a7a9f;font-size:11px;'> Sum:{s} · {on}O/{balls_per_draw-on}E</span></div>",
                unsafe_allow_html=True)
        st.caption("🔴=Hot · 🔵=Cold · 🟡=Overdue · ⭐=Bonus")
        fig_s=go.Figure()
        fig_s.add_trace(go.Histogram(x=sums,nbinsx=20,name="Historical",marker_color="#0d2a4a",opacity=0.8))
        tc=["#00f0ff","#ffc940","#ff4e1a","#7b2fff","#00ff9d","#ff2fcb","#ffffff","#00ccff"]
        for i,t in enumerate(st.session_state[tkey]):
            fig_s.add_vline(x=sum(t),line_color=tc[i%len(tc)],line_width=2,
                            annotation_text=f"T{i+1}",annotation_font_color=tc[i%len(tc)],annotation_font_size=10)
        fig_s.update_layout(template="plotly_dark",height=180,margin=dict(l=10,r=10,t=10,b=10),
                            plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
        st.plotly_chart(fig_s,use_container_width=True)

    # ════════════════════════════════════════════════════════════════════════
    # V14.1 — BIRTHDAY & LUCKY NUMBERS  /  AVOID THE CROWD
    # Honest note: neither mode changes the odds. They change how many people
    # you'd share a jackpot with. See pickmodes.py for the research basis.
    # ════════════════════════════════════════════════════════════════════════
    _last=sorted(df.sort_values("date",ascending=False).iloc[0]["numbers"]) if len(df) else []

    def _crowd_card(label,t,color,note=""):
        sc,why=crowd_score(t,pool,_last); lv,lc=crowd_label(sc)
        extra=""
        if game_key=="daily_grand":
            extra=f" &nbsp; 👑 <span class='ball ball-grand'>{random.randint(1,ginfo.get('grand_pool',7)):02d}</span>"
        bh=render_balls(t,freq_map,draws_since,pool,hot_threshold,cold_threshold)
        why_txt=" · ".join(why[:3]) if why else "nothing that crowds commonly play"
        st.markdown(
            f"<div style='background:rgba(0,10,30,0.55);border:1px solid rgba(0,240,255,0.12);"
            f"border-left:4px solid {color};border-radius:8px;padding:10px 14px;margin-bottom:8px;'>"
            f"<span style='color:{color};font-weight:800;font-size:13px;'>{label}</span><br>"
            f"{bh}{extra}<br>"
            f"<span style='font-size:12px;color:#6a9abf;'>Crowd risk: </span>"
            f"<span style='font-size:12px;font-weight:800;color:{lc};'>{lv} ({sc}/100)</span>"
            f"<span style='font-size:11px;color:#4a7a9f;'> — {why_txt}</span>"
            + (f"<br><span style='font-size:12px;color:#ffe44d;'>{note}</span>" if note else "")
            + "</div>",unsafe_allow_html=True)

    # ── 👑 Daily Grand: Grand Number (crown) tracker ──
    if game_key=="daily_grand" and len(df):
        gp=ginfo.get("grand_pool",7)
        _gdf=df.sort_values("date",ascending=False)
        _gb=[int(b) for b in _gdf["bonus"].tolist() if 1<=int(b)<=gp]
        st.markdown("---")
        st.markdown("<h3 style='color:#d4af37;font-weight:800;'>👑 Grand Number Tracker</h3>",unsafe_allow_html=True)
        st.markdown(
            f"<div style='background:rgba(212,175,55,0.08);border:1px solid rgba(212,175,55,0.35);"
            f"border-radius:10px;padding:10px 16px;margin-bottom:10px;'>"
            f"<span style='color:#f0d060;font-weight:800;font-size:15px;'>Next draw: every Grand Number is 1 in {gp} "
            f"({100/gp:.1f}%)</span><br><span style='color:#9ab;font-size:12px;'>The crown ball has no memory. "
            f"History below shows what happened, not what will happen.</span></div>",unsafe_allow_html=True)
        st.markdown("<p style='color:#ffe44d;font-weight:700;margin:4px 0;'>Last 10 draws</p>",unsafe_allow_html=True)
        for _, r in _gdf.head(10).iterrows():
            st.markdown(
                f"<div style='display:flex;align-items:center;gap:10px;padding:3px 0;border-bottom:1px solid rgba(212,175,55,0.1);'>"
                f"<span style='color:#6a9abf;font-size:12px;width:92px;'>{r['date']:%a %b %d}</span>"
                f"{render_balls(sorted(r['numbers']),freq_map,draws_since,pool,hot_threshold,cold_threshold)}"
                f" 👑 <span class='ball ball-grand'>{int(r['bonus']):02d}</span></div>",unsafe_allow_html=True)
        _gdates=[f"{d:%b %d}" for d,b in zip(_gdf["date"],_gdf["bonus"]) if 1<=int(b)<=gp]
        _gw=st.select_slider("Hot / cold window (draws)",options=[10,20,30,50,100],value=20,key="gn_win")
        _rows,_gpv=grand_number_stats(_gb,gp,_gdates,_gw)
        _hits={r["Grand #"]:r[f"In last {_gw}"] for r in _rows}
        _since={r["Grand #"]:r["Draws since"] for r in _rows}
        _hot=sorted(_hits,key=lambda g:(-_hits[g],g))[:2]
        _cold=sorted(_hits,key=lambda g:(_hits[g],g))[:2]
        _over=sorted(_since,key=lambda g:(-_since[g],g))[:2]
        def _chip(g,sub): return (f"<span class='ball ball-grand'>{g:02d}</span>"
                                  f"<span style='color:#9ab;font-size:11px;margin-right:12px;'> {sub}</span>")
        hc1,hc2,hc3=st.columns(3)
        with hc1:
            st.markdown("<b style='color:#ff4e1a;'>🔥 Hot</b><br>"+"".join(_chip(g,f"{_hits[g]}× in {_gw}") for g in _hot),unsafe_allow_html=True)
        with hc2:
            st.markdown("<b style='color:#00ccff;'>🧊 Cold</b><br>"+"".join(_chip(g,f"{_hits[g]}× in {_gw}") for g in _cold),unsafe_allow_html=True)
        with hc3:
            st.markdown("<b style='color:#ffc940;'>⏳ Overdue</b><br>"+"".join(_chip(g,f"{_since[g]} draws ago") for g in _over),unsafe_allow_html=True)
        st.caption(f"Every one of these is still {100/gp:.1f}% for the next draw. Hot, cold and overdue describe the past only.")

        _fig_g=go.Figure()
        _fig_g.add_trace(go.Bar(x=[f"{r['Grand #']}" for r in _rows],y=[r["Share %"] for r in _rows],
                                marker_color="#d4af37",name=f"Share of {len(_gb)} draws",
                                text=[f"{r['Share %']}%" for r in _rows],textposition="outside"))
        _fig_g.add_hline(y=100/gp,line_color="#00f0ff",line_dash="dash",
                         annotation_text=f"True chance {100/gp:.1f}%",annotation_font_color="#00f0ff")
        _fig_g.update_layout(template="plotly_dark",height=240,margin=dict(l=10,r=10,t=24,b=10),
                             plot_bgcolor="#050d1a",paper_bgcolor="#050d1a",yaxis_title="% of draws",
                             xaxis_title="Grand Number",showlegend=False)
        st.plotly_chart(_fig_g,use_container_width=True)

        # Draw map: which Grand Number came up in each of the last 30 draws (oldest left → newest right)
        _m=min(30,len(_gb)); _mb=_gb[:_m][::-1]; _md=_gdates[:_m][::-1]
        _z=[[1 if b==g else 0 for b in _mb] for g in range(1,gp+1)]
        _fig_m=go.Figure(go.Heatmap(z=_z,x=_md,y=[str(g) for g in range(1,gp+1)],showscale=False,
                                    colorscale=[[0,"#07142a"],[1,"#d4af37"]],xgap=2,ygap=2,
                                    hovertemplate="%{x}: Grand %{y}<extra></extra>"))
        _fig_m.update_layout(template="plotly_dark",height=230,margin=dict(l=10,r=10,t=28,b=10),
                             title=dict(text=f"👑 Draw map — last {_m} draws",font=dict(size=13,color="#f0d060")),
                             plot_bgcolor="#050d1a",paper_bgcolor="#050d1a",yaxis_title="Grand #")
        st.plotly_chart(_fig_m,use_container_width=True)

        st.dataframe(pd.DataFrame(_rows),hide_index=True,use_container_width=True)
        st.caption(f"Fairness check on {len(_gb)} crown draws: p={_gpv:.2f} "
                   + ("— spread is normal random noise." if _gpv>=0.05 else "— a bit uneven; check the data."))

        st.markdown("<p style='color:#ffe44d;font-weight:700;margin:6px 0 2px;'>👑 Pick my Grand Number</p>",unsafe_allow_html=True)
        pb1,pb2,pb3=st.columns(3)
        for _col,_mode,_lab in ((pb1,"random","🎲 RANDOM"),(pb2,"hot","🔥 HOT"),(pb3,"overdue","⏳ OVERDUE")):
            with _col:
                if st.button(_lab,use_container_width=True,key=f"gn_{_mode}"):
                    st.session_state["gn_pick_val"]=(grand_pick(_gb,_mode,gp,_gw),_mode)
        if "gn_pick_val" in st.session_state:
            _gv,_gm=st.session_state["gn_pick_val"]
            _why={"random":"picked at random",
                  "hot":f"came up most in the last {_gw} draws",
                  "overdue":f"hasn't come up for {_since.get(_gv,0)} draws"}[_gm]
            st.markdown(f"<div style='font-size:14px;color:#f0d060;'>Your Grand Number: "
                        f"<span class='ball ball-grand'>{_gv:02d}</span> "
                        f"<span style='color:#9ab;font-size:12px;'>— {_why}. Chance next draw: "
                        f"<b style='color:#00f0ff;'>{100/gp:.1f}%</b>, same as every other number.</span></div>",
                        unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<h3 style='color:#ff9ad5;font-weight:800;'>🎂 Birthday & Lucky Numbers</h3>",unsafe_allow_html=True)
    st.markdown(
        "<div style='font-size:12px;color:#9ab;margin-bottom:6px;'>Uses your special dates and lucky numbers, "
        "then fills the rest with numbers above 31 that birthday players rarely pick. "
        "<b style='color:#ffc940;'>Your odds stay exactly the same</b> — but an all-birthday ticket "
        "is shared with far more people if it wins.</div>",unsafe_allow_html=True)
    bc1,bc2=st.columns(2)
    with bc1:
        bdays=st.text_input("Special dates (YYYY-MM-DD, comma separated)",
                            key=f"bd_dates_{game_key}",placeholder="1980-07-14, 2012-03-02")
    with bc2:
        blucky=st.text_input("Lucky numbers (comma separated)",key=f"bd_lucky_{game_key}",placeholder="8, 23")
    bkeep=st.slider("How many of your numbers to keep",1,balls_per_draw-1,min(3,balls_per_draw-1),
                    key=f"bd_keep_{game_key}",help="Fewer keeps more of the ticket in the under-played high range.")
    if st.button("🎂 BUILD MY BIRTHDAY TICKET",use_container_width=True,key=f"bd_btn_{game_key}"):
        dts,bad=[],[]
        for x in [v.strip() for v in bdays.split(",") if v.strip()]:
            try: dts.append(datetime.strptime(x,"%Y-%m-%d").date())
            except ValueError: bad.append(x)
        lk=[int(v) for v in blucky.replace(" ","").split(",") if v.isdigit()]
        mean=birthday_numbers(dts,lk,pool)
        if bad: st.warning("Couldn't read: "+", ".join(bad)+" — use YYYY-MM-DD.")
        if not mean:
            st.info("Add at least one date or lucky number.")
        else:
            st.session_state[f"bd_res_{game_key}"]=(mean,
                classic_birthday_ticket(mean,balls_per_draw),
                crowd_dodger(balls_per_draw,pool,_last,keep=[n for n,_ in mean][:bkeep]))
    bres=st.session_state.get(f"bd_res_{game_key}")
    if bres:
        mean,classic,smart=bres
        st.caption("Your numbers: "+" · ".join(f"{n} ({w})" for n,w in mean[:balls_per_draw]))
        _crowd_card("TYPICAL BIRTHDAY TICKET (what most people do)",classic,"#ff4e1a",
                    "Same odds, but many players hold tickets like this.")
        _crowd_card("SMART BIRTHDAY TICKET (your numbers + under-played fill)",smart,"#00ff9d",
                    "Same odds, fewer people to split with.")

    st.markdown("---")
    st.markdown("<h3 style='color:#00ff9d;font-weight:800;'>🛡️ Avoid the Crowd</h3>",unsafe_allow_html=True)
    st.markdown(
        "<div style='font-size:12px;color:#9ab;margin-bottom:6px;'>Every combination has the same chance. "
        "This picks random tickets that <b>don't</b> look like what crowds play (birthdays, 7 & 11, runs, "
        "neat patterns, last draw), so a win is less likely to be split. "
        "In 2022 the pattern 9-18-27-36-45-54 won a Philippine jackpot — split 433 ways.</div>",
        unsafe_allow_html=True)
    cn=st.slider("Tickets",1,10,3,key=f"cd_n_{game_key}")
    if st.button("🛡️ GENERATE CROWD-DODGER TICKETS",use_container_width=True,key=f"cd_btn_{game_key}"):
        st.session_state[f"cd_res_{game_key}"]=[crowd_dodger(balls_per_draw,pool,_last) for _ in range(cn)]
    for i,t in enumerate(st.session_state.get(f"cd_res_{game_key}",[])):
        _crowd_card(f"CROWD-DODGER T{i+1}",t,"#00f0ff")

    with st.expander("🧪 Is this lottery actually random? (fairness check)"):
        _fdf=df[df["date"]>=pd.Timestamp("2026-04-14")] if game_key=="lotto_max" else df
        chi2,dof,pv=uniformity_check(_fdf["numbers"].tolist(),pool)
        verdict=("consistent with a fair, random draw — hot/cold streaks here are normal noise"
                 if pv>=0.05 else "a little uneven (check data — or a pool change mid-history)")
        st.markdown(
            f"<span style='color:#9ab;font-size:13px;'>Chi-square over {len(_fdf)} draws: "
            f"χ²={chi2:.1f}, df={dof}, p={pv:.2f} → <b style='color:#00f0ff;'>{verdict}</b>.</span>",
            unsafe_allow_html=True)
        if game_key=="lotto_max":
            st.caption("Lotto Max went from 1–50 to 1–52 in April 2026, so this check only uses draws since then.")


# ════════════════════════════════════════════════════════════════════════════════
# RESEARCH
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="r":
    st.markdown(f"<h2 style='color:#00f0ff;font-weight:900;text-shadow:0 0 10px rgba(0,240,255,0.4);'>🔬 {ginfo['name']} — Research Terminal</h2>",unsafe_allow_html=True)

    PERIODS={"Last 15 Draws":15,"Last 40 Draws":40,"Last 100 Draws":100,"All Draws":min(400,len(df))}
    if "research_period" not in st.session_state: st.session_state.research_period="Last 40 Draws"

    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>📅 Analysis Period</h3>",unsafe_allow_html=True)
    pc=st.columns(4)
    for i,(lbl,nd) in enumerate(PERIODS.items()):
        with pc[i]:
            active=st.session_state.research_period==lbl
            col=gcolor if active else "#2a5298"
            st.markdown(
                f"<div style='background:linear-gradient(135deg,{col}22,{col}11);"
                f"border:2px solid {col if active else '#1a3a6e'};border-radius:10px;"
                f"padding:8px;text-align:center;margin-bottom:4px;'>"
                f"<span style='color:{col if active else '#6a9abf'};font-weight:{'900' if active else '600'};font-size:12px;'>"
                f"{'✅ ' if active else ''}{lbl}</span></div>",unsafe_allow_html=True)
            if st.button(lbl,key=f"period_{lbl}",use_container_width=True):
                st.session_state.research_period=lbl; st.rerun()

    n_draws=PERIODS[st.session_state.research_period]
    fm_w,ds_w=compute_stats_window(df,pool,n_draws)
    sf_w=sorted(fm_w.items(),key=lambda x:x[1],reverse=True)
    avg_w=np.mean(list(fm_w.values()))
    ht_w=avg_w*1.3; ct_w=avg_w*0.6

    st.markdown("---")
    show_comprehensive=st.toggle("🔭 Comprehensive Multi-Period Comparison",value=False)

    if show_comprehensive:
        st.markdown("<h3 style='color:#ffc940;font-weight:800;'>🔭 All Periods Compared</h3>",unsafe_allow_html=True)
        colors_c=["#00f0ff","#ffc940","#00ff9d","#ff6b35"]
        ctab1,ctab2,ctab3=st.tabs(["🔥 Hot","❄️ Cold","⏳ Overdue"])

        with ctab1:
            fig_comp=go.Figure()
            ref_fm,_=compute_stats_window(df,pool,15)
            ref_sf=sorted(ref_fm.items(),key=lambda x:x[1],reverse=True)
            top_nums=[n for n,_ in ref_sf[:12]]
            for i,(lbl,nd) in enumerate(PERIODS.items()):
                fm_c,_=compute_stats_window(df,pool,nd)
                fig_comp.add_trace(go.Bar(name=lbl,x=[str(n) for n in top_nums],
                                          y=[fm_c.get(n,0) for n in top_nums],marker_color=colors_c[i],opacity=0.85))
            fig_comp.update_layout(template="plotly_dark",height=320,barmode="group",
                                   margin=dict(l=10,r=10,t=10,b=10),plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
            st.plotly_chart(fig_comp,use_container_width=True)

        with ctab2:
            fig_cold=go.Figure()
            cold_nums=[n for n,_ in sorted(ref_fm.items(),key=lambda x:x[1])[:12]]
            for i,(lbl,nd) in enumerate(PERIODS.items()):
                fm_c,_=compute_stats_window(df,pool,nd)
                fig_cold.add_trace(go.Bar(name=lbl,x=[str(n) for n in cold_nums],
                                          y=[fm_c.get(n,0) for n in cold_nums],marker_color=colors_c[i],opacity=0.85))
            fig_cold.update_layout(template="plotly_dark",height=320,barmode="group",
                                   margin=dict(l=10,r=10,t=10,b=10),plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
            st.plotly_chart(fig_cold,use_container_width=True)

        with ctab3:
            cc1,cc2,cc3,cc4=st.columns(4)
            for col,(lbl,nd) in zip([cc1,cc2,cc3,cc4],PERIODS.items()):
                _,ds_c=compute_stats_window(df,pool,nd)
                due_c=sorted(ds_c.items(),key=lambda x:x[1],reverse=True)[:10]
                mx=due_c[0][1] if due_c else 1
                with col:
                    st.markdown(f"<div style='color:{gcolor};font-weight:700;font-size:12px;margin-bottom:6px;'>{lbl}</div>",unsafe_allow_html=True)
                    for n,since in due_c:
                        bw=int(since/mx*100)
                        st.markdown(
                            f"<div style='display:flex;align-items:center;margin:2px 0;'>"
                            f"<span style='color:#ffc940;font-weight:700;width:26px;font-size:12px;'>{n:02d}</span>"
                            f"<div style='background:#0a1428;border-radius:3px;flex:1;height:10px;margin:0 5px;'>"
                            f"<div style='background:{gcolor};width:{bw}%;height:100%;border-radius:3px;opacity:0.8;'></div></div>"
                            f"<span style='color:#4a7a9f;font-size:10px;'>{since}d</span></div>",unsafe_allow_html=True)
        st.markdown("---")

    # ── FIX 1: Bright visible heading ──
    st.markdown(
        f"<div style='background:linear-gradient(90deg,rgba(0,240,255,0.08),rgba(0,240,255,0.02));"
        f"border-left:4px solid #00f0ff;border-radius:10px;padding:12px 20px;margin:8px 0 16px 0;'>"
        f"<span style='font-size:20px;font-weight:900;color:#00f0ff;"
        f"text-shadow:0 0 12px rgba(0,240,255,0.6);letter-spacing:1px;'>"
        f"🔥❄️⏳ Hot · Cold · Overdue</span>"
        f"<span style='font-size:14px;color:#ffc940;font-weight:700;margin-left:12px;'>"
        f"— {st.session_state.research_period}</span></div>",
        unsafe_allow_html=True)

    rh,rc,rd=st.columns(3)

    with rh:
        st.markdown(
            f"<div style='background:linear-gradient(135deg,rgba(255,80,0,0.15),rgba(255,80,0,0.05));"
            f"border:1px solid rgba(255,80,0,0.3);border-radius:10px;padding:14px;'>",unsafe_allow_html=True)
        st.markdown("<div style='color:#ff5000;font-size:13px;font-weight:800;margin-bottom:10px;'>🔥 HOTTEST 10</div>",unsafe_allow_html=True)
        for n,hits in sf_w[:10]:
            bw=min(int(hits/max(1,sf_w[0][1])*100),100)
            st.markdown(
                f"<div style='display:flex;align-items:center;margin:3px 0;'>"
                f"<span class='ball ball-hot'>{n:02d}</span>"
                f"<div style='background:#1a0a00;border-radius:4px;flex:1;height:10px;margin:0 8px;'>"
                f"<div style='background:#ff5000;width:{bw}%;height:100%;border-radius:4px;'></div></div>"
                f"<span style='color:#ff8040;font-size:11px;font-weight:700;'>{hits}×</span></div>",unsafe_allow_html=True)
        st.markdown("</div>",unsafe_allow_html=True)

    with rc:
        st.markdown(
            f"<div style='background:linear-gradient(135deg,rgba(0,100,255,0.15),rgba(0,100,255,0.05));"
            f"border:1px solid rgba(0,100,255,0.3);border-radius:10px;padding:14px;'>",unsafe_allow_html=True)
        st.markdown("<div style='color:#0064ff;font-size:13px;font-weight:800;margin-bottom:10px;'>❄️ COLDEST 10</div>",unsafe_allow_html=True)
        for n,hits in sf_w[-10:]:
            bw=max(5,int(hits/max(1,sf_w[0][1])*100))
            st.markdown(
                f"<div style='display:flex;align-items:center;margin:3px 0;'>"
                f"<span class='ball ball-cold'>{n:02d}</span>"
                f"<div style='background:#000a1a;border-radius:4px;flex:1;height:10px;margin:0 8px;'>"
                f"<div style='background:#0064ff;width:{bw}%;height:100%;border-radius:4px;'></div></div>"
                f"<span style='color:#60a0ff;font-size:11px;font-weight:700;'>{hits}×</span></div>",unsafe_allow_html=True)
        st.markdown("</div>",unsafe_allow_html=True)

    with rd:
        due_w=sorted(ds_w.items(),key=lambda x:x[1],reverse=True)[:10]
        mx_due=due_w[0][1] if due_w else 1
        st.markdown(
            f"<div style='background:linear-gradient(135deg,rgba(255,200,0,0.15),rgba(255,200,0,0.05));"
            f"border:1px solid rgba(255,200,0,0.3);border-radius:10px;padding:14px;'>",unsafe_allow_html=True)
        st.markdown("<div style='color:#ffc800;font-size:13px;font-weight:800;margin-bottom:10px;'>⏳ MOST OVERDUE</div>",unsafe_allow_html=True)
        for n,since in due_w:
            bw=int(since/mx_due*100)
            st.markdown(
                f"<div style='display:flex;align-items:center;margin:3px 0;'>"
                f"<span class='ball ball-due'>{n:02d}</span>"
                f"<div style='background:#1a1000;border-radius:4px;flex:1;height:10px;margin:0 8px;'>"
                f"<div style='background:#ffc800;width:{bw}%;height:100%;border-radius:4px;'></div></div>"
                f"<span style='color:#ffd840;font-size:11px;font-weight:700;'>{since}d</span></div>",unsafe_allow_html=True)
        st.markdown("</div>",unsafe_allow_html=True)

    st.markdown("---")

    tab1,tab_tri,tab2,tab3,tab4,tab5,tab6,tab7=st.tabs([
        "🔗 Pairs","🔺 Triplets","📅 Draw Day","🔢 Consecutive","📦 Groups","🎟️ Ticket Checker","🎲 Odds","Δ Delta"])

    with tab1:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>📊 Top 20 Number Pairs</p>",unsafe_allow_html=True)
        pairs=Counter()
        sub_df=df.sort_values("date",ascending=False).head(n_draws)
        for nums in sub_df["numbers"]:
            for a,b in combinations(sorted(nums),2): pairs[(a,b)]+=1
        top_p=pairs.most_common(20)
        pair_df=pd.DataFrame([(f"{a} + {b}",c) for (a,b),c in top_p],columns=["Pair","Count"])
        fig_p=px.bar(pair_df,x="Count",y="Pair",orientation="h",color="Count",
                     color_continuous_scale=[[0,"#0d2a4a"],[1,gcolor]])
        fig_p.update_layout(template="plotly_dark",height=500,margin=dict(l=10,r=10,t=10,b=10),
                            coloraxis_showscale=False,plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
        st.plotly_chart(fig_p,use_container_width=True)
        if st.toggle("🗺️ Show Pair Heatmap",value=False):
            mat=np.zeros((pool,pool))
            for (a,b),c in pairs.items(): mat[a-1][b-1]=c; mat[b-1][a-1]=c
            fig_h=go.Figure(go.Heatmap(z=mat,colorscale=[[0,"#050d1a"],[0.5,"#0d4080"],[1,gcolor]],
                                       hovertemplate="Num %{x+1} + Num %{y+1}<br>Times: %{z}<extra></extra>"))
            fig_h.update_layout(template="plotly_dark",height=500,margin=dict(l=10,r=10,t=10,b=10),
                                plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
            st.plotly_chart(fig_h,use_container_width=True)

    with tab_tri:
        sub_df=df.sort_values("date",ascending=False).head(n_draws)
        trip=Counter(); trip_last={}; run3=Counter(); run3_last={}; draws_with_run=0
        for dt,nums in zip(sub_df["date"],sub_df["numbers"]):   # newest first -> first hit is last seen
            s=sorted(nums); ss=set(s)
            for t in combinations(s,3):
                trip[t]+=1; trip_last.setdefault(t,dt)
            found_run=False
            for a in s:
                if a+1 in ss and a+2 in ss:
                    k=(a,a+1,a+2); run3[k]+=1; run3_last.setdefault(k,dt); found_run=True
            draws_with_run+=found_run
        nd=len(sub_df)
        exp=nd*math.comb(balls_per_draw,3)/math.comb(pool,3)
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>🔺 Top 20 Number Triplets</p>",unsafe_allow_html=True)
        st.caption(f"⚠️ By pure chance each of the {math.comb(pool,3):,} possible triplets is expected ≈ {exp:.2f}× in {nd} draws — "
                   "a triplet showing 3–4 hits is normal luck, not a signal. Shown for curiosity, not prediction.")
        def _tri_df(counter,last):
            return pd.DataFrame([(" + ".join(f"{n:02d}" for n in t),c,pd.to_datetime(last[t]).strftime("%Y-%m-%d"),
                                  f"{c/exp:.1f}×" if exp else "—") for t,c in counter.most_common(20)],
                                columns=["Triplet","Times","Last Seen","vs Chance"])
        tdf=_tri_df(trip,trip_last)
        fig_t=px.bar(tdf,x="Times",y="Triplet",orientation="h",color="Times",
                     color_continuous_scale=[[0,"#0d2a4a"],[1,gcolor]])
        fig_t.update_layout(template="plotly_dark",height=500,margin=dict(l=10,r=10,t=10,b=10),
                            coloraxis_showscale=False,plot_bgcolor="#050d1a",paper_bgcolor="#050d1a",
                            yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_t,use_container_width=True)
        st.dataframe(tdf,use_container_width=True,hide_index=True)
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>🔢 Consecutive Triplets (runs of 3, e.g. 14-15-16)</p>",unsafe_allow_html=True)
        if run3:
            st.dataframe(_tri_df(run3,run3_last).drop(columns=["vs Chance"]),use_container_width=True,hide_index=True)
            st.markdown(f"Draws containing a run of 3: **{draws_with_run}** of {nd} ({draws_with_run/nd*100:.0f}%)")
        else:
            st.info("No runs of 3 consecutive numbers in this period.")

    with tab2:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>📅 Do numbers favour certain draw days?</p>",unsafe_allow_html=True)
        sub_df=df.sort_values("date",ascending=False).head(n_draws).copy()
        sub_df["day"]=sub_df["date"].dt.day_name()
        days=sub_df["day"].unique()
        if len(days)>=2:
            day_freq={}
            for day in days:
                day_draws=sub_df[sub_df["day"]==day]
                day_freq[day]=Counter([n for nums in day_draws["numbers"] for n in nums])
            top10=[n for n,_ in sorted(freq_map.items(),key=lambda x:x[1],reverse=True)[:15]]
            fig_day=go.Figure()
            day_colors=["#00f0ff","#ffc940","#00ff9d","#ff6b35","#d4af37","#ff2fcb","#7b2fff"]
            for i,day in enumerate(sorted(days)):
                fig_day.add_trace(go.Bar(name=day,x=[str(n) for n in top10],
                                         y=[day_freq[day].get(n,0) for n in top10],
                                         marker_color=day_colors[i%len(day_colors)],opacity=0.85))
            fig_day.update_layout(template="plotly_dark",height=320,barmode="group",
                                  margin=dict(l=10,r=10,t=10,b=10),plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
            st.plotly_chart(fig_day,use_container_width=True)
        else: st.info("Need draws on multiple days to show this analysis.")

    with tab3:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>🔢 How often do consecutive number pairs appear?</p>",unsafe_allow_html=True)
        sub_df=df.sort_values("date",ascending=False).head(n_draws)
        consec=[sum(1 for i in range(len(sorted(nums))-1) if sorted(nums)[i+1]-sorted(nums)[i]==1) for nums in sub_df["numbers"]]
        cc=Counter(consec)
        fig_c=go.Figure(go.Bar(x=[f"{k} pairs" for k in sorted(cc)],y=[cc[k] for k in sorted(cc)],
                               marker_color=gcolor,opacity=0.85))
        fig_c.update_layout(template="plotly_dark",height=260,margin=dict(l=10,r=10,t=10,b=10),
                            plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
        st.plotly_chart(fig_c,use_container_width=True)
        st.markdown(f"Avg consecutive pairs per draw: **{np.mean(consec):.1f}**")

    with tab4:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>📦 Low / Mid / High number distribution</p>",unsafe_allow_html=True)
        third=pool//3
        sub_df=df.sort_values("date",ascending=False).head(n_draws)
        low_c=[sum(1 for n in nums if n<=third) for nums in sub_df["numbers"]]
        mid_c=[sum(1 for n in nums if third<n<=third*2) for nums in sub_df["numbers"]]
        hi_c =[sum(1 for n in nums if n>third*2) for nums in sub_df["numbers"]]
        fig_g=go.Figure()
        fig_g.add_trace(go.Histogram(x=low_c,name=f"Low (1–{third})",marker_color="#00f0ff",opacity=0.7,nbinsx=8))
        fig_g.add_trace(go.Histogram(x=mid_c,name=f"Mid ({third+1}–{third*2})",marker_color="#ffc940",opacity=0.7,nbinsx=8))
        fig_g.add_trace(go.Histogram(x=hi_c, name=f"High ({third*2+1}–{pool})",marker_color="#ff6b35",opacity=0.7,nbinsx=8))
        fig_g.update_layout(template="plotly_dark",height=280,barmode="overlay",
                            margin=dict(l=10,r=10,t=10,b=10),plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
        st.plotly_chart(fig_g,use_container_width=True)
        st.markdown(f"Avg: **Low={np.mean(low_c):.1f}** · **Mid={np.mean(mid_c):.1f}** · **High={np.mean(hi_c):.1f}**")

    with tab5:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>🎟️ Enter your numbers — see how close you've been historically</p>",unsafe_allow_html=True)
        user_nums=st.multiselect(f"Pick {balls_per_draw} numbers (1–{pool})",list(range(1,pool+1)),max_selections=balls_per_draw)
        if len(user_nums)==balls_per_draw:
            sub_df=df.sort_values("date",ascending=False).head(n_draws)
            results=[{"Date":row["date"].strftime("%Y-%m-%d"),
                      "Draw":" ".join(f"{n:02d}" for n in row["numbers"]),
                      "Matches":len(set(user_nums)&set(row["numbers"])),
                      "Bonus Match":row["bonus"] in user_nums}
                     for _,row in sub_df.iterrows()]
            res_df=pd.DataFrame(results)
            best=res_df["Matches"].max()
            c1t,c2t,c3t=st.columns(3)
            with c1t: st.metric("Best Match",f"{best}/{balls_per_draw}")
            with c2t: st.metric("Draws Checked",len(res_df))
            with c3t: st.metric("Bonus Matches",res_df["Bonus Match"].sum())
            mc=Counter(res_df["Matches"])
            fig_m=go.Figure(go.Bar(x=[f"{k} matches" for k in sorted(mc)],y=[mc[k] for k in sorted(mc)],
                                   marker_color=gcolor,opacity=0.85))
            fig_m.update_layout(template="plotly_dark",height=220,margin=dict(l=10,r=10,t=10,b=10),
                                plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
            st.plotly_chart(fig_m,use_container_width=True)
            st.dataframe(res_df[res_df["Matches"]>=2],use_container_width=True,hide_index=True)
        else: st.info(f"Select exactly {balls_per_draw} numbers above.")

    with tab6:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>🎲 Prize odds for each match level</p>",unsafe_allow_html=True)
        prize_data={
            "lotto_max":   {7:"1 in 33,294,800","6+B":"1 in 6,028,696",6:"1 in 218,530",5:"1 in 1,381","4+B":"1 in 1,105",4:"1 in 82.9",3:"1 in 8.5"},
            "lotto_649":   {6:"1 in 13,983,816",5:"1 in 55,492",4:"1 in 1,033",3:"1 in 56.7",2:"1 in 8.3"},
            "western_649": {6:"1 in 13,983,816",5:"1 in 55,492",4:"1 in 1,033",3:"1 in 56.7",2:"1 in 8.3"},
            "western_max": {7:"1 in 33,294,800",6:"1 in 218,530",5:"1 in 1,381",4:"1 in 82.9",3:"1 in 8.5"},
            "daily_grand": {5:"1 in 13,348,188","4+G":"1 in 1,909,073",4:"1 in 46,370",3:"1 in 1,109",2:"1 in 49.9"},
        }
        odds=prize_data.get(game_key,{})
        prize_colors=["#d4af37","#c0c0c0","#cd7f32","#4a9eff","#4a9eff","#4a9eff","#4a9eff"]
        for idx,(matches,odd) in enumerate(odds.items()):
            c=prize_colors[idx] if idx<len(prize_colors) else "#4a9eff"
            st.markdown(
                f"<div style='background:linear-gradient(90deg,rgba(0,10,30,0.6),rgba(0,10,30,0.3));"
                f"border-left:3px solid {c};border-radius:8px;padding:10px 16px;margin:5px 0;"
                f"display:flex;justify-content:space-between;align-items:center;'>"
                f"<span style='color:#a0c4e8;font-weight:700;font-size:14px;'>Match {matches}</span>"
                f"<span style='color:{c};font-weight:900;font-size:15px;'>{odd}</span></div>",unsafe_allow_html=True)

    with tab7:
        st.markdown("<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>Δ Delta System — gaps between consecutive drawn numbers</p>",unsafe_allow_html=True)
        sub_df=df.sort_values("date",ascending=False).head(n_draws)
        all_deltas=[]
        for nums in sub_df["numbers"]:
            sn=sorted(nums); all_deltas.extend([sn[0]]+[sn[i]-sn[i-1] for i in range(1,len(sn))])
        dc=Counter(all_deltas); top_deltas=dc.most_common(20)
        fig_d=go.Figure(go.Bar(x=[str(d) for d,_ in top_deltas],y=[c for _,c in top_deltas],
                               marker_color=gcolor,opacity=0.85))
        fig_d.update_layout(template="plotly_dark",height=260,margin=dict(l=10,r=10,t=10,b=10),
                            plot_bgcolor="#050d1a",paper_bgcolor="#050d1a",
                            xaxis_title="Delta",yaxis_title="Frequency")
        st.plotly_chart(fig_d,use_container_width=True)
        st.markdown(f"Avg delta: **{np.mean(all_deltas):.1f}** · Most common: **{top_deltas[0][0]}** ({top_deltas[0][1]} times)")
        st.markdown("<p style='color:#d4af37;font-weight:700;font-size:15px;'>🔮 Delta Ticket Suggestion</p>",unsafe_allow_html=True)
        common_d=[d for d,_ in dc.most_common(balls_per_draw+2)]
        start=random.randint(1,10); delta_ticket=[start]
        for d in common_d[:balls_per_draw-1]:
            nxt=delta_ticket[-1]+d
            if nxt<=pool: delta_ticket.append(nxt)
        delta_ticket=sorted(delta_ticket[:balls_per_draw])
        bh=render_balls(delta_ticket)
        st.markdown(f"<div style='background:rgba(0,0,0,0.4);border-left:4px solid {gcolor};border-radius:8px;padding:12px;'>{bh}</div>",unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>📈 Sum Trend</h3>",unsafe_allow_html=True)
    td=df.sort_values("date").tail(n_draws).copy()
    td["sum"]=td["numbers"].apply(sum); td["ma5"]=td["sum"].rolling(5).mean()
    fig_t=go.Figure()
    fig_t.add_trace(go.Scatter(x=td["date"],y=td["sum"],mode="markers",
                               marker=dict(color=gcolor,size=6,opacity=0.7),name="Draw Sum"))
    fig_t.add_trace(go.Scatter(x=td["date"],y=td["ma5"],mode="lines",
                               line=dict(color="#ffc940",width=2.5),name="5-Draw MA"))
    fig_t.update_layout(template="plotly_dark",height=260,margin=dict(l=10,r=10,t=10,b=10),
                        plot_bgcolor="#050d1a",paper_bgcolor="#050d1a")
    st.plotly_chart(fig_t,use_container_width=True)

    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>🔍 Number Lookup</h3>",unsafe_allow_html=True)
    lu=st.number_input(f"Enter number (1–{pool})",min_value=1,max_value=pool,value=7)
    ai=df[df["numbers"].apply(lambda x:lu in x)].sort_values("date",ascending=False)
    c1l,c2l,c3l=st.columns(3)
    with c1l: st.metric("Total Appearances",len(ai))
    with c2l: st.metric("Appearance Rate",f"{len(ai)/len(df)*100:.0f}%")
    with c3l: st.metric("Draws Since Last",draws_since.get(lu,0))
    if not ai.empty:
        st.markdown(f"Last seen: **{ai.iloc[0]['date'].strftime('%B %d, %Y')}**")
        st.dataframe(ai[["date","numbers","bonus"]].rename(columns={"date":"Date","numbers":"Numbers","bonus":"Bonus"}).head(10),
                     use_container_width=True,hide_index=True)

# ════════════════════════════════════════════════════════════════════════════════
# MY TICKETS — save picks, auto-check against every draw, real odds math
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="t":
    st.markdown(f"<h2 style='color:#00ff9d;font-weight:900;text-shadow:0 0 10px rgba(0,255,157,0.4);'>🎟️ {ginfo['name']} — My Tickets</h2>",unsafe_allow_html=True)

    if not github_storage_available():
        st.warning("💾 Saved tickets persist for this session only. To keep them across visits/devices, add a `GITHUB_TOKEN` secret in your Streamlit Cloud app settings (a fine-grained GitHub Personal Access Token with **Contents: Read & write** on this repo).")

    tickets_data = load_github_json("saved_tickets.json", {"tickets": []})
    all_tickets = tickets_data.get("tickets", [])
    game_tickets = [t for t in all_tickets if t.get("game") == game_key]

    # ── Add a new ticket ──────────────────────────────────────────────────────
    st.markdown("<h3 style='color:#ffc940;font-weight:800;'>➕ Save a Ticket</h3>",unsafe_allow_html=True)
    with st.form(key=f"add_ticket_{game_key}", clear_on_submit=True):
        picked = st.multiselect(
            f"Pick your {balls_per_draw} numbers (1–{pool})",
            options=list(range(1,pool+1)),
            max_selections=balls_per_draw,
        )
        bonus_pick = None
        if game_key == "daily_grand":
            bonus_pick = st.number_input("Grand Number (1–7)", min_value=1, max_value=7, value=1, step=1)
        else:
            include_bonus = st.checkbox("Also track a bonus number")
            if include_bonus:
                bonus_pick = st.number_input("Bonus Number", min_value=1, max_value=pool, value=1, step=1)
        nickname = st.text_input("Nickname (optional)", placeholder="e.g. \"Birthday numbers\"")
        submitted = st.form_submit_button("💾 Save Ticket", type="primary", use_container_width=True)
        if submitted:
            if len(picked) != balls_per_draw:
                st.error(f"Pick exactly {balls_per_draw} numbers before saving.")
            else:
                new_ticket = {
                    "id": f"{game_key}_{int(datetime.now().timestamp())}",
                    "game": game_key,
                    "numbers": sorted(picked),
                    "bonus": int(bonus_pick) if bonus_pick is not None else None,
                    "nickname": nickname.strip(),
                    "added": datetime.now().strftime("%Y-%m-%d %H:%M"),
                }
                all_tickets.append(new_ticket)
                ok, detail = save_github_json("saved_tickets.json", {"tickets": all_tickets},
                                               f"Add saved ticket ({ginfo['name']})")
                if ok: st.success("✅ Ticket saved and synced to GitHub.")
                else: st.info(f"💾 Ticket saved for this session. {detail}")
                st.rerun()

    st.markdown("---")

    # ── Saved tickets + auto-check against every loaded draw ────────────────
    st.markdown(f"<h3 style='color:#00f0ff;font-weight:800;'>📋 Saved {ginfo['name']} Tickets ({len(game_tickets)})</h3>",unsafe_allow_html=True)

    if not game_tickets:
        st.caption("No saved tickets yet for this game. Add one above — it'll be automatically checked against every draw on file.")
    else:
        wins = 0
        for t in sorted(game_tickets, key=lambda x: x["added"], reverse=True):
            best = best_ticket_result(t["numbers"], t.get("bonus"), df, game_key)
            label = t.get("nickname") or "Unnamed ticket"
            if best:
                mc = best["match_count"]
                tier = prize_tier_label(game_key, mc)
                is_win = mc >= 3
                if is_win: wins += 1
                border = "#00ff9d" if is_win else "#2a5298"
                bh = render_ticket_balls(t["numbers"], best["matched"])
                bonus_line = ""
                if t.get("bonus") is not None:
                    hit = "✅" if best["bonus_hit"] else "—"
                    bonus_line = f"<div style='font-size:11px;color:#7a9abf;margin-top:4px;'>Bonus {t['bonus']:02d}: {hit}</div>"
                st.markdown(
                    f"<div style='background:rgba(0,10,30,0.5);border:1px solid {border};border-left:4px solid {border};"
                    f"border-radius:10px;padding:14px 16px;margin-bottom:10px;'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                    f"<span style='color:#ffe44d;font-weight:800;font-size:13px;'>{label}</span>"
                    f"<span style='color:{border};font-weight:800;font-size:11px;'>{tier}</span></div>"
                    f"<div style='margin:8px 0 4px;'>{bh}</div>"
                    f"<div style='font-size:11px;color:#6a9abf;'>Best match: {best['date'].strftime('%b %d, %Y')} · Saved {t['added']}</div>"
                    f"{bonus_line}"
                    f"</div>", unsafe_allow_html=True)
            else:
                st.caption(f"{label}: no draws loaded yet to check against.")

        if game_tickets:
            st.caption(f"🟢 {wins} of {len(game_tickets)} saved tickets have matched 3+ numbers in at least one loaded draw.")

        del_options = {f"{t.get('nickname') or 'Unnamed'} — {' '.join(f'{n:02d}' for n in t['numbers'])}": t["id"] for t in game_tickets}
        to_delete = st.selectbox("Remove a ticket", ["—"] + list(del_options.keys()))
        if to_delete != "—" and st.button("🗑️ Delete Selected Ticket", use_container_width=True):
            remaining = [t for t in all_tickets if t["id"] != del_options[to_delete]]
            ok, detail = save_github_json("saved_tickets.json", {"tickets": remaining}, "Remove saved ticket")
            st.success("Deleted.") if ok else st.info(f"Deleted for this session. {detail}")
            st.rerun()

    st.markdown("---")

    # ── Real odds calculator (hypergeometric — exact math, no modeling) ─────
    st.markdown("<h3 style='color:#d4af37;font-weight:800;'>🎲 Real Odds Calculator</h3>",unsafe_allow_html=True)
    st.caption(f"Exact probabilities for {ginfo['name']} — {balls_per_draw} numbers drawn from a pool of {pool}. "
               "Every combination is equally likely; no analysis changes these numbers.")
    rows = odds_table(pool, balls_per_draw)
    for k, p, one_in in rows:
        if k < 2: continue  # skip near-certain low tiers, not interesting
        pct = p*100
        one_in_str = f"1 in {one_in:,.0f}" if one_in != float("inf") else "—"
        bar_w = min(100, max(1, pct*8))
        st.markdown(
            f"<div style='display:flex;align-items:center;margin:4px 0;'>"
            f"<span style='color:#ffc940;font-weight:700;width:70px;font-size:12px;'>{k}/{balls_per_draw} match</span>"
            f"<div style='background:#0a1428;border-radius:4px;flex:1;height:14px;margin:0 8px;overflow:hidden;'>"
            f"<div style='background:linear-gradient(90deg,#00f0ff,#d4af37);height:100%;width:{bar_w}%;'></div></div>"
            f"<span style='color:#7a9abf;font-size:11px;width:110px;text-align:right;'>{one_in_str}</span>"
            f"</div>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# WINNERS
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="w":
    st.markdown("<h2 style='color:#ffd700;font-weight:900;text-shadow:0 0 14px rgba(255,215,0,0.5);'>🏆 Recent Winners</h2>",unsafe_allow_html=True)

    # Game filter
    game_filter = st.selectbox(
        "Filter by Game",
        ["All Games","Lotto Max","Lotto 6/49","Western Max","Western 649","Daily Grand"],
        key="winner_game_filter"
    )

    # Fetch button
    col_btn, col_info = st.columns([2,3])
    with col_btn:
        fetch_btn = st.button("🔄 Fetch Latest Winners", use_container_width=True, type="primary")
    with col_info:
        if "winners_fetched_at" in st.session_state:
            st.markdown(
                f"<p style='color:#6a9abf;font-size:12px;margin-top:14px;'>"
                f"🟢 Last updated: {st.session_state['winners_fetched_at']}</p>",
                unsafe_allow_html=True)

    if fetch_btn:
        with st.spinner("Fetching winner stories from WCLC & OLG..."):
            if FETCH_AVAILABLE:
                data, msg = fetch_winners()
                st.session_state["winners_data"] = data
                st.session_state["winners_fetched_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                if data:
                    st.success(f"✅ {msg}")
                else:
                    st.warning("⚠️ No winner stories found — sites may have changed layout.")
            else:
                st.error("❌ requests/beautifulsoup4 not installed.")

    winners_data = st.session_state.get("winners_data", [])

    if not winners_data:
        st.markdown(
            "<div style='background:rgba(0,10,30,0.6);border:1px solid rgba(255,215,0,0.2);"
            "border-radius:14px;padding:32px;text-align:center;margin-top:20px;'>"
            "<p style='font-size:40px;'>🏆</p>"
            "<p style='color:#ffd700;font-size:18px;font-weight:800;'>No winner data yet</p>"
            "<p style='color:#6a9abf;font-size:14px;'>Tap <b>Fetch Latest Winners</b> to load recent prize winners from WCLC & OLG</p>"
            "</div>",
            unsafe_allow_html=True)
    else:
        # Filter by game
        filtered = winners_data
        if game_filter != "All Games":
            filtered = [w for w in winners_data if game_filter.lower() in w["game"].lower()]

        if not filtered:
            st.info(f"No {game_filter} winners found in current data. Try fetching again or select All Games.")
        else:
            # Summary counts
            game_counts = Counter(w["game"] for w in winners_data)
            cols = st.columns(min(len(game_counts), 5))
            game_colors = {
                "Lotto Max":   "#00f0ff",
                "Lotto 6/49":  "#ffc940",
                "Western Max": "#ff6b35",
                "Western 649": "#00ff9d",
                "Daily Grand": "#d4af37",
                "Lottery":     "#a080ff",
            }
            for i, (game, count) in enumerate(game_counts.most_common(5)):
                c = game_colors.get(game, "#a080ff")
                with cols[i % len(cols)]:
                    st.markdown(
                        f"<div style='background:rgba(0,10,30,0.5);border:1px solid {c}33;"
                        f"border-radius:10px;padding:10px;text-align:center;'>"
                        f"<div style='color:{c};font-size:20px;font-weight:900;'>{count}</div>"
                        f"<div style='color:{c};font-size:11px;font-weight:700;'>{game}</div>"
                        f"</div>", unsafe_allow_html=True)

            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
            st.markdown(
                f"<p style='color:#a0c4e8;font-weight:700;font-size:15px;'>"
                f"Showing {len(filtered)} winner{'s' if len(filtered)!=1 else ''}"
                f"{' for ' + game_filter if game_filter != 'All Games' else ''}</p>",
                unsafe_allow_html=True)

            # Winner cards
            for w in filtered:
                game_c = game_colors.get(w["game"], "#a080ff")
                source_emoji = "🍁" if w["source"] == "OLG" else "🌾"
                prize_html = (f"<span style='background:rgba(255,215,0,0.15);color:#ffd700;"
                              f"border-radius:20px;padding:3px 12px;font-size:12px;"
                              f"font-weight:800;margin-left:8px;'>"
                              f"💰 {w['prize']}</span>") if w.get("prize") else ""
                link_html = (f"<a href='{w['url']}' target='_blank' style='display:inline-block;"
                             f"margin-top:10px;background:linear-gradient(135deg,{game_c}22,{game_c}11);"
                             f"border:1px solid {game_c}55;border-radius:8px;padding:6px 14px;"
                             f"color:{game_c};font-size:12px;font-weight:700;text-decoration:none;'>"
                             f"📰 Read Full Story →</a>") if w.get("url") else ""
                st.markdown(
                    f"<div style='background:linear-gradient(135deg,rgba(0,5,20,0.8),rgba(0,10,35,0.6));"
                    f"border:1px solid {game_c}33;border-left:4px solid {game_c};"
                    f"border-radius:12px;padding:16px 20px;margin-bottom:10px;'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;'>"
                    f"<div style='display:flex;align-items:center;'>"
                    f"<span style='color:{game_c};font-weight:800;font-size:14px;'>{w['game']}</span>"
                    f"{prize_html}</div>"
                    f"<span style='background:{game_c}22;color:{game_c};border-radius:20px;"
                    f"padding:3px 10px;font-size:11px;font-weight:700;'>"
                    f"{source_emoji} {w['source']}</span>"
                    f"</div>"
                    f"<div style='display:flex;align-items:center;gap:8px;margin-bottom:8px;'>"
                    f"<span style='color:#ffd700;font-size:13px;'>📍</span>"
                    f"<span style='color:#ffc940;font-size:13px;font-weight:700;'>{w['location']}</span>"
                    f"</div>"
                    f"<p style='color:#c8e0f4;font-size:13px;line-height:1.6;margin:0 0 4px 0;'>{w['story']}</p>"
                    f"{link_html}"
                    f"</div>",
                    unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# SCRATCH HUB
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="s":
    st.markdown("<h2 style='color:#00f0ff;font-weight:900;text-shadow:0 0 10px rgba(0,240,255,0.4);'>🎫 Scratch Hub</h2>",unsafe_allow_html=True)
    scratch_data=None
    if "scratch_tickets" in st.session_state and st.session_state.scratch_tickets:
        scratch_data=st.session_state.scratch_tickets
        st.caption(f"🟢 LIVE · {st.session_state.get('scratch_fetched_at','')} · {len(scratch_data)} tickets")
    else:
        sc=load_scratch_cache()
        if sc and sc.get("tickets"):
            scratch_data=sc["tickets"]; st.caption(f"🟡 CACHED · {sc['fetched_at']} · {len(scratch_data)} tickets")
    if scratch_data:
        st.dataframe(pd.DataFrame(scratch_data),use_container_width=True,hide_index=True)
    else:
        st.info("No scratch data. Go to ⚙️ Settings → 🎫 Update Scratch.")
    st.divider()
    st.markdown("<h3 style='color:#ffc940;font-weight:800;'>📝 Scratch Ticket Log</h3>",unsafe_allow_html=True)
    if "scratch_log" not in st.session_state: st.session_state.scratch_log=[]
    with st.form("scratch_form"):
        s_type=st.selectbox("Ticket Type",["$3 Scratch","$5 Scratch","$10 Scratch","$20 Scratch","Instant Win"])
        sc1,sc2=st.columns(2)
        with sc1: s_cost=st.number_input("Cost ($)",value=3.0,step=1.0)
        with sc2: s_won=st.number_input("Won ($)",value=0.0,step=1.0)
        s_code=st.text_input("Validation Code (optional)")
        if st.form_submit_button("⚡ Log Ticket"):
            st.session_state.scratch_log.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M"),
                "type":s_type,"cost":s_cost,"won":s_won,"code":s_code})
            st.success(f"Logged! Net: ${s_won-s_cost:+.2f}")
    if st.session_state.scratch_log:
        ld=pd.DataFrame(st.session_state.scratch_log)
        ts,tw=ld["cost"].sum(),ld["won"].sum()
        sm1,sm2,sm3=st.columns(3)
        with sm1: st.metric("Total Spent",f"${ts:.2f}")
        with sm2: st.metric("Total Won",f"${tw:.2f}")
        with sm3: st.metric("Net",f"${tw-ts:+.2f}")
        st.dataframe(ld,use_container_width=True,hide_index=True)
        if st.button("🗑 Clear Log"): st.session_state.scratch_log=[]; st.rerun()

# ════════════════════════════════════════════════════════════════════════════════
# SETTINGS
# ════════════════════════════════════════════════════════════════════════════════
elif pg=="x":
    st.markdown("<h2 style='color:#00f0ff;font-weight:900;text-shadow:0 0 10px rgba(0,240,255,0.4);'>⚙️ Settings & Data Sync</h2>",unsafe_allow_html=True)
    st.info("✅ Live data loads automatically every 6 hours. Use the buttons below to force an immediate refresh.")
    if not FETCH_AVAILABLE:
        st.warning("Install: pip install requests beautifulsoup4 lxml")
    else:
        su1,su2,su3,su4,su5=st.columns(5)
        with su1:
            if st.button("🔮 Refresh Lotto Max",use_container_width=True):
                _auto_fetch.clear()
                st.success("✅ Cache cleared — reloading live data...")
                st.rerun()
        with su2:
            if st.button("6️⃣ Refresh Lotto 6/49",use_container_width=True):
                _auto_fetch.clear()
                st.success("✅ Cache cleared — reloading live data...")
                st.rerun()
        with su3:
            if st.button("🌾 Refresh Western 649",use_container_width=True):
                _auto_fetch.clear()
                st.success("✅ Cache cleared — reloading live data...")
                st.rerun()
        with su4:
            if st.button("⭐ Refresh Western Max",use_container_width=True):
                _auto_fetch.clear()
                st.success("✅ Cache cleared — reloading live data...")
                st.rerun()
        with su5:
            if st.button("👑 Refresh Daily Grand",use_container_width=True):
                _auto_fetch.clear()
                st.success("✅ Cache cleared — reloading live data...")
                st.rerun()

        st.markdown("<br>",unsafe_allow_html=True)
        sc1,sc2=st.columns(2)
        with sc1:
            if st.button("🎫 Update Scratch & Win",use_container_width=True):
                with st.spinner("Fetching..."): tickets,msg=fetch_scratch_tickets()
                if tickets:
                    now=datetime.now().strftime("%Y-%m-%d %H:%M")
                    st.session_state.scratch_tickets=tickets; st.session_state.scratch_fetched_at=now
                    save_scratch_cache(tickets,now); st.success(f"✅ {msg}")
                else: st.error(f"❌ {msg}")
        with sc2:
            if st.button("🔄 Force Refresh All Games",use_container_width=True):
                _auto_fetch.clear()
                for k in ["scratch_tickets","scratch_fetched_at"]:
                    st.session_state.pop(k,None)
                st.success("All caches cleared — reloading live data..."); st.rerun()

    st.divider()
    st.markdown("<h3 style='color:#00f0ff;font-weight:800;'>📡 Data Status</h3>",unsafe_allow_html=True)
    for gk,gv in GAMES.items():
        _raw,_src,_live=get_draws(gk)
        _cnt=len(build_df(_raw,gv["balls"]))
        color=gv["color"]
        st.markdown(
            f"<div style='background:rgba(0,10,30,0.4);border-left:3px solid {color};"
            f"border-radius:6px;padding:8px 14px;margin:4px 0;'>"
            f"<span style='color:{color};font-weight:700;'>{gv['emoji']} {gv['name']}</span>"
            f" — {'🟢 LIVE' if _live else '🟡 BUILT-IN'} · <span style='color:#ffe44d;'>{_cnt} draws · {_src}</span>"
            f"</div>",unsafe_allow_html=True)

    st.divider()
    st.markdown("<h3 style='color:#ffc940;font-weight:800;'>🔍 Fetch Diagnostics</h3>",unsafe_allow_html=True)
    st.caption("Run this to see exactly which URLs succeed or fail — helps fix live data issues.")
    if st.button("🧪 Run Diagnostics",use_container_width=True):
        import re as _re
        diag_sources = [
            ("Wayback: lottomaxnumbers.com", None, "https://www.lottomaxnumbers.com/past-numbers", "wayback"),
            ("Wayback: wclc 649",            None, "https://www.wclc.com/winning-numbers/lotto-649-extra.htm", "wayback"),
            ("Direct: lottomaxnumbers.com",  None, "https://www.lottomaxnumbers.com/past-numbers", "direct"),
            ("Direct: wclc 649 print",       None, "https://www.wclc.com/winning-numbers/lotto-649-extra.htm?channel=print&printMode=true&printFile=/lotto-649-extra.htm", "direct"),
            ("Direct: lotteryextreme max",   None, "https://www.lotteryextreme.com/canada/lotto_max-winning_numbers", "direct"),
        ]
        for label, _, url, mode in diag_sources:
            if mode == "wayback":
                with st.spinner(f"Testing {label}..."):
                    resp = _fetch_wayback(url)
                if resp:
                    preview = resp.text[:400]
                    dates = _re.findall(r'\d{4}-\d{2}-\d{2}|\w+ \d+,? \d{4}', preview)
                    st.success(f"✅ {label} — {len(resp.text):,} bytes · dates: {dates[:4]}")
                else:
                    st.error(f"❌ {label} — No snapshot found in Wayback Machine")
            else:
                status, nbytes, preview, err = _fetch_debug(url)
                if err:
                    st.error(f"❌ {label} — {err[:120]}")
                else:
                    dates = _re.findall(r'\d{4}-\d{2}-\d{2}|\w+ \d+,? \d{4}', preview)
                    st.success(f"✅ {label} — HTTP {status} · {nbytes:,} bytes · dates: {dates[:4]}")
