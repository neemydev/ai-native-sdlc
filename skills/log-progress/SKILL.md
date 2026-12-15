---
name: log-progress
description: Add an entry to progress/log.md in the sdlc workflow (what was done, what was learned, what is next), so the next session knows where to start. Use at the end of a session or after a plan is Tested.
argument-hint: "[note]"
---

# Log progress

Extra note from the user: $ARGUMENTS

If `progress/log.md` doesn't exist, create it from `${CLAUDE_PLUGIN_ROOT}/templates/progress-log.md` first.

Before writing: did this session teach something that changes a requirements document in
`specs/requirements/` (a feature, a tool, the build order)? If yes, and it isn't updated yet,
update it now, with a line under `## Changes`.

Add a new entry at the **top** of the log (below the header and the first `---`):

```markdown
## YYYY-MM-DD — <short title>

**Done**
- <what we built or decided, with spec folders and their status>

**Learned**
- <things that surprised us or that we'd do differently>

**Next**
- <the very next step, as a command if possible, e.g. /sdlc:plan specs/004-x>

---
```

Rules:
- Base it on what really happened in this session. Short lines, plain words.
- **Next** matters most: the next session reads it first. Make the first line the very next step.
- If any spec's status changed but its file wasn't updated, update that Status line too
  (never to `Approved` for a plan: only the user does that).

## Finish

Tell the user, in plain words:
- "Saved. It's safe to start fresh now: type `/clear` (or open a new chat)."
- "The next session starts from this entry, so nothing is lost. A fresh session is cheaper
  than one long one, and Claude stays focused."

You can't run `/clear` yourself: only the user can.
