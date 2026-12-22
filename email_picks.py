#!/usr/bin/env python3
"""
Daily lottery picks emailer — uses last 30 days of draw data.
Run after fetch_lottery.py in GitHub Actions.
"""
import json, os, smtplib, random, sys, traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("America/Edmonton")   # GitHub cron runs late/irregular; label emails by local date


def local_now():
    return datetime.now(LOCAL_TZ)
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from collections import Counter
from blend import ASTRO_WEIGHTS, blend_scores, top_blended, weighted_pick


def require_env(name: str) -> str:
    """Fetch a required secret/env var, or fail loudly with a clear message
    instead of a bare KeyError traceback."""
    value = os.environ.get(name)
    if not value:
        print(
            f"[fatal] Required environment variable/secret '{name}' is not set. "
            f"Check the repo's Settings -> Secrets and variables -> Actions.",
            file=sys.stderr,
        )
        sys.exit(1)
    return value


GMAIL_ADDRESS    = require_env("GMAIL_ADDRESS")
GMAIL_APP_PASS   = require_env("GMAIL_APP_PASSWORD")
RECIPIENT        = require_env("RECIPIENT_EMAIL")

GAMES = {
    "lotto_max":   {"name": "Lotto Max",   "balls": 7,  "max_num": 52, "color": "#7c3aed"},
    "lotto_649":   {"name": "Lotto 6/49",  "balls": 6,  "max_num": 49, "color": "#1d4ed8"},
    "daily_grand": {"name": "Daily Grand", "balls": 5,  "max_num": 49, "color": "#065f46"},
    "western_max": {"name": "Western Max", "balls": 7,  "max_num": 50, "color": "#92400e"},
    "western_649": {"name": "Western 649", "balls": 6,  "max_num": 49, "color": "#9d174d"},
}


# ── data loading ──────────────────────────────────────────────────────────────

def load_draws(game_key, days=30):
    """Return draws from the last `days` days for a game."""
    try:
        with open("lottery_data.json") as f:
            data = json.load(f)
        draws = data.get(game_key, {}).get("draws", [])
    except Exception:
        return []

    cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [d for d in draws if d[0] >= cutoff]


# ── pick generation ───────────────────────────────────────────────────────────

def generate_picks(draws, balls, max_num):
    """
    Generate 3 sets of picks based on last-30-days frequency:
      Set 1 — Hot:      top-frequency numbers
      Set 2 — Balanced: mix of hot + cold
      Set 3 — Lucky:    lightly weighted random
    """
    all_nums = [n for draw in draws for n in draw[1]]
    freq = Counter(all_nums)
    universe = list(range(1, max_num + 1))

    # Hot: most frequent
    hot = [n for n, _ in freq.most_common(balls * 2)]
    set1 = sorted(random.sample(hot[:max(balls, len(hot))], min(balls, len(hot))))
    if len(set1) < balls:                              # pad if not enough data
        pad = [n for n in universe if n not in set1]
        set1 += random.sample(pad, balls - len(set1))
        set1 = sorted(set1)

    # Balanced: half hot, half cold/unseen
    cold = [n for n in universe if n not in freq or freq[n] == min(freq.values())]
    if not cold:
        cold = [n for n in universe if n not in hot[:balls]]
    half = balls // 2
    hot_part  = sorted(random.sample(hot[:balls], min(half, len(hot[:balls]))))
    cold_part = sorted(random.sample(cold, min(balls - half, len(cold))))
    set2 = sorted(hot_part + cold_part)
    if len(set2) < balls:
        pad = [n for n in universe if n not in set2]
        set2 += random.sample(pad, balls - len(set2))
        set2 = sorted(set2)

    # Shared blended score: popular + overdue + monthly lucky + astro/numerology
    ordered = sorted(draws, key=lambda d: d[0], reverse=True)       # newest first
    draws_since = {}
    for n in universe:
        draws_since[n] = next((i for i, d in enumerate(ordered) if n in d[1]), len(ordered))
    blend = blend_scores(freq, draws_since, max_num)

    # Lucky: astro/monthly-lucky weighted pick
    set3 = weighted_pick(blend_scores(freq, draws_since, max_num, weights=ASTRO_WEIGHTS), balls)

    # Blended consensus + top-10 pool
    set4 = sorted(top_blended(blend, balls))
    pool10 = sorted(top_blended(blend, 10))

    return set1, set2, set3, set4, pool10


# ── HTML builder ──────────────────────────────────────────────────────────────

def ball_html(num, color):
    # Table-based circle: div/span border-radius circles collapse in some email
    # clients (Outlook desktop). A fixed-size table cell renders reliably everywhere.
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        f'style="display:inline-table;margin:4px;">'
        f'<tr><td width="48" height="48" align="center" valign="middle" '
        f'style="width:48px;height:48px;border-radius:50%;background:{color};'
        f'color:#ffffff;font-weight:800;font-size:19px;font-family:Arial,sans-serif;'
        f'line-height:48px;text-align:center;">{num:02d}</td></tr>'
        f'</table>'
    )

def picks_row(label, nums, color):
    balls = "".join(ball_html(n, color) for n in nums)
    return (
        f'<tr><td style="padding:8px 10px;color:#374151;font-size:15px;'
        f'font-weight:700;white-space:nowrap;">{label}</td>'
        f'<td style="padding:4px 0;">{balls}</td></tr>'
    )

