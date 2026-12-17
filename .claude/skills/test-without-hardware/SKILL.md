---
name: test-without-hardware
description: Test CME Research nav, SLAM, map or launch/config changes without a robot, by running the released nav image with a simulated robot (tools/sim in cmexa_install). Use before proposing or merging any change to launch files, Nav2/slam_toolbox configs or map_manager, when asked to verify robot behaviour, and to reproduce a nav bug.
---

# Testing without hardware

Details and limits: `docs/testing-without-hardware.md` in cmexa_install.

```bash
cd ~/git/ros2_ws/src/cmexa_install
tools/sim/run.sh [--image ghcr.io/cme-research/cmexa_nav:jazzy-X.Y.Z] \
                 [--bringup <bringup checkout>] <cmexaiii|cmexa|cmexamini> <scenario.sh>
```

1. Pick or write a scenario in `tools/sim/scenarios/`. Helpers come from
   `tools/sim/lib.sh` (`start_nav`, `stop_nav`, `start_robot`, `reset_robot`,
   `drive`, `pose_error`, `nav_goal`, `map_cmd`, `map_status`).
2. Run it first **without** your change (old behaviour, released image), then
   with `--bringup <your worktree>`. A test that passes on both proves nothing.
3. Run it for both robots.
4. Report the numbers (pose error, goal status) and what the simulation does
   not cover (wheels, hardware container, real sensor noise).

Pitfalls seen before:
- Move the simulated robot (`reset_robot`) only while nav is stopped.
- `stop_nav` must really end the old nodes; two slam_toolbox instances give
  plausible but wrong results.
- Runs use `--network none`; to test two stacks talking, share one network
  namespace between containers.
- The first run pulls the image (minutes); output appears only at the end
  when piped, but is also in `$OUT/scenario.log`.
