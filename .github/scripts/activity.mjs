// Draws the README pictures from GitHub activity: the line that writes "ahmed" and runs on
// into the last 52 weeks, plus the yearly history and streak figures.
// Runs nightly from .github/workflows/activity.yml. No dependencies.
import { mkdirSync, writeFileSync } from "node:fs";

const MARKUP = ["HTML", "CSS", "SCSS", "Hack"]; // left out of the language split
const THEMES = {
  light: { ink: "#1f2328", soft: "#59636e", accent: "#1f883d", rest: "#818b98" },
  dark: { ink: "#f0f6fc", soft: "#9198a1", accent: "#3fb950", rest: "#656c76" },
};
const FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif";

// "ahmed" in one stroke, on a baseline at y 184, ending at x 642.4
const NAME = "M0 184.0L74.0 184.0C94.0 184.0 112.2 167.4 115.5 147.0C118.7 126.6 105.8 110.0 86.6 110.0C67.4 110.0 49.2 126.6 45.9 147.0C42.7 167.4 55.6 184.0 74.8 184.0C94.0 184.0 112.2 167.4 115.5 147.0L121.4 110.0L113.6 158.8C111.4 172.7 120.8 184.0 134.7 184.0C159.9 184.0 187.9 138.1 207.2 101.1C222.2 72.3 232.0 56.7 234.4 41.9C236.3 30.1 233.6 24.2 227.6 24.2C218.0 24.2 209.0 43.4 205.2 67.1L186.5 184.0L193.2 142.6C196.4 122.4 210.2 110.0 228.0 110.0C244.5 110.0 252.4 123.7 248.9 145.5L246.8 158.8C244.6 172.7 254.0 184.0 267.9 184.0C287.2 184.0 296.0 110.0 319.7 110.0C333.0 110.0 337.1 121.8 334.2 139.6L327.1 184.0L333.8 142.6C337.0 122.4 349.5 110.0 365.6 110.0C380.2 110.0 387.1 123.7 383.6 145.5L377.4 184.0L384.1 142.6C387.3 122.4 399.8 110.0 415.9 110.0C430.5 110.0 437.4 123.7 433.9 145.5L431.8 158.8C429.6 172.7 439.0 184.0 452.9 184.0C485.5 184.0 538.9 164.8 543.4 136.6C546.0 120.4 535.8 110.0 519.5 110.0C498.8 110.0 482.1 126.3 478.7 147.7C475.1 169.9 488.4 184.0 513.6 184.0L535.8 184.0L581.7 184.0C601.6 184.0 619.9 167.4 623.1 147.0C626.4 126.6 613.5 110.0 594.3 110.0C575.1 110.0 556.8 126.6 553.6 147.0C550.3 167.4 563.2 184.0 582.4 184.0C601.6 184.0 619.9 167.4 623.1 147.0L642.8 24.2L621.2 158.8C619.0 172.7 628.5 184.0 642.4 184.0";

async function gql(query, login) {
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `bearer ${process.env.GITHUB_TOKEN}`, "content-type": "application/json" },
    body: JSON.stringify({ query: `query($login:String!){user(login:$login){${query}}}`, variables: { login } }),
  });
  const body = await res.json();
  if (!res.ok || body.errors) throw new Error(JSON.stringify(body.errors ?? body));
  return body.data.user;
}

async function load(login) {
  const user = await gql(
    `contributionsCollection{contributionYears}
     repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
       languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}`,
    login,
  );
  const years = user.contributionsCollection.contributionYears;
  const calendars = await gql(
    years.map((y) => `y${y}:contributionsCollection(from:"${y}-01-01T00:00:00Z",to:"${y}-12-31T23:59:59Z"){
      totalCommitContributions totalPullRequestContributions restrictedContributionsCount
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}`).join("\n"),
    login,
  );
  const languages = {};
  for (const repo of user.repositories.nodes)
    for (const { size, node } of repo.languages.edges) languages[node.name] = (languages[node.name] ?? 0) + size;
  const days = Object.values(calendars)
    .flatMap((c) => c.contributionCalendar.weeks.flatMap((w) => w.contributionDays))
    .map((d) => [d.date, d.contributionCount]);
  const sum = (key) => Object.values(calendars).reduce((n, c) => n + c[key], 0);
  return {
    languages, days,
    commits: sum("totalCommitContributions"), prs: sum("totalPullRequestContributions"), hidden: sum("restrictedContributionsCount"),
  };
}

