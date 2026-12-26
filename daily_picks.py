"""One set of picks per Edmonton date, shared by the email, docs/brief.html and the phone widget.

The first caller of the day generates the picks and saves them to daily_picks.json (committed by
the workflow). Everyone else that day reads the same file, even after new draws come in.
Standard library only.
"""
import json
import random
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from blend import ASTRO_WEIGHTS, blend_scores, top_blended, weighted_pick

LOCAL_TZ = ZoneInfo("America/Edmonton")
PICKS_PATH = "daily_picks.json"
WINDOW_DAYS = 30

GAMES = {   # key: (balls, highest number)
    "lotto_max":   (7, 52),
    "lotto_649":   (6, 49),
    "daily_grand": (5, 49),
    "western_max": (7, 50),
    "western_649": (6, 49),
}

SETS = [("hot", "Hot"), ("balanced", "Balanced"), ("lucky", "Lucky"),
        ("blended", "Blended"), ("top10", "Top-10")]


def local_now():
    return datetime.now(LOCAL_TZ)


def generate_picks(draws, balls, max_num):
    """Picks from recent-draw frequency: hot, balanced, lucky, blended and a top-10 pool."""
    all_nums = [n for draw in draws for n in draw[1]]
    freq = Counter(all_nums)
    universe = list(range(1, max_num + 1))

    # Hot: most frequent
    hot = [n for n, _ in freq.most_common(balls * 2)]
    set1 = random.sample(hot, min(balls, len(hot)))
    if len(set1) < balls:                              # pad if not enough data
        set1 += random.sample([n for n in universe if n not in set1], balls - len(set1))

    # Balanced: half hot, half cold/unseen
    cold = [n for n in universe if n not in freq] or \
           [n for n in universe if freq[n] == min(freq.values()) and n not in hot[:balls]]
    half = balls // 2
    set2 = random.sample(hot[:balls], min(half, len(hot[:balls])))
    set2 += random.sample(cold, min(balls - half, len(cold)))
    if len(set2) < balls:
        set2 += random.sample([n for n in universe if n not in set2], balls - len(set2))

    # Shared blended score: popular + overdue + monthly lucky + astro/numerology
    ordered = sorted(draws, key=lambda d: d[0], reverse=True)       # newest first
    since = {n: next((i for i, d in enumerate(ordered) if n in d[1]), len(ordered)) for n in universe}
    blend = blend_scores(freq, since, max_num)
    lucky = weighted_pick(blend_scores(freq, since, max_num, weights=ASTRO_WEIGHTS), balls)

    return {"hot": sorted(set1), "balanced": sorted(set2), "lucky": lucky,
            "blended": sorted(top_blended(blend, balls)), "top10": sorted(top_blended(blend, 10))}


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def get_daily_picks():
    """Return today's saved picks, generating and saving them on the first call of the day."""
    today = local_now().strftime("%Y-%m-%d")
    saved = _load(PICKS_PATH)
    if saved.get("date") == today and all(k in saved.get("games", {}) for k in GAMES):
        return saved

    data = _load("lottery_data.json")
    cutoff = (local_now() - timedelta(days=WINDOW_DAYS)).strftime("%Y-%m-%d")
    games = {}
    for key, (balls, max_num) in GAMES.items():
        recent = [d for d in data.get(key, {}).get("draws", []) if d[0] >= cutoff]
        # None: no draws to pick from
        games[key] = {"draws": len(recent), **generate_picks(recent, balls, max_num)} if recent else None

    picks = {"date": today, "games": games}
    if any(games.values()):   # never lock in an empty day
        with open(PICKS_PATH, "w", encoding="utf-8") as f:
            json.dump(picks, f, indent=1)
            f.write("\n")
    return picks
