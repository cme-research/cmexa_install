---
name: ros2-dev
description: Make a change to the CME Research ROS 2 stack (cmeresearch_bringup, cmeresearch_description, cmexa_base, cmeresearch_stepper_driver, cmeresearch_robot_state, mqtt_bridge, joy2twist, cmeresearch_msgs, webapp) from branch to merged PR. Use for any feature, fix, launch/config change, new topic or parameter on the CMEXA III or CMEXA Mini, even when the request names only one repo.
---

# Changing the ROS 2 stack

Read `docs/architecture.md` and `docs/development.md` in cmexa_install first if
you have not in this session.

## 1. Find every repo the change touches

- Topic, parameter or message names are contracts between repos. Search the
  whole workspace (`grep -rn "<name>" ~/git/ros2_ws/src --include=*.py --include=*.yaml --include=*.xacro --include=*.cpp`),
  not only the repo you were pointed at.
- Webapp ↔ robot goes through `config/<robot>/mqtt_bridge_params.yaml` in
  bringup; a new MQTT topic needs a bridge there and `n_bridges` raised.
- Every robot (`cmexaiii`, `cmexa`, `cmexamini`) normally needs the change;
  their configs live side by side in `config/<robot>/`. `cmexa` has no launch
  logic of its own: `cmexa_*.launch.py` runs `cmexaiii_*.launch.py` with
  `robot:=cmexa`, so a launch change for CMEXA III also applies to CMEXA, and a
  config change must be made in `config/cmexa/` too. cmexamini has its own
  `launch/cmexamini_*.launch.py`.

## 2. Work in a worktree per repo

```bash
git -C <repo> fetch -q
git -C <repo> worktree add -b <type>/<topic> .claude/worktrees/<topic> origin/jazzy_dev
```

(`dual_laser_merger`: base `origin/jazzy`.)

## 3. Change and test

- Write the code with the `ros2-cpp` or `ros2-python` skill (C++ for control,
  vision, time-critical; Python otherwise; see `docs/coding.md`).

- Add a test that fails without the change (bringup: `test/test_bringup_config.py`
  or a new test file; run `python3 -m pytest -q test`).
- For C++ packages: `colcon build --packages-select <pkg>` and
  `colcon test --packages-select <pkg> --ctest-args -LE linter --pytest-args -m "not linter"`.
- Launch/config/nav changes: also run the simulation with your checkout,
  `tools/sim/run.sh --bringup <bringup worktree> <robot> <scenario>` (see the
  `test-without-hardware` skill). Run it for both robots.
- Cross-repo topic changes: build both images with the new SHAs and run
  `docker/smoke_test.sh` (see `docs/development.md`).

## 4. PRs

- One PR per repo into `jazzy_dev`, conventional-commit title.
- Say in the body what was tested and how, and what was not (real robot).
- Open as draft if it must not merge yet: in most ROS repos a PR merges itself
  when CI is green.
- Changes that must reach the robot together: after promotion, one combined
  bump PR in cmexa_install (see the `release` skill).
- Don't promote, release or deploy unless the user asks.
