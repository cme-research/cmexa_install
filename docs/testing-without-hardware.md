# Testing without a robot

## Nav stack with a simulated robot (`tools/sim`)

Runs the real launch files, Nav2, slam_toolbox and map_manager from a released
nav image against a simulated robot: a 360° LiDAR in an 8 × 6 m room,
perfect odometry and the true pose on `/truth`. Runs on any machine with
Docker, without network access, so it cannot reach a robot.

```bash
tools/sim/run.sh cmexaiii tools/sim/scenarios/map_save_load.sh
tools/sim/run.sh --image ghcr.io/cme-research/cmexa_nav:jazzy-0.9.0 cmexamini tools/sim/scenarios/map_save_load.sh
# with an unreleased bringup checkout laid over the image:
tools/sim/run.sh --bringup ../cmeresearch_bringup cmexaiii tools/sim/scenarios/save_and_navigate.sh
# cmexa: its launch files are not in images up to 0.9.0, so lay bringup over it
tools/sim/run.sh --bringup ../cmeresearch_bringup cmexa tools/sim/scenarios/map_save_load.sh
```

`--bringup` copies that checkout's `launch/`, `config/` and existing Python
node scripts over the installed package, so launch/config/map_manager changes
can be tested before any release. C++ changes and new executables need an
image build instead.

A scenario is a bash file sourced after `tools/sim/lib.sh`:

| Helper | Does |
|---|---|
| `start_nav mapping` / `start_nav localization <map>` | launch the robot's nav launch file |
| `stop_nav` | stop it completely |
| `start_robot`, `reset_robot` | start the simulated robot / put it back at the origin (only while nav is stopped) |
| `drive` | drive a ~30 s loop through the room |
| `pose_error <label>` | distance between `map → base_link` and the true pose |
| `nav_goal <x> <y>` | send a Nav2 goal, prints status (4 = succeeded) |
| `map_cmd '<json>'`, `map_status` | talk to map_manager |

Output, logs (`scenario.log`, `nav-*.log`, `robot.log`) and saved maps go to a
new folder under `$SIM_OUT` (default `/tmp`).

What a good run looks like (0.9.0, all three robots; cmexa with `--bringup`):
pose error 0–4 mm after mapping and after loading, goal status 4. Loading with the robot away from the
map's start point gives errors of metres. That is how slam_toolbox
localization behaves, not a test failure.

Limits: no wheels, no ros2_control, no hardware container. The robot is
holonomic and its odometry has no drift, so this tests the logic and the wiring,
not tuning.

## Hardware container

- `docker/smoke_test.sh` in a built image: launch files load, all executables
  exist, wheel topics of description and bringup match.
- `cmeresearch_stepper_driver` has a simulation mode (parameter
  `hw_simulation: true`, see `test/test_node_simulation.launch.py`) that runs
  the drivers without bricklets.
- A full hardware launch without bricks starts, but the drivers report
  connection errors; enough to check topic names (`ros2 topic list`) and
  controller loading.

## Two robots

To check that two robots don't interfere, run both stacks in the **same**
network namespace (e.g. a second container with `--network container:<first>`)
and the robots' domains. Separate `--network none` containers can't see each
other at all, so such a test proves nothing.

## Webapp

`python manage.py test` in cmeresearch_amr_webcontrol. For browser checks, run
the webapp container against a local mosquitto with
`ROBOT_CONFIG_FILE` pointing at a test robot.yaml, and use Playwright
(`mcr.microsoft.com/playwright` image). Container restarts, logs and versions
go through cmexa-control (`control/`); the webapp tests mock its client. The
service itself: `python3 control/test_cmexa_control.py`. End to end: run
`control/cmexa_control.py` in its image with a scratch deploy dir and dummy
containers, and the webapp with that socket volume mounted.

## Webots

`cmeresearch_simulation` has a Webots world for the CMEXA III with
ros2_control. It still uses older topic names and is not part of the release
images; use it for visual checks, not as a release gate.
