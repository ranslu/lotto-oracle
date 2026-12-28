// Lotto Oracle: the picks of the daily email as lottery balls, then the latest winning numbers of 5 games.
const REPO = "https://raw.githubusercontent.com/ranslu/lotto-oracle/main/";
const DATA_URL = REPO + "lottery_data.json";
const PICKS_URL = REPO + "daily_picks.json";   // the same file that the email and the brief page read
const SETS = [["hot", "Hot"], ["balanced", "Balanced"], ["lucky", "Lucky"], ["blended", "Blended"]];   // in the email's order
const RECENT = 9;   // draws that count for "Drawn most", about 30 days
const GRANDS = [1, 2, 3, 4, 5, 6, 7];   // Daily Grand's crown number
const GAMES = [   // days: 0 is Sunday
  { id: "lotto_max", name: "Lotto Max", n: 7, max: 52, days: [2, 5], page: 1 },
  { id: "lotto_649", name: "Lotto 6/49", n: 6, max: 49, days: [3, 6], page: 2 },
  { id: "daily_grand", name: "Daily Grand", n: 5, max: 49, days: [1, 4], page: 3, crown: true },
  { id: "western_max", name: "Western Max", n: 7, max: 50, days: [2, 5], page: 56 },
  { id: "western_649", name: "Western 649", n: 6, max: 49, days: [3, 6], page: 57 },
];
const GRAND_GAME = GAMES.find(g => g.crown);
const M = Modifier, { Normal, SemiBold, Bold } = FontWeight;
const K = { ground: ColorProvider("#03642B", "#01421A"), ink: ColorProvider("#FFFFFF", "#FFFFFF"), soft: ColorProvider("#C8DDD0", "#B8CABF"), box: ColorProvider("#015122", "#003011"), accent: ColorProvider("#EFDD71", "#EFDD71"), onAccent: ColorProvider("#01421A", "#01421A"), track: ColorProvider("#2E7E4F", "#3E6F51"), extra: ColorProvider("#FF9A3C", "#FF9A3C") };   // extra: the orange of the bonus and the Grand Number

const edge = ctx => (ctx.width < 150 || ctx.height < 130 ? 16 : 20);
const say = (text, size, weight, color, m = M, more) => Text(String(text), m, { fontSize: size, fontWeight: weight, color, letterSpacing: 0, maxLines: 1, overflow: TextOverflow.Ellipsis, ...(more?.maxLines > 1 && size < 20 ? { lineHeight: size * 1.3 } : {}), ...more });
const disc = (icon, says, onClick, fill, ink, m = M, size = 40, enabled = true) => FilledIconButton(m.size(size), { onClick, enabled, colors: IconButtonDefaults.filledIconButtonColors({ containerColor: fill, contentColor: ink }) }, Icon(icon, M.size(20), { bold: true, contentDescription: says }));
const fits = (room, pitch, ctx) => Math.max(1, Math.floor(room / (pitch * Math.min(ctx.fontScale, 1.2)) + (ctx.fontScale > 1 ? 0.15 : 0)));
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));
const nextWeekday = (weekday, now, zone) => { const today = dayOf(now, zone); return today + (weekday - partsOf(today).weekday + 7) % 7; };
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });

