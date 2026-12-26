// Reads public GitHub activity and saves it for the README. No dependencies.
import { mkdirSync, writeFileSync } from "node:fs";

const login = process.env.LOGIN;

async function gql(query, variables) {
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `bearer ${process.env.GITHUB_TOKEN}`, "content-type": "application/json" },
    body: JSON.stringify({ query, variables }),
  });
  const body = await res.json();
  if (!res.ok || body.errors) throw new Error(JSON.stringify(body.errors ?? body));
  return body.data.user;
}

const user = await gql(
  `query($login:String!){user(login:$login){
    createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
    contributionsCollection{contributionYears}
    repositoriesContributedTo(first:1,contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
    repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount
      languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}`,
  { login },
);

const years = user.contributionsCollection.contributionYears;
const parts = years.map(
  (y) => `y${y}:contributionsCollection(from:"${y}-01-01T00:00:00Z",to:"${y}-12-31T23:59:59Z"){
    totalCommitContributions restrictedContributionsCount
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}`,
);
const byYear = await gql(`query($login:String!){user(login:$login){${parts.join("\n")}}}`, { login });

const today = new Date().toISOString().slice(0, 10);
const days = Object.values(byYear)
  .flatMap((y) => y.contributionCalendar.weeks.flatMap((w) => w.contributionDays))
  .map((d) => [d.date, d.contributionCount])
  .filter(([date]) => date <= today)
  .sort((a, b) => (a[0] < b[0] ? -1 : 1));

const languages = {};
for (const repo of user.repositories.nodes)
  for (const { size, node } of repo.languages.edges) languages[node.name] = (languages[node.name] ?? 0) + size;

mkdirSync("assets", { recursive: true });
writeFileSync("assets/activity.json", JSON.stringify({
  since: user.createdAt.slice(0, 10),
  followers: user.followers.totalCount,
  repos: user.repositories.totalCount,
  stars: user.repositories.nodes.reduce((n, r) => n + r.stargazerCount, 0),
  prs: user.pullRequests.totalCount,
  issues: user.issues.totalCount,
  contributedTo: user.repositoriesContributedTo.totalCount,
  years: Object.fromEntries(years.map((y) => [y, byYear[`y${y}`].contributionCalendar.totalContributions])),
  commits: years.reduce((n, y) => n + byYear[`y${y}`].totalCommitContributions, 0),
  hidden: years.reduce((n, y) => n + byYear[`y${y}`].restrictedContributionsCount, 0),
  languages, days,
}));
console.log(`${days.length} days, ${days.reduce((n, d) => n + d[1], 0)} contributions`);
