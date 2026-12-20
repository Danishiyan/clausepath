# Rollback

## When to roll back
The deployed service returns errors, wrong results, or won't start, and the fix isn't immediate.

## Option A (fast): redeploy a previous build
1. Hosting dashboard → the service → deploys.
2. Pick the last good deploy → roll back.
3. Turn auto-deploy back on after the fix, if rolling back turned it off.

## Option B: revert in Git
1. `git revert <merge commit>` in a PR (never force-push or rewrite `main`).
2. Merging the PR triggers a normal deploy.

## Verify after rollback
- `GET /health` → `{"status": "ok"}`
- `GET /ready` → `{"status": "ready"}`
- `GET /version` → the expected version

## Record it
- A line under `[Unreleased]` in `CHANGELOG.md`.
- A GitHub issue with what went wrong and the root cause.