const utc = (date) => new Date(`${date}T00:00:00Z`);
const show = (date, options) => utc(date).toLocaleString("en-GB", { timeZone: "UTC", ...options });
const short = (date) => `${utc(date).getUTCDate()} ${utc(date).toLocaleString("en-US", { month: "short", timeZone: "UTC" })}`;
const total = (days) => days.reduce((n, d) => n + d[1], 0);

export function summarise({ days, languages, commits = 0, prs = 0, hidden = 0 }, today) {
  days = days.filter(([date]) => date <= today).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  const byYear = {};
  let run = [], longest = [];
  for (const day of days) {
    byYear[day[0].slice(0, 4)] = (byYear[day[0].slice(0, 4)] ?? 0) + day[1];
    run = day[1] ? [...run, day[0]] : [];
    if (run.length > longest.length) longest = run;
  }
  // a quiet today doesn't end the streak until the day is over
  let i = days.length - 1;
  const current = [];
  if (!days[i][1]) i--;
  while (i >= 0 && days[i][1]) current.unshift(days[i--][0]);

  // 52 full weeks counted back from today, so the last point is never a half week
  const recent = days.slice(-52 * 7);
  const weeks = [];
  for (let w = 0; w < recent.length; w += 7) {
    const chunk = recent.slice(w, w + 7);
    weeks.push({ end: chunk.at(-1)[0], total: total(chunk) });
  }
  const weekdays = [1, 2, 3, 4, 5, 6, 0].map((n) => {
    const own = recent.filter(([d]) => utc(d).getUTCDay() === n);
    return { name: own.length ? show(own[0][0], { weekday: "long" }) : "", value: total(own) };
  });
  // this month and the eleven before it
  const months = [];
  for (let back = 11; back >= 0; back--) {
    const first = new Date(Date.UTC(+today.slice(0, 4), +today.slice(5, 7) - 1 - back, 1)).toISOString().slice(0, 10);
    months.push({ name: show(first, { month: "long" }), value: total(days.filter(([d]) => d.startsWith(first.slice(0, 7)))) });
  }
  const last = days.slice(-365), active = last.filter((d) => d[1]).length, all = total(days);
  const code = Object.entries(languages).filter(([name]) => !MARKUP.includes(name)).sort((a, b) => b[1] - a[1]);
  const size = code.reduce((n, l) => n + l[1], 0);
  return {
    year: today.slice(0, 4), byYear, longest, current, weeks, weekdays, months, active, all, commits, prs,
    since: days[0][0].slice(0, 4), lastYear: total(last), window: last.length,
    average: active ? total(last) / active : 0, best: days.reduce((a, b) => (b[1] > a[1] ? b : a)), hidden: all ? hidden / all : 0,
    languages: code.slice(0, 4).map(([name, n]) => [name, n / size]),
  };
}

const num = (n) => n.toLocaleString("en-US");
const r1 = (n) => Math.round(n * 10) / 10;
const text = (x, y, str, fill, { size = 16, weight = 400, anchor = "start" } = {}) =>
  `<text x="${r1(x)}" y="${r1(y)}" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}">${str}</text>`;

const place = (path, scale, dx, base) =>
  path.replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, x, y) => `${r1(x * scale + dx)} ${r1((y - 184) * scale + base)}`);

// a smooth line through every weekly total that never rises above or dips below the real values
function curve(points) {
  const n = points.length, slope = [], tan = [];
  for (let i = 0; i < n - 1; i++) slope.push((points[i + 1][1] - points[i][1]) / (points[i + 1][0] - points[i][0]));
  for (let i = 0; i < n; i++) {
    const a = slope[i - 1] ?? 0, b = slope[i] ?? slope[i - 1];
    tan.push(i && i < n - 1 ? (a * b <= 0 ? 0 : (2 * a * b) / (a + b)) : i ? a : 0);
  }
  return points.slice(1).map(([x, y], i) => {
    const [px, py] = points[i], h = (x - px) / 3;
    return `C${r1(px + h)} ${r1(py + tan[i] * h)} ${r1(x - h)} ${r1(y - tan[i + 1] * h)} ${r1(x)} ${r1(y)}`;
  }).join("");
}

