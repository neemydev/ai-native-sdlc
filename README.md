<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" alt="AI-Native SDLC, a Claude Code plugin. Intent, Spec, Plan, You approve, Build, Test, Log." width="100%">
</picture>

<br>

[![Tests](https://img.shields.io/github/actions/workflow/status/neemydev/ai-native-sdlc/test.yml?branch=main&style=flat-square&label=tests&logo=githubactions&logoColor=white)](https://github.com/neemydev/ai-native-sdlc/actions/workflows/test.yml)
[![Version](https://img.shields.io/badge/version-0.4.1-555?style=flat-square)](CHANGELOG.md)
[![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat-square&logo=claude&logoColor=white)](https://docs.claude.com/en/docs/claude-code/plugins)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-555?style=flat-square)](LICENSE)

**Anthropic's [AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook), packaged as a Claude Code plugin.**<br>
Every change goes through small steps you approve: idea → spec → plan → code → tests → notes for next time.

[Playbook](#playbook) · [Install](#install) · [Quick start](#quick-start) · [Big ideas & Jira](#big-ideas-and-jira) · [How it works](#how-it-works) · [Safety gate](#safety-gate) · [Fresh sessions](#fresh-sessions) · [FAQ](#faq)

</div>

---

## ✨ The idea in 10 seconds

You ask Claude for a feature. Before it writes any code, it:

1. 🔵 writes down **what you want and why**, and you check it;
2. 🟣 writes down **how it must behave**, and you check it;
3. 🔴 writes **a plan**, and **you** approve it.

Only then can it touch your code. When it says "done", it shows real test output. 🟢

> [!IMPORTANT]
> **Claude cannot approve its own plan.** A small script blocks it.
> A human always turns the key.

---

<a id="playbook"></a>

## 📚 Built on Anthropic's AI-native SDLC playbook

**SDLC** means *software development life cycle*: the steps that take an idea to working software.
Anthropic's free course **[AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook)** shows how to run those steps with Claude.

This plugin turns the course into real tools: commands, templates and a safety check.
So you don't have to rebuild the workflow by hand in every project.

| Playbook stage | What the plugin gives you |
|---|---|
| **1. Plan** | `intent.md`: what you want and why, in your words |
| **2. Design** | `spec.md`: numbered rules for how it must behave |
| **3. Build** | `plan.md` that **you** approve, then the code |
| **4. Test** | real test output, pasted into `plan.md` |
| 5. Deploy · 6. Maintain | not covered yet |
| ➕ **Extra** | `progress/log.md`: notes so the next session knows where to start |

---

## ⚖️ Before and after

|  | ❌ Without the plugin | ✅ With the plugin |
|---|---|---|
| **Starting work** | Claude jumps straight into code | Claude asks what you want, then writes it down |
| **Big changes** | You find out what it did after it did it | You read and approve a plan first |
| **"It's done!"** | Maybe. Did it run the tests? | Real test output is pasted into the plan |
| **Next session** | "Where were we?" | A progress log says what's done and what's next |
| **Secret keys** | Claude can open your `.env` file | `.env` files are blocked |
| **New project** | You explain your workflow all over again | One command: `/sdlc:setup` |

---

<a id="install"></a>

## 📦 Install

Run these two lines inside Claude Code:

```
/plugin marketplace add neemydev/ai-native-sdlc
/plugin install sdlc@neemydev
```

The first line tells Claude Code where to find the plugin (this GitHub repo).
The second line installs it.

> [!NOTE]
> **You need:** Claude Code, and `python3` (version 3.9 or newer) for the safety scripts.
> Tested on macOS and Linux. Windows is not tested yet.

---

<a id="quick-start"></a>

## 🚀 Quick start

Open your project in Claude Code and run:

```
/sdlc:setup
```

Claude asks three short questions: which folders hold your code, how you run your tests,
and which docs it should read. Then the workflow is on.

Now start your first feature:

```
/sdlc:new-spec add a login page
```

From here, Claude leads you through each step.

> [!TIP]
> Lost? Run `/sdlc:status`. It shows where every piece of work stands and what to run next.

---

<a id="big-ideas-and-jira"></a>

## 🧭 Start from a big idea or a Jira ticket

### A big idea: plan it first

Want to build a whole app, like a production RAG chatbot? Plan it with Claude first:

```
/sdlc:discover rag chatbot
```

Claude asks you questions, one at a time, like a sharp colleague.
What it is, who uses it, which tools (uv, database, …), what is out of scope.
It writes everything into `specs/requirements/rag-chatbot.md`, ending with a numbered **build order**:

```
1. Project setup (uv, .env.example, database)
2. Load and split documents
3. Store embeddings
...
```

Already planned it somewhere else? Give Claude the file: `/sdlc:discover my-plan.pdf`.
It reads it and asks only about the gaps.

Then build it one step at a time:

```
/sdlc:new-spec step 1
```

Each step still gets its own intent, with **deeper** questions about that one step, then a spec and a plan.
When a step teaches you something new, Claude updates the requirements document and notes what changed.

> [!NOTE]
> `/sdlc:discover` works before `/sdlc:setup` too. Setup then reads the document to suggest your code folders.

### A Jira ticket: start from your assigned work

```
/sdlc:jira
```

Claude lists your open Jira tickets. You pick one. Or name it straight away: `/sdlc:jira PAY-123`.
Claude reads the ticket, asks deeper questions about the gaps, and makes a normal spec folder,
like `specs/007-PAY-123-refund-button/`.

> [!IMPORTANT]
> **Jira is read only.** Claude never changes anything in Jira. If the work now differs from the
> ticket, it tells you what to update.

It needs Atlassian's Jira connection (an MCP server) in Claude Code:

```
claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp
```

Then run `/mcp` in a session to sign in. The first time, Claude asks for your Jira site and project,
and saves them in `.claude/sdlc-jira.json` (no passwords or tokens). Commit it, so your team skips this step.

---

<a id="how-it-works"></a>

## 🔄 How it works

```mermaid
flowchart LR
    A["🔵 Intent<br/><i>what & why</i>"] --> B["🟣 Spec<br/><i>how it behaves</i>"]
    B --> C["🔴 Plan<br/><i>files, order, proof</i>"]
    C -->|"🔑 you approve"| D["🟠 Build"]
    D --> E["🟢 Test<br/><i>real output</i>"]
    E --> F["🟡 Log<br/><i>notes for next time</i>"]

    classDef intent fill:#38bdf8,stroke:#0284c7,color:#0f172a
    classDef spec   fill:#a78bfa,stroke:#7c3aed,color:#0f172a
    classDef plan   fill:#fb7185,stroke:#e11d48,color:#0f172a
    classDef build  fill:#fb923c,stroke:#ea580c,color:#0f172a
    classDef test   fill:#4ade80,stroke:#16a34a,color:#0f172a
    classDef log    fill:#facc15,stroke:#ca8a04,color:#0f172a
    class A intent
    class B spec
    class C plan
    class D build
    class E test
    class F log
    linkStyle 2 stroke:#D97757,stroke-width:4px
```

Each step writes one small file. You say yes before the next step starts.

| Step | Command | File it writes | Who says yes |
|---|---|---|---|
| 🧭 **0. Discover** (big ideas only) | `/sdlc:discover <idea>` | `specs/requirements/<name>.md` | You |
| 🔵 **1. Intent** | `/sdlc:new-spec <idea>`, `/sdlc:new-spec step N` or `/sdlc:jira` | `intent.md` | You |
| 🟣 **2. Spec** | (same command) | `spec.md` | You |
| 🔴 **3. Plan** | `/sdlc:plan <spec folder>` | `plan.md` | **You**, by editing the file |
| 🟠 **4. Build** | (same command) | your code | Only allowed while a plan is approved |
| 🟢 **5. Test** | (same command) | test output, pasted into `plan.md` | — |
| 🟡 **6. Log** | `/sdlc:log-progress` | `progress/log.md` | — |

You don't need to remind Claude about any of this. In a project that is set up,
Claude loads the workflow rules by itself when you ask for a change.

### 📁 Example: what a feature folder looks like

```
specs/
  001-login-page/
    intent.md   "Users should log in with email. Why: we need accounts before payments."
    spec.md     R1: wrong password shows an error. R2: 5 failed tries lock the account...
    plan.md     Status: Approved. Files: src/auth.py, tests/test_auth.py. Proof: ...
```

---

<a id="safety-gate"></a>

## 🛡️ The safety gate

Rules on paper are easy to forget. So the plugin adds **hooks**
(small scripts that Claude Code runs at fixed moments). Two of them keep you safe.

### 1. The plan gate: runs before Claude creates or edits any file

Your code folders can only change while a plan is **open**.
A plan moves one step at a time, and only you can approve it:

```diff
  Plan status:   Draft  →  Approved  →  Built  →  Tested

+ You:           Draft → Approved           allowed
- Claude:        Draft → Approved           blocked
+ Claude:        Approved → Built → Tested  allowed
```

- **Open** means `Approved` or `Built`. Once a plan is `Tested`, it is closed, and new work needs a new plan.
- Only you can edit `.claude/sdlc.json`, the file that turns the gate on.

When the gate blocks something, Claude sees a clear message and knows what to do next:

```diff
- Blocked by sdlc: no open plan. Code in src/ needs a plan.md with Status Approved or Built
- (plans found: 001-login-page=tested). Run /sdlc:new-spec or /sdlc:plan.
```

### 2. The .env guard: keeps your secret keys away from Claude

A `.env` file holds real secret keys (API keys, passwords). Claude never needs to see them:
your program loads them by itself. So the guard blocks Claude from reading, changing,
searching or printing them.

| Claude tries… | Example | Result |
|---|---|---|
| to open a secrets file | Read `.env`, `.env.local`, `.ENV` | ❌ blocked |
| to edit or overwrite it | Edit `.env.production` | ❌ blocked |
| a shell command that names it | `cat .env`, `source .env` | ❌ blocked |
| to search or list it | Grep with `glob: ".env*"`, Glob `**/.env*` | ❌ blocked |
| to use the example file | Read or write `.env.example` | ✅ allowed |
| to read normal code | Read `config.py` | ✅ allowed |

`.env.example`, `.env.sample` and `.env.template` are allowed, because they only hold key
*names*, not real keys.

It is **on by default** after `/sdlc:setup`. To turn it off in a project, add this line
to `.claude/sdlc.json` yourself (Claude can't edit that file):

```json
"protect_env": false
```

> [!WARNING]
> **Known limits:**
> - The plan gate watches Claude's file tools, not shell commands. Claude could still
>   write a file through a shell command. The workflow rules tell it not to, but the hook can't stop it.
> - The `.env` guard catches commands that *name* a `.env` file. A tricky command like
>   `cat .e*`, or one that searches every file in the project, can still get through.
>   Keep `.env` in your `.gitignore` too.

---

<a id="fresh-sessions"></a>

## 🧹 Fresh sessions, not one giant session

**Every message you send makes Claude read the whole conversation again.** So a session that
has run all day costs more with every message, and Claude gets less focused. Compacting
(`/compact`, squeezing the chat into a summary) helps a bit, but it loses detail.

The cheap way: **one session per piece of work.** The files remember, so the chat doesn't have to.

```diff
- One giant session:  build 001 → build 002 → fix bug → /compact → build 003 → /compact …
+ Fresh sessions:     build 001 → /sdlc:log-progress → /clear → build 002 → /sdlc:log-progress → /clear …
```

The plugin helps at each step:

| When | What the plugin does |
|---|---|
| A plan becomes `Tested` | Claude suggests: "run `/sdlc:log-progress`, then `/clear`" |
| You run `/sdlc:log-progress` | It saves Done / Learned / Next, then tells you it's safe to `/clear` |
| A new session starts | Claude gets a short note: the rules, the open plan's file ("start here"), and your last "Next" lines |
| Each plan | has a **Read first** list: the few files a new session opens. No need to re-read the whole codebase |
| You compact anyway | The plugin tells the summary what to keep: the open plan, the current step, the last test result, and decisions not yet saved in files |
| Right after a compact | Claude is told details may be missing: re-read the plan, and suggest a fresh session at the next stop |

> [!TIP]
> Run `/context` to see how full the current session is. If it's big and your piece of work is done,
> `/sdlc:log-progress` and `/clear` beat another `/compact`.

---

## 🗂️ What setup adds to your project

```
.claude/sdlc.json        turns the workflow on, and lists the code folders to guard
.claude/rules/sdlc.md    your project's facts: test command, docs, code folders
specs/README.md          a short guide to the steps and status words
progress/log.md          the progress log
```

Your `CLAUDE.md` is **not** touched.
Commit these files, so everyone on your team gets the same workflow.

---

<a id="faq"></a>

## ❓ FAQ

<details>
<summary><b>Does it work with any language?</b></summary>
<br>
Yes. The plugin only looks at file paths and plan files. It doesn't care what your code is written in.
</details>

<details>
<summary><b>Does it slow down tiny fixes?</b></summary>
<br>
A little, on purpose. For a small fix you can make a folder with only <code>plan.md</code>, and skip the intent and spec.
</details>

<details>
<summary><b>I already planned my app in a chat. Can I use that?</b></summary>
<br>
Yes. Save it as a PDF or Markdown file and run <code>/sdlc:discover my-plan.pdf</code>. Claude reads it, asks only about the gaps, and turns it into a requirements document with a build order.
</details>

<details>
<summary><b>Can Claude change my Jira tickets?</b></summary>
<br>
No. <code>/sdlc:jira</code> is read only. It reads tickets and never creates, edits, comments on or moves them.
</details>

<details>
<summary><b>What about projects where I don't want it?</b></summary>
<br>
It does nothing there. The hooks only act in projects that have <code>.claude/sdlc.json</code>.
</details>

---

## 🔌 Turning it off

- **In one project:** delete `.claude/sdlc.json`.
- **Only the `.env` guard, in one project:** add `"protect_env": false` to `.claude/sdlc.json`.
- **Everywhere:** run `/plugin uninstall sdlc@neemydev`.

## ⬆️ Updating

Two steps. The first gets the latest list of versions. The second installs the new version.

```
/plugin marketplace update neemydev
/plugin update sdlc@neemydev
```

Then restart Claude Code. Or turn on auto-update: `/plugin` → **Marketplaces** → `neemydev`.
What changed in each version: [CHANGELOG.md](CHANGELOG.md).

---

## 🛠️ Working on this plugin

```bash
uv run pytest                      # run all tests
claude plugin validate --strict .  # check the plugin files
claude --plugin-dir .              # try your local copy in a session
```

How it was designed: [docs/design.md](docs/design.md). How it was built: [docs/plan.md](docs/plan.md).

Issues and pull requests are welcome. 💜

## 📄 License

MIT. See [LICENSE](LICENSE).

---

<div align="center">
<sub>Not an official Anthropic product. A community plugin by <a href="https://github.com/neemydev">neemydev</a>.</sub>
</div>
