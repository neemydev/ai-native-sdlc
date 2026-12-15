---
name: status
description: Show where every spec stands in the sdlc workflow (intent, spec and plan status for each folder in specs/), which plan is open, the latest progress "Next" lines, and the next command to run.
---

# Status

If `.claude/sdlc.json` is missing, say the workflow isn't set up here and suggest `/sdlc:setup`. Stop.

1. Find every spec folder: any folder under `specs/` that holds `intent.md`, `spec.md` or `plan.md`
   (skip folders starting with `_`, and skip `specs/requirements/`).
2. For each, read the Status line of each file. Show a small table, oldest first:

   | Folder | Intent | Spec | Plan |
   |---|---|---|---|
   | 001-login-page | Approved | Approved | Tested |
   | 002-password-reset | Approved | Draft | — |

   Then, for each requirements document in `specs/requirements/`: its name and Status, and its
   **Build order**, one line per step, with the step's state taken from its spec folder:
   no folder yet, or the Status of its intent / spec / plan. Example:

   ```
   rag-chatbot (Approved)
     1. Project setup        Tested
     2. Load documents       plan Built
     3. Store embeddings     no folder yet   ← next
   ```

3. Say which plan is **open** (Status `Approved` or `Built`). If none: "No open plan. Code is locked."
4. Show the code folders from `.claude/sdlc.json`.
5. Show the **Next** lines of the newest entry in `progress/log.md`.
6. Suggest the one next command, for example:
   - spec not approved yet → keep working on it with `/sdlc:new-spec`;
   - spec approved, no plan → `/sdlc:plan specs/002-password-reset`;
   - plan `Draft` → "Change its Status to Approved when you're happy with it";
   - plan `Built` → "Try it; I'll set it to Tested when you say it works";
   - a requirements document is still `Draft` → keep working on it with `/sdlc:discover`;
   - the next build-order step has no folder → `/sdlc:new-spec step 3`;
   - everything `Tested` → `/sdlc:new-spec <next idea>`, or `/sdlc:discover <big idea>` for something large.

Keep it short. Don't change any files.
