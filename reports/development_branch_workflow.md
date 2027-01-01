# Development Branch Workflow

Date: 2027-01-01. The repository uses a two-branch model:

- **`main`** — stable production version. Render deploys from `main`
  (`render.yaml` → branch `main`). Treat it as release-ready only.
- **`dev`** — development branch for experiments, UI changes, fixes and
  testing. Nothing reaches users until it is merged into `main`.

> Git branches are **not** privacy boundaries: the repository is public, so
> both branches and their full histories are visible to anyone.

## Daily development

```powershell
git switch dev          # move to the development branch
git pull origin dev     # get the latest dev changes
```

Make changes, then publish them to `dev`:

```powershell
git add <specific-files>          # stage intended files only
git commit -m "Describe the change"
git push origin dev
```

## Promoting work to production

1. Make sure `dev` is tested locally (smoke tests, manual dashboard check).
2. Open a **Pull Request** on GitHub: `dev` → `main`.
3. Review the diff; verify tests pass on `main` after merge.
4. Merge (squash or merge commit — either is fine).
5. Render auto-deploys the updated `main`. Verify the live site afterwards.

## Returning to the stable branch

```powershell
git switch main
git pull origin main
```

## Rules of thumb

- Never commit directly to `main` for experiments — use `dev`.
- Keep `main` deployable at all times; if `dev` breaks something, fix it on
  `dev` before merging.
- Both `.joblib` models are Git LFS-tracked — clones/pulls fetch them
  automatically; avoid force-pushing or rewriting history on either branch.
- Render is connected to `main` only; do not point it at `dev`.
