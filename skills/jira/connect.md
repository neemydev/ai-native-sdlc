# Connect to Jira (read only)

In this file, `${CLAUDE_PLUGIN_ROOT}` means the plugin's folder: two folders above this file.

Used by `/sdlc:jira`, `/sdlc:discover <EPIC-KEY>` and `/sdlc:new-spec step N` (when the step has a Jira key).
When this is done, you know the site's `cloud_id` and the `project_key`.

**Read only.** Only read from Jira. Never call a Jira tool that creates, edits, comments,
moves (transitions), assigns, links, logs work, watches, uploads or deletes anything.
That includes general tools that run write or delete actions for you.
If the user asks for a change in Jira, tell them to do it in Jira themselves.

## 1. Is there a Jira connection?

The plugin has no Jira connection of its own. It uses Atlassian's MCP server, if the user added it.
(MCP is how Claude Code gets extra tools from outside services.)
Tool names start with a prefix that depends on how it was added, so match on the **end** of the name.

Look for tools whose names end in `searchJiraIssuesUsingJql` and `getJiraIssue`.

**Missing?** Say there is no Jira connection, and how to add one. Then stop.
- In Claude Code: run
  `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp`,
  then run `/mcp` in a session to sign in.
- Or in claude.ai: add the Atlassian connector from the connectors directory.
- Source: https://github.com/atlassian/atlassian-mcp-server (Atlassian's current docs).

**A call fails?** (signed out, no access, ticket not found) Say what failed, in plain words. Then stop.
Never guess what a ticket says.

## 2. Is a site and project already chosen?

Look for `.claude/sdlc-jira.json`:

```json
{ "version": 1, "site_url": "https://acme.atlassian.net", "cloud_id": "…", "project_key": "PAY" }
```

- **It exists and is fine:** use it. Done.
- **It exists but cannot be read** (bad JSON, or `site_url`, `cloud_id` or `project_key` is missing):
  say so, show what is wrong, and ask before writing a new one.
- **It is missing**, or the user asked for `--switch`: go to step 3.

## 3. First time: pick the site and project

1. List the sites with the tool whose name ends in `getAccessibleAtlassianResources`.
   One site: use it. More than one: ask which.
2. List the projects. Use the tool whose name ends in `listJiraProjects` (new name)
   or `getVisibleJiraProjects` (old name). Ask which one.
   If neither tool is there, ask the user to type the project key (like `PAY`).
   Check it with a search for `project = <KEY>` that returns at most 1 result.
3. Write `.claude/sdlc-jira.json` with `version`, `site_url`, `cloud_id` and `project_key`.

No token or password is ever stored. Sign-in belongs to the MCP connection.
The file is not secret. It is one shared file for the team: suggest committing it,
so teammates skip these questions.

**`--switch`:** before writing, warn that once committed, this changes the project for the whole team.