def game_section(game_key, cfg, draws):
    if not draws:
        return f'<p style="color:#888;">No draw data available for {cfg["name"]} in the last 30 days.</p>'

    s1, s2, s3, s4, pool10 = generate_picks(draws, cfg["balls"], cfg["max_num"])
    color = cfg["color"]

    return f"""
    <div style="background:#fff;border:1px solid #e5e7eb;border-radius:12px;
                padding:20px;margin-bottom:20px;">
      <h2 style="margin:0 0 4px;color:{color};font-size:18px;">{cfg['name']}</h2>
      <p style="margin:0 0 12px;color:#6b7280;font-size:12px;">
        Based on {len(draws)} draws in the last 30 days
      </p>
      <table style="border-collapse:collapse;">
        {picks_row('🔥 Hot',      s1, color)}
        {picks_row('⚖️ Balanced', s2, color)}
        {picks_row('🍀 Lucky',    s3, color)}
        {picks_row('🎯 Blended',  s4, color)}
        {picks_row('🔟 Top-10',   pool10, color)}
      </table>
    </div>"""

def build_html(sections):
    today = local_now().strftime("%A, %B %d, %Y")
    return f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,sans-serif;">
  <div style="max-width:600px;margin:30px auto;background:#f3f4f6;">

    <!-- Header -->
    <div style="background:linear-gradient(135deg,#0a1f3c,#0d2a50);
                border-radius:12px 12px 0 0;padding:28px;text-align:center;">
      <div style="font-size:36px;margin-bottom:8px;">🔮</div>
      <h1 style="margin:0;color:#00f0ff;font-size:22px;letter-spacing:2px;">LOTTO ORACLE</h1>
      <p style="margin:6px 0 0;color:#ffe44d;font-size:13px;">Daily Picks — {today}</p>
    </div>

    <!-- Body -->
    <div style="background:#f9fafb;padding:24px;">
      <p style="color:#374151;font-size:13px;margin:0 0 20px;">
        Here are today's picks, generated from the <strong>last 30 days</strong> of draw history.
        Good luck! 🎱
      </p>
      {''.join(sections)}
    </div>

    <!-- Footer -->
    <div style="background:#1f2937;border-radius:0 0 12px 12px;
                padding:16px;text-align:center;">
      <p style="margin:0;color:#9ca3af;font-size:11px;">
        Generated by Lotto Oracle &nbsp;·&nbsp; For entertainment purposes only
      </p>
    </div>

  </div>
</body>
</html>"""


# ── send email ────────────────────────────────────────────────────────────────

def send_email(html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🔮 Lotto Oracle Picks — {local_now().strftime('%b %d, %Y')}"
    msg["From"]    = f"Lotto Oracle <{GMAIL_ADDRESS}>"
    msg["To"]      = RECIPIENT
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASS)
            server.sendmail(GMAIL_ADDRESS, RECIPIENT, msg.as_string())
    except smtplib.SMTPAuthenticationError as e:
        print(
            f"[fatal] Gmail login failed for {GMAIL_ADDRESS}: {e}\n"
            f"        The GMAIL_APP_PASSWORD secret is likely stale/revoked "
            f"(Google invalidates App Passwords when the account password changes). "
            f"Generate a new one at https://myaccount.google.com/apppasswords and "
            f"update the GMAIL_APP_PASSWORD secret in this repo.",
            file=sys.stderr,
        )
        sys.exit(1)
    except Exception as e:
        print(f"[fatal] Failed to send email: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

    print(f"Email sent to {RECIPIENT}")


# ── main ──────────────────────────────────────────────────────────────────────

SENT_LOG = "last_email.json"   # committed by the workflow; remembers the last local date emailed


def already_sent(local_date: str) -> bool:
    """True if picks were already emailed for this Edmonton date."""
    try:
        with open(SENT_LOG) as f:
            return json.load(f).get("last_sent_local_date") == local_date
    except (FileNotFoundError, ValueError):
        return False


def record_sent(local_date: str) -> None:
    with open(SENT_LOG, "w") as f:
        json.dump({"last_sent_local_date": local_date,
                   "sent_at_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}, f, indent=2)
        f.write("\n")


def main():
    # GitHub starts scheduled runs hours late, so the workflow runs several
    # times a day and only the first run of each Edmonton date sends.
    local_date = local_now().strftime("%Y-%m-%d")
    force = os.environ.get("FORCE_SEND", "").lower() in ("1", "true", "yes")
    if already_sent(local_date) and not force:
        print(f"Picks for {local_date} (Edmonton) already sent — skipping. "
              f"Run the workflow manually with force=true to send again.")
        return

    print(f"Generating picks for {local_date} (Edmonton) — {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    sections = []
    for key, cfg in GAMES.items():
        draws = load_draws(key, days=30)
        print(f"  {cfg['name']}: {len(draws)} draws in last 30 days")
        sections.append(game_section(key, cfg, draws))

    html = build_html(sections)
    send_email(html)
    record_sent(local_date)
    print("Done ✓")


if __name__ == "__main__":
    main()
