---
name: maipriority
description: Read mAI.Priority projects from a laptop and propose documentation or estimate updates after code changes. Every write waits for the person to approve in the app.
---

# mAI.Priority skill

Use this skill when the person wants to read or maintain a mAI.Priority project from this checkout, or when code just changed and planning records should catch up.

When talking to the person, **initiative** means the project they see in the UI. When calling tools, use project ids.

The MCP server is a local stdio process. It reads `MAIPRIORITY_TOKEN` and optional `MAIPRIORITY_API_BASE` (default `https://app.maipriority.com`).

This skill never approves a proposal. Approval is a human action in mAI.Priority Settings, or a terminal command the person types with a token that has `proposals:approve`.

## MCP config snippet

```json
{
  "mcpServers": {
    "maipriority": {
      "command": "python3",
      "args": ["mcp/server.py"],
      "env": {
        "MAIPRIORITY_TOKEN": "mai_pat_…",
        "MAIPRIORITY_API_BASE": "https://app.maipriority.com"
      }
    }
  }
}
```

Use a placeholder in examples. Never paste a live secret into chat, logs, or docs.

## Setup

1. Confirm `MAIPRIORITY_TOKEN` is present. If it is missing, tell the person to mint a coding-tool token in Settings.
2. Resolve the project:
   - local mapping file `.maipriority.json` (`{"project_id": 123}`)
   - then `repo_url` match against `list_projects`
   - then ask the person to pick from the list
3. To connect a repo: read `git remote get-url origin` (or ask for the URL), write the local mapping, and `create_proposal` with `patch_project.repo_url`. Wait for approval.

## Direct maintenance the person asks for

When the person says “add a task”, “mark this done”, “edit the PRD”, or “set the estimate to 12 hours”:

1. Read the current project, tasks, documents, or estimates.
2. Draft one proposal that lists every op.
3. Show the proposal in the chat: resource, field, old value if known, new value.
4. Tell the person to approve in mAI.Priority (or run the documented approve command themselves).
5. After they say it is approved, `get_proposal` to confirm status. Never call approve.

## When code changes

Run when the person asks to sync planning records, or when a change just finished and this skill is in context. Nothing polls the repo.

Propose a documentation or estimate update when the diff changes stored product meaning:

| Code change | Document to propose | Estimate fields to propose |
|---|---|---|
| User-visible feature or behaviour | Existing or new `release_notes`. If a `prd` exists and is the source of truth, patch Requirements / User stories. New or patched `development` / `release` tasks when the board should show the work. | Task `est_hours` / `est_unit` for the work just done or still remaining. Project `est_hours` / `est_unit` and `projected_end_date` when remaining job size changed. |
| Bug fix | `release_notes` Fixes. A `test` or `development` task if one is open for that bug. | Task hours when the fix was larger or smaller than planned. |
| Breaking API, contract, or migration | `release_notes` Breaking changes and migration. `architecture` Integrations / Components when the shape of the system changed. `prd` Non-goals / Rollout when scope or rollout changed. | Dates and hours when migration work is real. |
| New dependency, service, store, or auth model | `architecture`: Context, Components, Data, Integrations, Security, Key decisions. | Project hours if the remaining job grew. |
| New or changed tests or CI | `test_plan`: Scope, Approach, Test cases coverage, Entry / Exit. | Task hours on `test` tasks when the plan changed. |
| Security or privacy behaviour | `release_notes` Security and privacy. `architecture` Security. | Hours only when the remaining work changed. |
| Scope cut or extra work found in code | `prd` Goals / Non-goals / Open questions. Tasks to add or close. `brainstorm` only when the person is still exploring. | Project and task `est_hours` / `est_unit`; dates if the end date moved. |

Document types: `brainstorm`, `prd`, `architecture`, `test_plan`, `release_notes`, `custom`. Prefer patching an existing document of that type. New documents start as `draft`. Content is markdown within the 100 000 character cap. A patch that replaces body text includes `expected_updated_at` from the last `get_document`.

Estimate fields: project `est_hours`, `est_unit`, `start_date`, `projected_end_date`; task `est_hours`, `est_unit`. Leave WSJF `effort`, financial phase hours, and time-entry actuals to the person in the app.

## Approval rule

Every write is a proposal. The person approves before any task, document, estimate, or `repo_url` changes. This skill may create many proposals over a session. It applies none of them.

If the person rejects, leave the project unchanged and offer a revised proposal.

Allowed ops: `create_project`, `patch_project`, `create_task`, `patch_task`, `create_document`, `patch_document`, `patch_project_estimate`.

Human approve command (the person types this; the skill does not):

```bash
curl -sS -X POST "$MAIPRIORITY_API_BASE/api/v1/proposals/PROPOSAL_ID/approve" \
  -H "Authorization: Bearer mai_pat_…"
```

That token must include `proposals:approve`. Coding-tool tokens omit that scope.
