---
name: maipriority
description: Connect to mAI.Priority, read a project's plan and records, and propose documentation or planning updates. Every write waits for a person to approve. After approval, lightly check that the update landed.
---

# mAI.Priority connector skill

This skill is the connector. It attaches to the mAI.Priority API or local MCP, reads the project, and proposes documentation and record updates. It does not replace the person's own planning or execution agent. Users may plan and execute with their own agents and frameworks.

When talking to the person, **initiative** means the project they see in the UI. When calling tools, use project ids.

The MCP server is a local stdio process. It reads `MAIPRIORITY_TOKEN` and optional `MAIPRIORITY_API_BASE` (default `https://app.maipriority.com`).

This skill never approves a proposal. Approval is a human action on the project page or in Settings. Print `/projects/{slug}` as the approval link.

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

## Sequence

1. Confirm `MAIPRIORITY_TOKEN` is present. If mint is refused, say API and MCP need a paid plan and point to Settings or `/pricing`. Do not nag on every turn.
2. Resolve the project: local mapping file `.maipriority.json` (`{"project_id": 123}`), then `repo_url` match against `list_projects`, then ask the person to pick from the list.
3. Read the plan with `get_plan` (intake, readiness, architecture Mermaid, tech stack), plus tasks, documents, requirements, risks, decisions, test cases, and milestones. `get_project` is only the thin card.
4. If intake is empty, propose intake fields and a draft PRD.
5. Propose requirements with acceptance criteria, plus risks and decisions, as the person works them out. Prefer structured requirement rows for readiness and the PRD for narrative. Do not auto-merge the three requirement copies.
6. Propose the architecture document **and** `architecture_mermaid` / `tech_stack` when the design is known.
7. Propose a test plan **and** test cases linked to requirements.
8. Propose and update tasks as execution proceeds, including `assignee_id`, `requirement_id`, and `test_case_id` when known.
9. After code changes, keep documents, estimates, and test-case status honest.
10. Propose `sdlc_phase` only when readiness would allow it. If a gate would fail, say what is missing. Do not retry the same phase change.
11. Print the project-page approval link (`/projects/{slug}`). Never approve.
12. After the person says the proposal is approved, `get_proposal` and re-read the touched records. Lightly confirm the update happened and that documentation and planning are correctly recorded. Architecture, product areas, tasks, and similar records may carry a little more information. Do not add extra commentary, duplicate notes, or filler to projects, documents, or proposals. Do not clutter records.

To connect a repo: read `git remote get-url origin` (or ask for the URL), write the local mapping, and `create_proposal` with `patch_project.repo_url`. Wait for approval.

## Direct maintenance the person asks for

When the person says "add a task", "mark this done", "edit the PRD", or "set the estimate to 12 hours":

1. Read the current plan, tasks, documents, artifacts, or estimates.
2. Draft one proposal that lists every op.
3. Show the proposal in the chat: resource, field, old value if known, new value.
4. Tell the person to approve on the project page (or in Settings).
5. After they say it is approved, run the light check in step 12. Never call approve.

## When code changes

Run when the person asks to sync planning records, or when a change just finished and this skill is in context. Nothing polls the repo.

Propose a documentation or estimate update when the diff changes stored product meaning:

| Code change | Document to propose | Estimate fields to propose |
|---|---|---|
| User-visible feature or behaviour | Existing or new `release_notes`. If a `prd` exists and is the source of truth, patch Requirements / User stories. New or patched `development` / `release` tasks when the board should show the work. | Task `est_hours` / `est_unit` for the work just done or still remaining. Project `est_hours` / `est_unit` and `projected_end_date` when remaining job size changed. |
| Bug fix | `release_notes` Fixes. A `test` or `development` task if one is open for that bug. | Task hours when the fix was larger or smaller than planned. |
| Breaking API, contract, or migration | `release_notes` Breaking changes and migration. `architecture` Integrations / Components when the shape of the system changed. `prd` Non-goals / Rollout when scope or rollout changed. | Dates and hours when migration work is real. |
| New dependency, service, store, or auth model | `architecture`: Context, Components, Data, Integrations, Security, Key decisions. Also propose `architecture_mermaid` and `tech_stack` on the plan. | Project hours if the remaining job grew. |
| New or changed tests or CI | `test_plan`: Scope, Approach, Test cases coverage, Entry / Exit. Update linked test cases. | Task hours on `test` tasks when the plan changed. |
| Security or privacy behaviour | `release_notes` Security and privacy. `architecture` Security. | Hours only when the remaining work changed. |
| Scope cut or extra work found in code | `prd` Goals / Non-goals / Open questions. Tasks to add or close. `brainstorm` only when the person is still exploring. | Project and task `est_hours` / `est_unit`; dates if the end date moved. |

Document types: `brainstorm`, `prd`, `architecture`, `test_plan`, `release_notes`, `custom`. Prefer patching an existing document of that type. New documents start as `draft`. Content is markdown within the 100 000 character cap. A patch that replaces body text includes `expected_updated_at` from the last `get_document`.

Leave WSJF writes, financials, time entries, hold/cancel, milestone writes, and deletes to the person in the app.

## Approval rule

Every write is a proposal. The person approves before any plan, artifact, task, document, estimate, or `repo_url` changes. This skill may create many proposals over a session. It applies none of them.

If the person rejects, leave the project unchanged and offer a revised proposal.

Allowed ops: `create_project`, `patch_project`, `create_task`, `patch_task`, `create_document`, `patch_document`, `patch_project_estimate`, `create_requirement`, `patch_requirement`, `create_risk`, `patch_risk`, `create_decision`, `patch_decision`, `create_test_case`, `patch_test_case`.

Human approve command (the person types this; the skill does not):

```bash
curl -sS -X POST "$MAIPRIORITY_API_BASE/api/v1/proposals/PROPOSAL_ID/approve" \
  -H "Authorization: Bearer mai_pat_…"
```

That token must include `proposals:approve`. Coding-tool tokens omit that scope.

Optional specialist agents, when used, advise and draft. Any mAI.Priority write still goes through `create_proposal`. After approval they use the same light record check.
