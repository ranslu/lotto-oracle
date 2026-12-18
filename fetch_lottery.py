#!/usr/bin/env python3
"""
Runs in GitHub Actions daily (scheduled 4:30 AM UTC, but GitHub often starts it hours late).

V14.1 changes
  * Looks back 14 days for any *expected* draw date that is missing, so a skipped or late
    run no longer leaves a permanent hole in the data.
  * No more "<= 50" filter before slicing: Lotto Max has used 1-52 since April 2026, and the
    old filter silently dropped 51/52 and pulled the bonus ball into the main numbers.
  * Western 649 / Western Max: wclc.com's results pages now redirect to a JavaScript-only site,
    so they are read from lotteryextreme.com per-draw pages instead.
  * data_fixes.json (verified corrections) is applied on every run and always wins.
"""
import json
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-CA,en;q=0.9",
}

LC_BASE = "https://ca.lottonumbers.com"
LX_BASE = "https://www.lotteryextreme.com/canada"
LOOKBACK_DAYS = 14

# weekday(): Mon=0 … Sun=6
GAMES = {
    "lotto_max":   {"balls": 7, "pool": 52, "days": {1, 4}, "lc": "lotto-max",   "lx": "lottomax"},
    "lotto_649":   {"balls": 6, "pool": 49, "days": {2, 5}, "lc": "lotto-649",   "lx": "lotto649"},
    "daily_grand": {"balls": 5, "pool": 49, "days": {0, 3}, "lc": "daily-grand", "lx": "dailygrand",
                    "bonus_pool": 7},
    "western_649": {"balls": 6, "pool": 49, "days": {2, 5}, "lc": None,          "lx": "western649"},
    "western_max": {"balls": 7, "pool": 50, "days": {1, 4}, "lc": None,          "lx": "westernmax"},
}


# ── helpers ───────────────────────────────────────────────────────────────────

def _bs(html):
    for p in ["lxml", "html.parser"]:
        try:
            return BeautifulSoup(html, p)
        except Exception:
            pass
    return BeautifulSoup(html, "html.parser")

def _get(url, timeout=20):
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r

def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}

def _merge(new_draws, existing):
    merged = {d[0]: d for d in existing}
    for d in new_draws:
        merged[d[0]] = d
    return sorted(merged.values(), key=lambda x: x[0], reverse=True)

def expected_dates(cfg, days=LOOKBACK_DAYS):
    """Draw dates (by weekday) from `days` ago up to today, newest first."""
    today = datetime.utcnow().date()
    out = []
    for i in range(0, days + 1):
        d = today - timedelta(days=i)
        if d.weekday() in cfg["days"]:
            out.append(d.strftime("%Y-%m-%d"))
    return out

def valid(main, bonus, cfg):
    """Strict sanity check so a mis-parse can never reach lottery_data.json."""
    if len(main) != cfg["balls"] or len(set(main)) != cfg["balls"]:
        return False
    if not all(1 <= n <= cfg["pool"] for n in main):
        return False
    bmax = cfg.get("bonus_pool", cfg["pool"])
    if bonus and not (1 <= bonus <= bmax):
        return False
    if bonus and "bonus_pool" not in cfg and bonus in main:
        return False
    return True

def _digits(ul):
    return [int(li.get_text(strip=True)) for li in ul.find_all("li")
            if li.get_text(strip=True).isdigit()]


# ── sources ───────────────────────────────────────────────────────────────────

def lc_draw(cfg, date_str):
    """ca.lottonumbers.com single draw page → (main, bonus) or None."""
    url = f"{LC_BASE}/{cfg['lc']}/numbers/{date_str}"
    soup = _bs(_get(url).text)
    candidates = []
    for h in soup.find_all(["h2", "h3", "h4"]):
        if "winning" in h.get_text(strip=True).lower():
            ul = h.find_next("ul")
            if ul:
                candidates.append(ul)
    candidates += soup.find_all("ul")
    for ul in candidates:
        nums = _digits(ul)            # positions first — never filter by range before slicing
        if len(nums) >= cfg["balls"]:
            main = sorted(nums[:cfg["balls"]])
            bonus = nums[cfg["balls"]] if len(nums) > cfg["balls"] else 0
            if valid(main, bonus, cfg):
                return main, bonus
    return None

def lx_draw(cfg, date_str):
    """lotteryextreme.com per-draw page: <ul class="displayball"> mains · <li class="dbx"> · bonus."""
    url = f"{LX_BASE}/{cfg['lx']}_numbers({date_str})"
    soup = _bs(_get(url).text)
    ul = soup.find("ul", class_="displayball")
    if not ul:
        return None
    main, bonus, after_sep = [], 0, False
    for li in ul.find_all("li"):
        if "dbx" in (li.get("class") or []):
            after_sep = True
            continue
        t = li.get_text(strip=True)
        if not t.isdigit():
            continue
        if after_sep:
            bonus = bonus or int(t)
        else:
            main.append(int(t))
    main = sorted(main)
    return (main, bonus) if valid(main, bonus, cfg) else None


def fetch_game(key, existing):
    cfg = GAMES[key]
    have = {d[0] for d in existing}
    new = []
    for date_str in expected_dates(cfg):
        if date_str in have:
            continue
        got = None
        for src_name, fn, ok in (("ca.lottonumbers.com", lc_draw, cfg["lc"]),
                                 ("lotteryextreme.com",  lx_draw, cfg["lx"])):
            if not ok:
                continue
            try:
                got = fn(cfg, date_str)
            except Exception as e:
                print(f"    {date_str}: {src_name} error: {e}")
            if got:
                print(f"    {date_str}: ✓ {got[0]} bonus={got[1]} via {src_name}")
                break
        if got:
            new.append([date_str, got[0], got[1] or 0])
        else:
            print(f"    {date_str}: not available yet")
    return _merge(new, existing)

def apply_fixes(key, draws, fixes):
    fx = fixes.get(key, [])
    if fx:
        draws = _merge([list(d) for d in fx], draws)
    return draws


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    print(f"Fetching lottery draws — {now} (look-back {LOOKBACK_DAYS} days)\n")

    data_in = load_json("lottery_data.json")
    fixes = load_json("data_fixes.json")
    data = {}

    for key in GAMES:
        print(f"── {key} ──")
        existing = data_in.get(key, {}).get("draws", [])
        existing = apply_fixes(key, existing, fixes)
        draws = fetch_game(key, existing)
        seen, clean = set(), []
        for d in draws:
            if d[0] not in seen:
                seen.add(d[0]); clean.append(d)
        clean.sort(key=lambda x: x[0], reverse=True)
        data[key] = {"fetched_at": now, "draws": clean}
        print(f"  => {len(clean)} draws stored · latest: {clean[0][0] if clean else 'none'}\n")

    with open("lottery_data.json", "w") as f:
        json.dump(data, f, indent=2)
    print("Saved lottery_data.json ✓")


if __name__ == "__main__":
    main()