function year(weeks, c, { from, to, edge, base, tall, size }) {
  const peak = weeks.reduce((a, b) => (b.total > a.total ? b : a));
  const step = (to - from) / (weeks.length - 1);
  const at = weeks.map((w, i) => [from + i * step, base - (w.total / Math.max(1, peak.total)) * tall]);
  const [px, py] = at[weeks.indexOf(peak)], half = size * 3.8;
  let marks = text(Math.min(edge - half, Math.max(from + half, px)), py - 12, `${num(peak.total)} in one week`, c.ink, { size, anchor: "middle" });
  let last = "";
  weeks.forEach((w, i) => {
    const date = new Date(`${w.end}T00:00:00Z`), m = date.toLocaleString("en-US", { month: "short", timeZone: "UTC" });
    const opens = i ? m !== last : date.getUTCDate() <= 7;
    if (opens && date.getUTCMonth() % 3 === 0 && at[i][0] < to - 24) marks += text(at[i][0], base + 28, m, c.soft, { size, anchor: i ? "middle" : "start" });
    last = m;
  });
  return { path: curve(at), start: at[0], end: at.at(-1), marks };
}

// Wide: name and year on one line. Narrow: the line wraps under the name, like writing does.
export function line(s, c) {
  const H = 226;
  const wide = year(s.weeks, c, { from: 506, to: 838, edge: 846, base: 166, tall: 118, size: 15 });
  const thin = year(s.weeks, c, { from: 8, to: 334, edge: 342, base: 192, tall: 62, size: 14 });
  const fade = (id, x2, stops) => `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="0" x2="${x2}" y1="0" y2="0">${stops.map(([o, col, a = 1]) => `<stop offset="${o}" stop-color="${col}" stop-opacity="${a}"/>`).join("")}</linearGradient>`;
  const into = ([x, y], base, run) => `L${r1(x - run)} ${base}C${r1(x - run / 2)} ${base} ${r1(x - run / 2)} ${r1(y)} ${r1(x)} ${r1(y)}`;
  const stroke = (cls, d, paint) => `<path class="${cls}" pathLength="1" d="${d}" stroke="${paint}"/>`;
  const dot = ([x, y], cls) => `<circle class="${cls}" cx="${r1(x)}" cy="${r1(y)}" r="5" fill="${c.accent}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="${H}" font-family="${FONT}"><style>` +
    `path{fill:none;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;animation:draw 3.6s cubic-bezier(.45,.05,.35,1) backwards}` +
    `.one{animation-duration:2.2s;animation-timing-function:ease-in}.two{animation-duration:1.5s;animation-delay:2.1s;animation-timing-function:ease-out}` +
    `.late{animation:show .5s 3.3s ease-out backwards}@keyframes draw{from{stroke-dashoffset:1}}@keyframes show{from{opacity:0}}` +
    `.thin{display:none}@media(max-width:600px){.wide{display:none}.thin{display:inline}}@media(prefers-reduced-motion:reduce){path,.late{animation:none!important}}</style>` +
    fade("w", 846, [[0, c.ink, 0], [.022, c.ink], [.55, c.ink], [.595, c.accent], [1, c.accent]]) +
    fade("n", 342, [[0, c.ink, 0], [.035, c.ink], [.93, c.ink], [1, c.ink, 0]]) +
    fade("t", 342, [[0, c.accent, 0], [.05, c.accent], [1, c.accent]]) +
    `<svg class="wide" viewBox="0 0 846 ${H}" width="100%" height="${H}" preserveAspectRatio="xMinYMid meet">` +
    stroke("", `${place(NAME, .72, -8, 166)}${into(wide.start, 166, 20)}${wide.path}`, "url(#w)") +
    dot(wide.end, "late") + `<g class="late">${wide.marks}</g></svg>` +
    `<svg class="thin" viewBox="0 0 342 ${H}" width="100%" height="${H}" preserveAspectRatio="xMinYMid meet">` +
    stroke("one", `${place(NAME, .5, -8, 90)}L342 90`, "url(#n)") + stroke("two", `M0 192${into(thin.start, 192, 8)}${thin.path}`, "url(#t)") +
    dot(thin.end, "late") + `<g class="late">${thin.marks}</g></svg></svg>\n`;
}

const panel = (H, body) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 ${H}" width="410" height="${H}" font-family="${FONT}">${body}</svg>\n`;

