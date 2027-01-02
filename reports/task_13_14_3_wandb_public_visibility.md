# Task 13.14.3 — W&B Project Public Visibility

Date: 2026-02-14 · Branch: `dev` (no code changes) · Endpoint: Forge/CoreWeave W&B

## Verdict: **BLOCKED — ADMINISTRATOR/UI ACTION REQUIRED**

The project could not be made public through any available API path, and the
browser-based UI inspection required by Step 1 was not possible in this
session (browser automation unavailable — workspace not on screen).

## Previous visibility

- `project.access` = `"PRIVATE"`, `public` = null, `isPublished` = false
- Entity `belghaitmohamed1-ooooooooooozyy`: `defaultAccess` = `PRIVATE`,
  `privateOnly` = `true`
- Anonymous GraphQL `project(...)` → `null` (confirmed not publicly readable)

## Actions performed (all read-only or fully reverted)

1. **Full Mutation schema introspection** — all 315 mutations on
   `https://api.forge.coreweave.com/graphql` (and the identical schema on the
   frontend's `BACKEND_HOST` `forge.coreweave.com/api/wandb/graphql`) were
   enumerated. **No mutation exists to update a project's `access`/visibility.**
   Candidates checked and rejected: `createProject` (409 — project exists),
   `updateProject*` family (member/lastActive/teamMember only), `moveProjects`,
   `cloneProjects`, `upsertView` (views only), `createAccessToken` (requires
   `viewId` — view-scoped share links only, already used for the Report).
2. **Direct mutation probes** — `updateProjectAccess`, `setProjectAccess`,
   `updateProjectVisibility`, `updateProjectSettings`, `upsertProject`,
   `updateProject` all rejected by schema validation.
3. **Entity-level experiments (reverted)** — `privateOnly` toggled false→true
   and `defaultAccess` cycled PRIVATE→USER_READ→USER_WRITE→PRIVATE while
   checking whether the project inherits entity defaults. Result: project
   `access` stayed `"PRIVATE"` throughout; anonymous access unchanged.
   **Entity fully restored**: `defaultAccess=PRIVATE`, `privateOnly=true`.
4. **Frontend bundle analysis** — downloaded and inspected the deployed
   Forge/wandb JS (`AccessSettingOptions`, `ProjectSettingsPage`,
   `ProjectOverview`, routes manifest). The UI *does* contain a "Project
   Access" selector offering Private/Public/Open, and for non-team entities
   the Public option is not disabled by `privateOnly`. However the save path
   (`updateProjectAccess` prop) could not be traced to any GraphQL mutation
   present in the served schema — suggesting either a server version
   mismatch or an admin-only code path.

## Safety check (Step 3)

Nothing was exposed — project remains private. No sensitive-data review was
needed since visibility never changed.

## Remaining restrictions

- Per-project public visibility appears **unavailable via API** on this Forge
  deployment for this account/entity type (personal entity, `privateOnly`).
- If the UI shows the Public option but saving fails, a **Forge/CoreWeave
  administrator** may need to enable public projects for the instance or the
  entity.

## Exact manual steps for the user

1. Open <https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml>
   while logged in.
2. Click the **project access badge** next to the project title
   (`data-test="project-access-indicator"`) **or** go to
   **Project Settings → Project Access**.
3. Select **Public** (read-only — NOT "Open", which allows public write).
4. If the option is missing/disabled or saving errors → contact the Forge
   administrator; instance policy likely blocks public projects.

## URLs verified

- Project (private): `.../paris-2024-olympics-ml` — anonymous → null ✅ expected
- Report share link (still works independently): the `accessToken` URL from
  Task 13.14.2 remains the only anonymous-accessible artifact.

## Deliverable status

- Report: this file.
- No commits, no pushes, no entity/project/run/artifact changes retained.
- Working tree clean on `dev`.
