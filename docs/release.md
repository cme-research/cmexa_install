# Branches, PRs and releases

## Branches

| Branch | Role |
|---|---|
| `jazzy_dev` | development; feature PRs target it |
| `jazzy` | stable, default branch; only changes through promotion PRs from `jazzy_dev` (and release-please PRs) |

`dual_laser_merger` has no `jazzy_dev`: PRs go to `jazzy`, and it is a fork, so
always pass `--repo cme-research/dual_laser_merger` to `gh pr create`.

Both branches are protected by the "CI required" ruleset: no direct pushes,
the PR's checks must pass.

## Merging

- bringup, description, stepper_driver, webcontrol: a workflow enables GitHub
  auto-merge on every new PR, so it merges itself once CI is green. Open
  unfinished work as **draft**.
- cmexa_install: no automatic merge. Enable it per PR when it should go in:
  `gh pr merge <n> --repo cme-research/cmexa_install --auto --merge`.
- Merge commits, not squash (`--merge`).
- `gh pr edit --base` fails; retarget with
  `gh api -X PATCH repos/cme-research/<repo>/pulls/<n> -f base=jazzy_dev`.
- A retargeted PR does not start CI by itself; update its branch
  (`gh api -X PUT repos/cme-research/<repo>/pulls/<n>/update-branch`).

## Getting a ROS change onto a robot

1. PR into `jazzy_dev` of the ROS repo, CI green, merged.
2. Promotion PR `jazzy_dev → jazzy` in that repo, merged.
3. cmexa_install's hourly job (`bump-sub-repos.yml`) opens `bump/<repo>-<sha>`
   PRs that pin the new `jazzy` SHA in `docker/hardware.repos` / `docker/nav.repos`.
   If several repos must change together, close those and open **one** PR
   that bumps all of them (CI then tests them together).
4. Merge the bump PR into cmexa_install `jazzy_dev`; its CI builds both images
   and runs the smoke test (the arm64 hardware build takes up to 45 min).
5. Promotion PR in cmexa_install `jazzy_dev → jazzy`. On merge, `docker-build.yml`
   pushes `cmexa_*:jazzy` and `jazzy-<sha>`, and release-please opens
   `chore(jazzy): release jazzy X.Y.Z`.
6. Merge the release PR → tag `jazzy-vX.Y.Z`, GitHub release, and the promote
   job retags the images to `jazzy-X.Y.Z`, `jazzy-X.Y`, `jazzy-X`, `jazzy-latest`.
7. On the robot: `bash deploy.sh --version jazzy-X.Y.Z` (see operations.md).

Promotions and releases are done only when the user asks for them.

The webapp (cmeresearch_amr_webcontrol) is released on its own: promoting it
to `jazzy` releases it automatically (image `cmeresearch_amr_webcontrol:jazzy-X.Y.Z`).
Its version is independent of cmexa_install's; `deploy.sh --webapp-version`
picks it.

## Checking a release

```bash
gh release list --repo cme-research/cmexa_install --limit 3
# an image tag exists (images are public, no login needed):
docker manifest inspect ghcr.io/cme-research/cmexa_nav:jazzy-X.Y.Z | grep architecture
```

All three images (`cmexa_hardware`, `cmexa_nav`, `cmexa_brickd`) need amd64
and arm64.

## When something goes wrong

- Release PR merged but no images: the promote job waits up to 60 min for the
  `jazzy-<sha>` build; look at the "Docker Multi-Arch Build & Release" run.
- Auto-merge enabled with `GITHUB_TOKEN` triggers no follow-up workflows; if a
  promotion merged but no release started, re-run release-please and
  docker-build via `gh workflow run`.
- Changelog lines appear twice when the same commit message exists on both
  branches; harmless.