function bars(list, c, { top, left, most }) {
  const max = Math.max(...list.map((l) => l.value)) || 1;
  return `<g style="font-variant-numeric:tabular-nums">` + list.map((l, i) => {
    const y = top + i * 27, w = Math.max(3, (l.value / max) * most), r = Math.min(4, w);
    return text(0, y, l.name, c.ink) +
      `<path fill="${l.strong ? c.accent : c.rest}" d="M${left} ${y - 11}h${r1(w - r)}q${r} 0 ${r} ${r}v${11 - 2 * r}q0 ${r} ${-r} ${r}H${left}Z"/>` +
      text(left + w + 9, y, l.label, l.strong ? c.ink : c.soft);
  }).join("") + "</g>";
}

// up to three figures side by side: value, what it is, when or where
const figures = (list, c, y) => list.map(([value, label, note], i) => {
  const x = [0, 134, 272][i];
  return text(x, y, value, c.ink, { size: 28, weight: 600 }) + text(x, y + 32, label, c.ink) + text(x, y + 55, note, c.soft, { size: 15 });
}).join("");
const count = (list) => `${num(list.length)} day${list.length === 1 ? "" : "s"}`;

export function history(s, c) {
  const years = Object.entries(s.byYear).slice(-6);
  return panel(352, text(-5, 74, num(s.lastYear), c.ink, { size: 76, weight: 600 }) + text(0, 106, "contributions", c.ink) + text(0, 129, "in the last 12 months", c.soft, { size: 15 }) +
    bars(years.map(([y, n]) => ({ name: y, value: n, label: num(n), strong: y === s.year })), c, { top: 184, left: 52, most: 270 }));
}

export function streak(s, c) {
  const run = s.longest;
  return panel(352, figures([
    [count(s.current), "current streak", s.current.length ? `since ${short(s.current[0])}` : ""],
    [count(run), "longest streak", run.length > 1 ? `${short(run[0])} to ${short(run.at(-1))}` : ""],
    [`${num(s.active)} day${s.active === 1 ? "" : "s"}`, "active", `of the last ${s.window}`],
  ], c, 74) + text(0, 184, "Languages in my public code", c.soft) +
    bars(s.languages.map(([name, p]) => ({ name, value: p, label: `${Math.round(p * 100)}%` })), c, { top: 216, left: 96, most: 250 }));
}

// upright columns with the biggest one picked out and named in the title
export function columns(title, list, c) {
  const base = 200, tall = 118, slot = 352 / (list.length - 1), wide = list.length > 7 ? 18 : 26;
  const max = Math.max(...list.map((l) => l.value)), top = list.find((l) => l.value === max);
  return panel(276, text(0, 22, `${title}${max ? `: ${top.name}` : ""}`, c.ink) + list.map((l, i) => {
    const x = 14 + i * slot, h = l.value ? Math.max(3, (l.value / max) * tall) : 0, r = Math.min(4, h);
    return (h ? `<path fill="${l === top ? c.accent : c.rest}" d="M${r1(x - wide / 2)} ${base}v${r1(r - h)}q0 ${-r} ${r} ${-r}h${wide - 2 * r}q${r} 0 ${r} ${r}V${base}Z"/>` : "") +
      text(x, base - h - 8, num(l.value), l === top ? c.ink : c.soft, { size: 14, anchor: "middle" }) +
      text(x, base + 24, l.name.slice(0, 3), l === top ? c.ink : c.soft, { size: 14, anchor: "middle" });
  }).join(""));
}

export const totals = (s, c) => panel(122, figures([
  [num(s.all), "in total", `since ${s.since}`],
  [num(s.best[1]), "on my best day", `${short(s.best[0])} ${s.best[0].slice(0, 4)}`],
  [s.average.toFixed(1), "per active day", "last 12 months"],
], c, 30));

export const split = (s, c) => panel(122, figures([
  [`${Math.round(s.hidden * 100)}%`, "private work", "of the total"],
  [num(s.commits), "commits", "in public repos"],
  [num(s.prs), "pull requests", "in public repos"],
], c, 30));

const PICTURES = {
  ahmed: line, history, streak, totals, split,
  months: (s, c) => columns("Busiest month", s.months, c),
  weekdays: (s, c) => columns("Busiest day", s.weekdays, c),
};

export function write(data, today = new Date().toISOString().slice(0, 10)) {
  const summary = summarise(data, today);
  mkdirSync("assets", { recursive: true });
  for (const [theme, colours] of Object.entries(THEMES))
    for (const [name, picture] of Object.entries(PICTURES)) writeFileSync(`assets/${name}-${theme}.svg`, picture(summary, colours));
  return summary;
}

if (process.env.GITHUB_TOKEN && process.env.LOGIN) console.log(write(await load(process.env.LOGIN)));