const nextDraw = (g, ctx) => Math.min(...g.days.map(d => nextWeekday(d, ctx.now, ctx.timeZone)));
const seen = draws => { const c = {}; for (const [, nums] of draws ?? []) for (const n of nums) c[n] = (c[n] ?? 0) + 1; return c; };
const setOf = s => SETS[s.set % SETS.length];
// The 5 to 7 main numbers come only from the day's file: null until it is here.
const picksOf = (s, g) => s.daily?.games?.[g.id]?.[setOf(s)[0]] ?? null;
// The Grand Number of the chosen set, 0 until it is here.
const grandOf = s => s.daily?.games?.[GRAND_GAME.id]?.grand?.[setOf(s)[0]] ?? 0;
const isSet = (g, nums) => Array.isArray(nums) && nums.length === g.n && nums.every(x => Number.isInteger(x) && x >= 1 && x <= g.max);
// The Grand Numbers of a day, one a set. No chance in it, so the same day gives the same numbers everywhere.
// Of the last 20 draws before that day: hot is drawn most, balanced is the middle one, blended is drawn often and long ago; lucky is the date's digits.
const grandsOf = (sorted, date) => {
  const past = sorted.filter(d => d[0] < date).slice(0, 20).map(d => d[2]);
  const all = GRANDS.map(g => ({ g, hits: past.filter(x => x === g).length, since: past.includes(g) ? past.indexOf(g) : past.length }));
  const most = [...all].sort((a, b) => b.hits - a.hits || a.since - b.since || a.g - b.g), mix = [...all].sort((a, b) => b.hits + b.since - a.hits - a.since || a.g - b.g);
  return { hot: most[0].g, balanced: most[3].g, lucky: [...date.replace(/\D/g, "")].reduce((sum, x) => sum + +x, 0) % 7 + 1, blended: mix[0].g };
};
const inOrder = ctx => [...GAMES].sort((a, b) => nextDraw(a, ctx) - nextDraw(b, ctx));   // the soonest draw first
const shown = ctx => { const { sel } = ctx.state, g = GAMES.find(x => x.id === sel?.id); return g && nextDraw(g, ctx) === sel.day ? g : inOrder(ctx)[0]; };
const getJson = async url => { const r = await fetch(url); if (!r.ok) throw new Error("status " + r.status); return r.json(); };

