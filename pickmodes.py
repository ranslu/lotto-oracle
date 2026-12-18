"""V14.1 pick modes — Birthday / Lucky numbers and Crowd-Dodger (avoid popular numbers).

Honest framing (shown in the app):
  * Every combination has exactly the same chance of being drawn. Nothing here — or anywhere —
    changes the odds of winning.
  * What a pick CAN change is how many other people hold the same numbers. Jackpots are split
    between all winning tickets, so a ticket that looks like what lots of people play
    (birthdays 1-31, 7 and 11, runs, patterns, last draw's numbers) wins less when it wins.

Crowd-risk score research basis:
  * Wang, Potter van Loon, van den Assem & van Dolder (2016), "Number preferences in lotteries",
    Judgment and Decision Making 11(3): players over-pick small numbers, 7 and 11, their own
    birth day/month/year, current dates, the centre of the form and neat patterns.
  * Philippines Grand Lotto 6/55, Oct 1 2022: 09-18-27-36-45-54 (all multiples of 9) was won by
    433 tickets, each getting about PHP 545k of a PHP 236M jackpot.
The score is a heuristic 0-100 "how crowded does this ticket look", not a probability.
"""
import math
import random
from datetime import date

POPULAR_LUCKY = {7, 11, 3, 13}      # 7 and 11 lead every study; 3/13 are common "lucky" picks


def _longest_run(nums):
    best = cur = 1
    for a, b in zip(nums, nums[1:]):
        cur = cur + 1 if b == a + 1 else 1
        best = max(best, cur)
    return best


def crowd_score(ticket, pool, last_draw=None):
    """Return (score 0-100, list of reasons) — higher = more likely to be shared."""
    t = sorted(ticket)
    k = len(t)
    pts, why = 0.0, []

    # 1. Birthday zone (1-31) — the biggest single effect
    bday = sum(1 for n in t if n <= 31)
    exp_b = k * 31 / pool
    if bday > exp_b:
        p = 40 * (bday - exp_b) / (k - exp_b)
        pts += p
        if bday == k:
            why.append(f"all {k} numbers are 1–31 (birthday range)")
        elif p >= 10:
            why.append(f"{bday} of {k} numbers in the 1–31 birthday range")

    # 2. Month numbers (1-12)
    months = sum(1 for n in t if n <= 12)
    exp_m = k * 12 / pool
    if months > exp_m + 1:
        pts += 4 * (months - exp_m - 1)
        why.append(f"{months} numbers are 1–12 (month numbers)")

    # 3. Classic lucky numbers
    lucky = [n for n in t if n in POPULAR_LUCKY]
    if lucky:
        pts += 4 * len(lucky)
        why.append("popular 'lucky' number " + ", ".join(map(str, lucky)))

    # 4. Runs of consecutive numbers
    run = _longest_run(t)
    if run >= 3:
        pts += 10 * (run - 2)
        why.append(f"run of {run} consecutive numbers")

    # 5. Arithmetic patterns / all multiples of one number (the 433-winner trap)
    gaps = {b - a for a, b in zip(t, t[1:])}
    if len(gaps) == 1:
        pts += 50
        why.append("evenly spaced pattern")
    else:
        for m in range(2, 11):
            if sum(1 for n in t if n % m == 0) >= k - 1:
                pts += 25
                why.append(f"almost all multiples of {m}")
                break

    # 6. Same last digit (form columns: 1, 11, 21, 31 …)
    from collections import Counter
    top_digit = Counter(n % 10 for n in t).most_common(1)[0][1]
    if top_digit >= 3:
        pts += 6 * (top_digit - 2)
        why.append(f"{top_digit} numbers share a last digit")

    # 7. Re-playing the last draw
    if last_draw:
        o = len(set(t) & set(last_draw))
        if o >= 2:
            pts += 7 * (o - 1)
            why.append(f"{o} numbers repeat the last draw")

    # Credit for the under-played high end
    high = sum(1 for n in t if n > 31)
    exp_h = k - exp_b
    if high > exp_h:
        pts -= 4 * (high - exp_h)

    score = int(round(max(0.0, min(100.0, pts))))
    return score, why


def crowd_label(score):
    if score <= 20:
        return "LOW", "#00ff9d"
    if score <= 45:
        return "MEDIUM", "#ffc940"
    return "HIGH", "#ff4e1a"


