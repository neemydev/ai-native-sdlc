# Requirements: <name>

**Status:** Draft  <!-- Draft → Approved -->
**Date:** YYYY-MM-DD
**Source:** conversation  <!-- or: <file name> | Jira <EPIC-KEY> <link> -->

> The big picture for one big idea. Each step in the build order below becomes its own
> spec folder, with its own intent, spec and plan. This file stays true as we learn:
> see "Changes" at the end.

## The idea (in the user's words)
What we want to build and why. One short paragraph.

## Who uses it
The people who use it, and what each of them needs from it.

## Goals / Non-goals / Anti-goals
- **Goals:** what it must do.
- **Non-goals:** what it will not do (for now).
- **Anti-goals:** what would make it a failure, even if it works.

## Features
Numbered, so the build order can point to them. Mark each one "now" or "later".
- **F1.** (now)
- **F2.** (now)

## Tools and services
| Part | Choice | Why |
|---|---|---|
| Language / package manager | | |
| Database | | |
| Outside services | | |
| Env variables (names only, never values) | | |

## Data
Where the data comes from, how big it is, and how private it is.

## Quality needs (speed, scale, security, cost)
Only the ones that matter. Use numbers where you can.

## Build order
Small steps. Each step can be built and tested on its own.
"Spec folder" is filled in when the step's folder is made. Whether a step is done
comes from that folder's plan.md, not from this table.

| Step | What | Covers | Jira | Spec folder |
|---|---|---|---|---|
| 1 | Project setup (package manager, .env.example, database, test command) | F1 | | |
| 2 | <first feature> | F2 | | |

## Sources
Current docs we read (links), with one line on what each one told us.
-

## Open questions
-

## Changes
What changed after this file was approved, and why. Newest last.
- YYYY-MM-DD: <what changed>, because <what we learned, and in which step>.