widget = {
  initialState: { draws: null, daily: null, sel: null, set: 0 },
  refreshMinutes: 60,
  leftOut: { small: ["refresh"], wide: ["refresh"] },
  async load(ctx) {
    const [all, day] = await Promise.all([getJson(DATA_URL), getJson(PICKS_URL)]), draws = {}, games = {};
    if (!/^\d{4}-\d{2}-\d{2}$/.test(day?.date)) throw new Error("no picks");
    for (const g of GAMES) {
      const list = all?.[g.id]?.draws, sets = day.games?.[g.id];
      if (!Array.isArray(list)) throw new Error("no draws");
      const sorted = list.slice().sort((a, b) => (a[0] < b[0] ? 1 : -1));
      draws[g.id] = sorted.slice(0, RECENT);
      games[g.id] = Object.fromEntries(SETS.filter(([key]) => isSet(g, sets?.[key])).map(([key]) => [key, sets[key]]));
      if (g.crown) {   // the file's own Grand Numbers win, once it has them
        const own = grandsOf(sorted, day.date);
        games[g.id].grand = Object.fromEntries(SETS.map(([key]) => [key, GRANDS.includes(sets?.grand?.[key]) ? sets.grand[key] : own[key]]));
      }
    }
    ctx.state.draws = draws;
    ctx.state.daily = { date: day.date, games };
  },
  timeline(ctx) { return midnights(ctx.now); },
  actions: {
    nextSet(ctx) { ctx.state.set = (ctx.state.set + 1) % SETS.length; },
    nextGame(ctx) { const order = inOrder(ctx), g = order[(order.indexOf(shown(ctx)) + 1) % order.length]; ctx.state.sel = { id: g.id, day: nextDraw(g, ctx) }; },
    async refresh(ctx) { await widget.load(ctx); },
  },
  render(ctx) {
    const W = ctx.width, H = ctx.height, f = ctx.size, E = edge(ctx), room = W - 2 * E, high = H - 2 * E, slim = room < 210, middle = { verticalAlignment: Alignment.CenterVertically };
    const g = shown(ctx), day = nextDraw(g, ctx), today = dayOf(ctx.now, ctx.timeZone), low = f === "wide" && H < 160;
    const picked = picksOf(ctx.state, g), main = picked ?? Array.from({ length: g.n }, (_, i) => -1 - i), kind = setOf(ctx.state)[1];   // below 0: a ball with no number yet
    const nums = g.crown ? [...main, { grand: picked ? grandOf(ctx.state) : 0 }] : main;   // the crown ball comes last
    const tight = room < 260, short = { month: "short", day: "numeric" }, made = ctx.state.daily ? dayOf(ctx.state.daily.date, ctx.timeZone) : today;
    const date = !picked ? "soon" : today - made > 1 ? today - made + " d old" : day === today ? "today" : sayDay(day, ctx.locale, tight || (f === "wide" && room < 400) ? short : undefined);
    const type = d => (d >= 44 ? 20 : d >= 36 ? 17 : d >= 30 ? 15 : 13), fill = x => (typeof x === "object" ? K.extra : K.accent);
    // The Grand Number: an orange ball with a crown over its digit.
    const crown = (x, d, says = "Grand Number") => { if (d < 23) return Box(M.size(d).background(K.extra, CircleShape).semantics({ contentDescription: says }), { contentAlignment: Alignment.Center }, x.grand ? say(x.grand, 13, Bold, K.onAccent) : null);
      const w = Math.round(d * 0.4), h = Math.round(d * 0.22); return Box(M.size(d).background(K.extra, CircleShape), { contentAlignment: Alignment.TopCenter },
      Canvas(M.padding({ top: Math.round(d * 0.12) }).size(w, h).semantics({ contentDescription: says }), { viewport: [20, 11] }, c => c.drawPath({ path: Path("M1 11 L0 2 L5.5 6 L10 0 L14.5 6 L20 2 L19 11 Z"), color: K.onAccent })),
      x.grand ? Box(M.fillMaxSize().padding({ top: Math.round(d * 0.28) }), { contentAlignment: Alignment.Center }, say(x.grand, type(d), Bold, K.onAccent)) : null); };
    const number = (x, d) => typeof x === "object" ? crown(x, d) : Box(M.size(d).background(K.accent, CircleShape), { contentAlignment: Alignment.Center }, x > 0 ? say(x, type(d), Bold, K.onAccent) : null);
    // The lottery balls: 1 drawing, with the numbers on it.
    const balls = (rows, d, gap) => { const n = Math.max(...rows.map(x => x.length)), w = n * d + (n - 1) * gap, h = rows.length * (d + 4) - 4; return Box(M.size(w, h),
      Canvas(M.size(w, h), c => rows.forEach((list, y) => list.forEach((ball, x) => c.drawCircle({ color: fill(ball), radius: d / 2, center: Offset(x * (d + gap) + d / 2, y * (d + 4) + d / 2) })))),
      f === "small" ? LazyVerticalGrid(M.size(w, h), { columns: GridCells.Fixed(n), horizontalArrangement: Arrangement.spacedBy(gap), verticalArrangement: Arrangement.spacedBy(4) }, items(rows.flat(), { key: x => (typeof x === "object" ? "grand" : x) }, x => number(x, d)))
        : Column({ verticalArrangement: Arrangement.spacedBy(4) }, rows.map(list => Row({ horizontalArrangement: Arrangement.spacedBy(gap) }, list.map(x => number(x, d)))))); };
    const title = m => Column(m, { verticalArrangement: Arrangement.spacedBy(low ? 0 : 4) }, say(tight ? g.name : kind + " picks", tight || low ? 15 : 20, Bold, K.ink), say(room < 130 ? kind : (tight ? kind : g.name) + ", " + date, 13, Normal, K.soft));
    const swap = m => disc("caretUpDown", "Next set of picks", action("nextSet"), K.accent, K.onAccent, m), other = size => disc("caretRight", "Next game", action("nextGame"), K.box, K.ink, M, size);
    // Daily Grand's Grand Number of the chosen set, in view whichever game is shown.
    const strip = high => Row(M.fillMaxWidth().height(high), { ...middle, horizontalArrangement: Arrangement.spacedBy(8) },
      crown({ grand: grandOf(ctx.state) }, 28, "Crown"), say(room < 130 ? "Grand" : slim ? "Daily Grand" : "Daily Grand Number", 13, SemiBold, K.ink, M.weight(1)),
      tight ? null : say(sayDay(nextDraw(GRAND_GAME, ctx), ctx.locale, short), 13, Normal, K.soft));

    // The latest winning numbers, then the bonus or the Grand Number in an orange circle.
    const results = GAMES.map(x => ({ ...x, last: ctx.state.draws?.[x.id]?.[0] })).filter(x => x.last).sort((a, b) => (a.last[0] < b.last[0] ? 1 : a.last[0] > b.last[0] ? -1 : 0));
    const when = x => sayDay(dayOf(x.last[0], ctx.timeZone), ctx.locale, short), oneLine = f === "wide" && room >= 310, lines = room < 136 ? 2 : 1;
    const won = (x, size, color, m = M) => Row(m, { ...middle, horizontalArrangement: Arrangement.spacedBy(slim ? 4 : 6) },
      say(x.last[1].join(" "), size, Normal, color, lines > 1 ? M.weight(1) : M, { maxLines: lines, minLines: lines, ...(slim && lines === 1 ? { fontFamily: FontFamily.Condensed } : {}) }),
      Box(M.size(oneLine ? 24 : slim ? 20 : 22).background(K.extra, CircleShape).semantics({ contentDescription: x.crown ? "Grand Number" : "Bonus" }), { contentAlignment: Alignment.Center }, say(x.last[2], 13, Bold, K.onAccent)));
    const row = k => x => Row(M.fillMaxWidth().fillParentMaxHeight(1 / k).clickable(openUrl("https://lottospot.ca/draw-games/results#" + x.page)), { ...middle, horizontalArrangement: Arrangement.spacedBy(8) },
      oneLine ? [say(x.name, 13, SemiBold, K.ink, M.width(88)), won(x, 13, K.ink, M.weight(1)), say(when(x), 13, Normal, K.soft)]
        : Column(M.weight(1), { verticalArrangement: Arrangement.spacedBy(lines > 1 ? 4 : 1) },
          Row(M.fillMaxWidth(), middle, say(x.name, 13, SemiBold, K.ink, M.weight(1)), room >= 130 ? say(when(x), 13, Normal, K.soft) : null),
          won(x, slim || f === "wide" ? 13 : 15, slim ? K.soft : K.ink)));
    const list = left => results.length ? LazyColumn(M.weight(1).fillMaxWidth(), items(results, { key: x => x.id }, row(Math.min(results.length, fits(left, oneLine ? 28 : lines > 1 ? 72 : slim ? 48 : f === "wide" ? 40 : 48, ctx)))))
      : Box(M.weight(1).fillMaxWidth(), { contentAlignment: Alignment.CenterStart }, say("Results on the way", 13, Normal, K.soft, M, { maxLines: 2 }));
    const root = (...parts) => MaterialTheme({ colorScheme: { primary: K.accent, onPrimary: K.onAccent } }, Surface({ color: K.ground, contentColor: K.ink }, Column(M.fillMaxSize().padding(E), parts)));

    if (f === "small" || f === "tall") {
      const foot = f === "small" && H < 190 ? 32 : 40, half = Math.ceil(nums.length / 2), space = f === "small" ? (high - 37 * ctx.fontScale - foot - 20) / 2 : H < 360 ? 26 : 40;
      const d = Math.floor(Math.max(20, Math.min((room - 12) / 4, space, 52)));
      const two = balls([nums.slice(0, half), nums.slice(half)], d, 4), grand = H >= 400, air = grand ? 8 : 12;
      const buttons = Row(M.fillMaxWidth(), { ...middle, horizontalArrangement: Arrangement.spacedBy(8) }, Button(M.weight(1).height(foot), { onClick: action("nextSet"), shape: CircleShape, contentPadding: PaddingValues({ horizontal: 4 }), colors: ButtonDefaults.buttonColors({ containerColor: K.accent, contentColor: K.onAccent }) }, Icon("caretUpDown", M.size(20), { bold: true, contentDescription: "Next set of picks" })), other(foot));
      if (f === "small") return root(title(M.fillMaxWidth()), Spacer(M.weight(1)), two, Spacer(M.weight(1)), buttons);
      return root(title(M.fillMaxWidth()), Spacer(M.height(air)), two, Spacer(M.height(air)), buttons, Spacer(M.height(air)), grand ? [strip(32), Spacer(M.height(8))] : null, H < 360 ? null : heading(), list(high - 37 - 2 * d - 4 - 40 - 3 * air - (grand ? 40 : 0) - (H < 360 ? 0 : 24) - (H >= 540 ? 118 : 0)), most(room < 130 ? 3 : 5, 540));
    }
    const d = Math.floor(Math.min((room - 36) / 7, low ? high - 46 : 56)), gap = Math.min(10, Math.floor((room - 7 * d) / 6));
    // Wide has no room for the strip: the Grand Number stands beside the title, but for Daily Grand, whose balls have it.
    const chip = f === "wide" && room >= 330;
    const head = Row(M.fillMaxWidth(), { ...middle, horizontalArrangement: Arrangement.spacedBy(8) }, title(M.weight(1)), chip ? Row(M.alpha(g.crown ? 0 : 1), { ...middle, horizontalArrangement: Arrangement.spacedBy(6) }, crown({ grand: grandOf(ctx.state) }, 28, "Crown"), Column(say("Daily", 13, Normal, K.soft), say("Grand", 13, Normal, K.soft))) : null, swap(M), other(40));
    if (low) return root(head, Spacer(M.weight(1)), balls([nums], d, gap));
    if (f === "wide") return root(head, Spacer(M.height(6)), balls([nums], d, gap), Spacer(M.height(6)), list(high - 40 - 12 - d));
    const grand = H >= 330;
    return root(head, Spacer(M.height(14)), balls([nums], d, gap), Spacer(M.height(14)), grand ? [strip(40), Spacer(M.height(8))] : null, heading(), list(high - 44 - 28 - d - 24 - (grand ? 48 : 0) - (H >= 520 ? 112 : 0)), most(7, 520));

    function heading() {
      return Row(M.fillMaxWidth().height(24), middle, say(slim ? "Results" : "Winning numbers", 13, Normal, K.soft, M.weight(1)), IconButton(M.size(20).requiredSize(32), { onClick: action("refresh") }, Icon("arrowClockwise", M.size(20), { tint: K.soft, contentDescription: "Refresh" })));
    }
    // From a height of `from`: the numbers that the shown game drew most lately.
    function most(n, from) {
      const c = seen(ctx.state.draws?.[g.id]), top = Object.keys(c).sort((a, b) => c[b] - c[a] || a - b).slice(0, n);
      if (H < from || !top.length) return null;
      return [Spacer(M.height(8)), say(slim ? "Drawn most" : "Drawn most, last " + RECENT + " draws", 13, Normal, K.soft), Spacer(M.height(6)),
        Row(M.fillMaxWidth().height(78), { verticalAlignment: Alignment.Bottom, horizontalArrangement: Arrangement.spacedBy(6) }, top.map(x => Column(M.weight(1), { horizontalAlignment: Alignment.CenterHorizontally, verticalArrangement: Arrangement.spacedBy(4) },
          Box(M.fillMaxWidth().height(Math.round(52 * c[x] / c[top[0]])).background(K.track, RoundedCornerShape(8)), { contentAlignment: Alignment.Center }, say(c[x] + "x", 13, Normal, K.ink)), say(x, 13, SemiBold, K.ink))))];
    }
  },
};