def crowd_dodger(balls, pool, last_draw=None, keep=(), samples=3000, rng=None):
    """Random ticket filtered to look unlike what crowds play.

    Candidates are drawn uniformly (every combination equally likely), then we pick at random
    among the least-crowded 5% — so two people using the app don't converge on one ticket.
    `keep` = numbers that must stay (used by the birthday mode).
    """
    rng = rng or random
    keep = sorted(set(n for n in keep if 1 <= n <= pool))[:balls]
    rest = [n for n in range(1, pool + 1) if n not in keep]
    need = balls - len(keep)
    if need <= 0:
        return sorted(keep)
    cands = []
    for _ in range(samples):
        t = sorted(keep + rng.sample(rest, need))
        cands.append((crowd_score(t, pool, last_draw)[0], t))
    cands.sort(key=lambda x: x[0])
    top = cands[: max(10, samples // 20)]
    return rng.choice(top)[1]


def birthday_numbers(dates, lucky=(), pool=49):
    """Meaningful numbers from dates + typed lucky numbers, in priority order, de-duplicated.

    Order: typed lucky numbers → days → months → day+month → 2-digit years (if in range).
    Returns list of (number, source-label).
    """
    out, seen = [], set()

    def add(n, why):
        if 1 <= n <= pool and n not in seen:
            seen.add(n); out.append((n, why))

    for n in lucky:
        add(int(n), "your lucky number")
    for d in dates:
        add(d.day, f"day of {d:%b %d}")
    for d in dates:
        add(d.month, f"month of {d:%b %d}")
    for d in dates:
        add(d.day + d.month, f"day+month of {d:%b %d}")
    for d in dates:
        add(d.year % 100, f"year of {d:%Y}")
    return out


def classic_birthday_ticket(meaningful, balls, rng=None):
    """What most birthday players do: their numbers, topped up from 1-31."""
    rng = rng or random
    t = [n for n, _ in meaningful][:balls]
    filler = [n for n in range(1, 32) if n not in t]
    return sorted(t + rng.sample(filler, balls - len(t)))


def uniformity_check(draws, pool):
    """Chi-square test that every number has come up about equally often.

    Returns (chi2, dof, p_value). Wilson–Hilferty normal approximation, no SciPy needed.
    A p-value well above 0.05 means the history is consistent with a fair, random draw —
    i.e. there is no "hot" or "cold" signal to exploit.
    """
    counts = [0] * (pool + 1)
    total = 0
    for d in draws:
        for n in d:
            if 1 <= n <= pool:
                counts[n] += 1
                total += 1
    if total == 0:
        return 0.0, pool - 1, 1.0
    e = total / pool
    chi2 = sum((counts[n] - e) ** 2 / e for n in range(1, pool + 1))
    k = pool - 1
    z = ((chi2 / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
    p = 0.5 * math.erfc(z / math.sqrt(2))
    return chi2, k, p


def grand_number_stats(bonuses, grand_pool=7, dates=None, window=20):
    """Daily Grand 'crown' stats. `bonuses` newest first.

    Returns rows per Grand Number: times drawn, share %, draws since last seen, hits in last 10,
    plus the true next-draw probability (always 1/grand_pool) and a chi-square p-value.
    """
    n = len(bonuses)
    rows = []
    for g in range(1, grand_pool + 1):
        hits = sum(1 for b in bonuses if b == g)
        since = next((i for i, b in enumerate(bonuses) if b == g), None)
        rows.append({
            "Grand #": g,
            "Times drawn": hits,
            "Share %": round(100 * hits / n, 1) if n else 0.0,
            "Draws since": since if since is not None else n,
            "In last 10": sum(1 for b in bonuses[:10] if b == g),
            f"In last {window}": sum(1 for b in bonuses[:window] if b == g),
            "Last drawn": (dates[since] if dates and since is not None else "—"),
            "Next draw %": round(100 / grand_pool, 1),
        })
    _, _, p = uniformity_check([[b] for b in bonuses], grand_pool)
    return rows, p


def grand_pick(bonuses, mode, grand_pool=7, window=20, rng=None):
    """Grand Number pick by mode: 'random', 'hot' (most hits in the last `window` draws) or
    'overdue' (longest since last seen). Ties broken at random. Every pick is still 1 in grand_pool."""
    rng = rng or random
    nums = list(range(1, grand_pool + 1))
    if mode == "hot":
        score = {g: sum(1 for b in bonuses[:window] if b == g) for g in nums}
    elif mode == "overdue":
        score = {g: next((i for i, b in enumerate(bonuses) if b == g), len(bonuses)) for g in nums}
    else:
        return rng.choice(nums)
    top = max(score.values())
    return rng.choice([g for g in nums if score[g] == top])
