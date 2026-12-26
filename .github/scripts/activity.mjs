// Draws assets/activity-light.svg and activity-dark.svg from public GitHub activity.
// Runs nightly from .github/workflows/activity.yml. No dependencies.
import { mkdirSync, writeFileSync } from "node:fs";

const MARKUP = ["HTML", "CSS", "SCSS", "Hack"]; // left out of the language split
const THEMES = {
  light: { ink: "#1f2328", soft: "#59636e", accent: "#1f883d", rest: "#afb8c1", rule: "#d1d9e0" },
  dark: { ink: "#f0f6fc", soft: "#9198a1", accent: "#3fb950", rest: "#59636e", rule: "#3d444d" },
};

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
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}`).join("\n"),
    login,
  );
  const languages = {};
  for (const repo of user.repositories.nodes)
    for (const { size, node } of repo.languages.edges) languages[node.name] = (languages[node.name] ?? 0) + size;
  const days = Object.values(calendars)
    .flatMap((c) => c.contributionCalendar.weeks.flatMap((w) => w.contributionDays))
    .map((d) => [d.date, d.contributionCount]);
  return { languages, days };
}

export function summarise({ days, languages }, today) {
  days = days.filter(([date]) => date <= today).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  const year = today.slice(0, 4);
  const byYear = {};
  let run = 0, longest = 0;
  for (const [date, count] of days) {
    byYear[date.slice(0, 4)] = (byYear[date.slice(0, 4)] ?? 0) + count;
    run = count ? run + 1 : 0;
    longest = Math.max(longest, run);
  }
  // a quiet today doesn't end the streak until the day is over
  let i = days.length - 1, current = 0;
  if (!days[i][1]) i--;
  while (i >= 0 && days[i][1]) current++, i--;

  // whole weeks, Sunday first, ending with this one
  const tail = new Date(`${today}T00:00:00Z`).getUTCDay() + 1;
  const recent = days.slice(-(52 * 7 + tail));
  const weeks = [];
  for (let w = 0; w < recent.length; w += 7) {
    const chunk = recent.slice(w, w + 7);
    weeks.push({ start: chunk[0][0], end: chunk.at(-1)[0], total: chunk.reduce((n, d) => n + d[1], 0) });
  }
  const code = Object.entries(languages).filter(([name]) => !MARKUP.includes(name)).sort((a, b) => b[1] - a[1]);
  const size = code.reduce((n, l) => n + l[1], 0);
  return {
    year, byYear, longest, current, weeks,
    active: days.filter(([d, c]) => c && d.startsWith(year)).length,
    languages: code.slice(0, 4).map(([name, s]) => [name, s / size]),
  };
}

export function draw(s, c) {
  const W = 846, H = 602, num = (n) => n.toLocaleString("en-US"), r1 = (n) => Math.round(n * 10) / 10;
  const text = (x, y, str, { size = 18, fill = c.soft, weight = 400, anchor = "start" } = {}) =>
    `<text x="${r1(x)}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}">${str}</text>`;
  const plural = (n) => `${n} day${n === 1 ? "" : "s"}`;
  let out = "";

  out += text(-4, 60, num(s.byYear[s.year] ?? 0), { size: 80, weight: 600, fill: c.ink }) + text(0, 94, `contributions in ${s.year}`);
  [[plural(s.current), "current streak"], [plural(s.longest), "longest streak"], [num(s.active), `active days in ${s.year}`]]
    .forEach(([value, label], i) => {
      const x = [340, 500, 670][i];
      out += text(x - 1, 60, value, { size: 36, weight: 600, fill: c.ink }) + text(x, 94, label);
    });

  // weekly columns
  const base = 322, tall = 150, slot = W / s.weeks.length, wide = 12;
  const peak = s.weeks.reduce((a, b) => (b.total > a.total ? b : a));
  let month = "", lastLabel = -99;
  s.weeks.forEach((w, i) => {
    const x = i * slot + (slot - wide) / 2, h = w.total ? Math.max(3, (w.total / peak.total) * tall) : 0;
    const r = Math.min(4, h);
    if (h) out += `<path class="up" style="animation-delay:${i * 14}ms" fill="${c.accent}" d="M${r1(x)} ${base}v${r1(r - h)}q0 ${-r} ${r} ${-r}h${wide - 2 * r}q${r} 0 ${r} ${r}V${base}Z"/>`;
    if (w === peak) out += text(x + wide / 2, base - tall - 10, `${num(w.total)} in a week`, { fill: c.ink, anchor: i > 47 ? "end" : i < 5 ? "start" : "middle" });
    const m = new Date(`${w.end}T00:00:00Z`).toLocaleString("en-US", { month: "short", timeZone: "UTC" });
    if (m !== month && x - lastLabel > 44 && x < W - 34) {
      if (month) out += text(x, base + 26, m), (lastLabel = x);
      month = m;
    }
  });
  out += `<path d="M0 ${base + .5}H${W}" stroke="${c.rule}"/>`;

  // ranked rows
  const rows = (x, top, title, list, bar, max) => {
    out += text(x, top, title);
    const most = Math.max(...list.map((l) => l.value));
    list.forEach((l, i) => {
      const y = top + 32 + i * 27, w = Math.max(3, (l.value / most) * max), r = Math.min(4, w);
      out += text(x, y, l.name, { fill: c.ink });
      out += `<path class="over" style="animation-delay:${300 + i * 60}ms" fill="${l.strong ? c.accent : c.rest}" d="M${x + bar} ${y - 12}h${r1(w - r)}q${r} 0 ${r} ${r}v${12 - 2 * r}q0 ${r} ${-r} ${r}H${x + bar}Z"/>`;
      out += text(x + bar + w + 9, y, l.label, { fill: l.strong ? c.ink : c.soft });
    });
  };
  const years = Object.entries(s.byYear).slice(-6);
  rows(0, 418, "By year", years.map(([y, n]) => ({ name: y, value: n, label: num(n), strong: y === s.year })), 58, 270);
  rows(460, 418, "Languages in my public code", s.languages.map(([name, p]) => ({ name, value: p, label: `${Math.round(p * 100)}%`, strong: true })), 106, 226);

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -12 ${W} ${H}" width="${W}" height="${H}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"><style>path{transform-box:fill-box}.up{transform-origin:bottom;animation:up .7s cubic-bezier(.2,.7,.2,1) backwards}.over{transform-origin:left;animation:over .8s cubic-bezier(.2,.7,.2,1) backwards}@keyframes up{from{transform:scaleY(0)}}@keyframes over{from{transform:scaleX(0)}}@media(prefers-reduced-motion:reduce){path{animation:none!important}}</style>${out}</svg>\n`;
}

export function write(data, today = new Date().toISOString().slice(0, 10)) {
  const summary = summarise(data, today);
  mkdirSync("assets", { recursive: true });
  for (const [name, colours] of Object.entries(THEMES)) writeFileSync(`assets/activity-${name}.svg`, draw(summary, colours));
  return summary;
}

if (process.env.GITHUB_TOKEN && process.env.LOGIN) console.log(write(await load(process.env.LOGIN)));
