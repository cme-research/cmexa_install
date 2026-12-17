---
name: release
description: Promote CME Research repos from jazzy_dev to jazzy, bump the pinned SHAs in cmexa_install and release new robot images (release-please, GHCR). Use when the user asks to promote, release, publish a new version, bring changes to the robots, or asks why a merged change is not on a robot yet. Only act on an explicit request to promote or release.
---

# Release

Full background: `docs/release.md` in cmexa_install.

## Check the state first

```bash
for r in cmeresearch_bringup cmeresearch_description cmexa_base cmeresearch_stepper_driver \
         cmeresearch_robot_state cmeresearch_msgs mqtt_bridge joy2twist cmeresearch_amr_webcontrol cmexa_install; do
  echo "$r: $(gh api repos/cme-research/$r/compare/jazzy...jazzy_dev --jq .ahead_by) commits ahead"
done
gh pr list --repo cme-research/cmexa_install
gh release list --repo cme-research/cmexa_install --limit 2
```

## Steps

1. For each ROS repo with commits ahead that should ship: promotion PR
   `gh pr create --repo cme-research/<r> --base jazzy --head jazzy_dev --title "feat: promote <summary> to jazzy"`.
   Wait for CI and the merge (auto-merge in most repos).
2. cmexa_install: wait for the hourly `bump/<repo>-<sha>` PRs, or make one PR
   that bumps all promoted repos at once in `docker/hardware.repos` and
   `docker/nav.repos` (needed when repos depend on each other; close the
   single bump PRs then). Check the pinned SHA = `gh api repos/cme-research/<r>/commits/jazzy --jq .sha`.
3. Merge it into cmexa_install `jazzy_dev` (`gh pr merge <n> --auto --merge`).
   CI builds both images for both architectures (up to 45 min).
4. Promotion PR in cmexa_install, auto-merge it.
5. release-please opens `chore(jazzy): release jazzy X.Y.Z`; check the
   changelog makes sense, auto-merge it.
6. Wait for the images, then check them:
   `docker manifest inspect ghcr.io/cme-research/cmexa_{hardware,nav,brickd}:jazzy-X.Y.Z`
   (amd64 + arm64 each).
7. Report the version and the deploy command
   (`bash deploy.sh --version jazzy-X.Y.Z [--webapp-version jazzy-A.B.C]`) plus
   anything robot owners must do (e.g. re-save poses). Don't deploy yourself
   unless asked.

Use background waits (`gh pr checks --watch`, a polling loop with
`run_in_background`) instead of sleeping in the foreground.
