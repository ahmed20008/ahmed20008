<p>
<a href="https://muhammad-ahmed.netlify.app">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
    <img src="assets/hero-light.svg" width="100%" alt="The name AHMED pressing a barbell overhead. The plates say Next.js, React, TypeScript and Tailwind on one side, NestJS, Node.js, Postgres and Docker on the other.">
  </picture>
</a>
</p>

Hi, I'm Ahmed. I build web apps end to end, mostly with **Next.js** and **NestJS** these days. When I'm not shipping I'm either gaming or at the gym, which explains the barbell.

You can see my work on **[my portfolio](https://muhammad-ahmed.netlify.app)**, or stick around and play a quick round of on-call.

<br>

<a href="#what-do-you-do-first"><img src="assets/pager.svg" width="100%" alt="A phone buzzing at 03:07 in front of a rising error chart. You're on call. Checkout is throwing 500s and it's getting worse."></a>

### What do you do first?

The last deploy went out 14 minutes ago. Click your move.

<details>
<summary><b>Restart everything</b></summary>
<br>

Errors drop. You feel like a genius for 40 seconds. Then they come back, and the restart wiped the one process that could have told you why. Now what?

<details>
<summary><b>Restart it again, but harder</b></summary>
<br>

Every pod reconnects to Postgres at the same moment. Now login is down too, and your boss has joined the call.

<a href="#what-do-you-do-first"><img src="assets/no-lift.svg" width="100%" alt="Three red lights. No lift. Rack it, try again."></a>

</details>

<details>
<summary><b>Fine, read the logs</b></summary>
<br>

`FATAL: sorry, too many clients already`

There it is. You could have had that ten minutes ago. Close this one and pick **Read the logs** to finish the job.

</details>

</details>

<details>
<summary><b>Read the logs</b></summary>
<br>

`FATAL: sorry, too many clients already`

Postgres is out of connections. The new deploy opens one per request and never gives it back. Now what?

<details>
<summary><b>Raise the connection limit</b></summary>
<br>

That buys you six minutes. The leak eats the new limit too, Postgres runs out of memory, and now nothing works at all.

<a href="#what-do-you-do-first"><img src="assets/no-lift.svg" width="100%" alt="Three red lights. No lift. Rack it, try again."></a>

</details>

<details>
<summary><b>Roll back the deploy</b></summary>
<br>

Errors hit zero in 90 seconds. It's 03:26 and your bed is right there. Now what?

<details>
<summary><b>Close the laptop</b></summary>
<br>

You sleep great. On Thursday someone ships the same leak again, because nobody wrote it down. Guess who's on call Thursday.

<a href="#what-do-you-do-first"><img src="assets/no-lift.svg" width="100%" alt="Three red lights. No lift. Rack it, try again."></a>

</details>

<details>
<summary><b>Write the postmortem first</b></summary>
<br>

Ten lines. What broke, why, and how to spot it. Next time it's a two minute fix.

<p><img src="assets/good-lift.svg" width="100%" alt="Three white lights. Good lift."></p>

You'd be good to have on a team. That run is pretty much how my agent below works, except it asks a person before the rollback.

</details>

</details>

</details>

<details>
<summary><b>Go back to sleep</b></summary>
<br>

Bold. The phone rings again at 03:19. This time it's your boss, and they're not asking if you're up.

<a href="#what-do-you-do-first"><img src="assets/no-lift.svg" width="100%" alt="Three red lights. No lift. Rack it, try again."></a>

</details>

<br>

### So I built something to take that call

<a href="https://github.com/ahmed20008/production-incident-report-agent"><img src="assets/incident-agent.svg" width="100%" alt="Incident Agent. An alert rolls through ingest, triage, investigate and diagnose, waits at a gate until a human approves, then goes through remediate, verify and postmortem."></a>

It can read anything, but it can't touch much. Rolling back or failing over needs a named person to say yes in Slack, and if it isn't confident in its diagnosis it hands the incident to a human. Every postmortem goes back into its knowledge base, so the next one is easier. TypeScript, no agent framework.

**[Read the code](https://github.com/ahmed20008/production-incident-report-agent)**

<br>

### And something that spots actual fires

<a href="https://github.com/ahmed20008/FireSight-Frontend"><img src="assets/firesight.svg" width="100%" alt="FireSight. A camera view locks a detection box onto a flame and labels it fire. 0.82 mAP50 on YOLOv8s after 40 epochs."></a>

Final year project, built as a team. A YOLOv8 model watches the cameras, and the dashboard shows the live feeds and raises the alarm when it sees fire or smoke.

**[Model](https://github.com/ahmed20008/FireSight-Modal)** &nbsp; **[Backend](https://github.com/ahmed20008/FireSight-Backend)** &nbsp; **[Dashboard](https://github.com/ahmed20008/FireSight-Frontend)**

<br>

### What's on the rack

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stack-dark.svg">
  <img src="assets/stack-light.svg" width="100%" alt="Weight plates in five piles. Front end: Next.js, React, TypeScript, JavaScript, Redux, Tailwind, Sass, Bootstrap, Chart.js, CSS, HTML. Back end: NestJS, Node.js, Express, Python, Kafka, PHP, C++. Data: PostgreSQL, MongoDB, MySQL, SQL Server, MariaDB, Redis, Firebase. Vision and ML: PyTorch, TensorFlow, OpenCV, pandas. Ship it: AWS, Docker, Jest.">
</picture>
</p>

<br>

### Need a spotter?

Pick a plate.

<p align="center">
  <a href="https://www.linkedin.com/in/muhammad-ahmed20008/"><img src="assets/plate-linkedin.svg" width="15%" alt="LinkedIn"></a>
  <a href="https://muhammad-ahmed.netlify.app"><img src="assets/plate-portfolio.svg" width="15%" alt="Portfolio"></a>
  <a href="mailto:sss.ahm7@gmail.com"><img src="assets/plate-email.svg" width="15%" alt="Email"></a>
  <a href="https://twitter.com/insightsByAhmed"><img src="assets/plate-x.svg" width="15%" alt="Twitter"></a>
  <a href="https://www.youtube.com/channel/UChHutdJgVkr34CV1M813gFg"><img src="assets/plate-youtube.svg" width="15%" alt="YouTube"></a>
  <a href="https://www.instagram.com/sss.ahm7/"><img src="assets/plate-instagram.svg" width="15%" alt="Instagram"></a>
</p>

<p align="center">
  <img src="https://komarev.com/ghpvc/?username=ahmed20008&label=spectators&color=141517&style=flat-square" alt="Profile views">
  <a href="https://github.com/ahmed20008?tab=followers"><img src="https://img.shields.io/github/followers/ahmed20008?label=followers&color=141517&style=flat-square" alt="Followers"></a>
</p>
