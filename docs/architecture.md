# Architecture

## Robots

| Robot | `identity.robot` | Drive | Controller | Wheels with motors | ROS domain |
|---|---|---|---|---|---|
| CMEXA III | `cmexaiii` | mecanum | `base_mecanum_controller` (mecanum_drive_controller) | 4 | 12 |
| CMEXA Mini | `cmexamini` | diff drive | `cmexa_base_diff_controller` (diff_drive_controller) | 2 (front_right, rear_left) | 13 |
| CMEXA | `cmexa` | mecanum | `base_mecanum_controller` (mecanum_drive_controller) | 4 | 11 |

CMEXA and CMEXA III share drivers, controllers and configs; only the robot
description differs (scanner positions, outer contour). bringup's `cmexa_*`
launch files run the `cmexaiii_*` ones with `robot:=cmexa`, which selects
`urdf/cmexa/` and `config/cmexa/`.

Each robot is a Raspberry Pi 5 (arm64) running the Docker stack below. Two
robots on one network **must** use different ROS domains: all of them use the
same topic names, so on a shared domain driving one robot moves the other.

## Repos

All on GitHub under `cme-research`, default branch `jazzy`, development on
`jazzy_dev`. Clone all with `bash clone_repos.sh` (vcs file `cmexa_robot.repos`).

| Repo | What it is | Image |
|---|---|---|
| `cmexa_install` | deploy/release repo: compose files, Dockerfiles, `robot.yaml` compiler, SHA pins | builds all |
| `cmeresearch_bringup` | launch files, configs per robot, `map_manager` node | hardware + nav |
| `cmeresearch_description` | URDF/xacro per robot, ros2_control block | hardware |
| `cmexa_base` | ros2_control hardware plugin, publishes wheel commands | hardware |
| `cmeresearch_stepper_driver` | one node per wheel, drives a TinkerForge Silent Stepper Bricklet | hardware |
| `cmeresearch_msgs` | `TinkerStepperCommand/Feedback`, `RobotState`, `NavStatus`, `SystemStats` | hardware + nav |
| `cmeresearch_robot_state` | SMACC2 state machine `sm_robot`, `map_pose_node`, `nav_status_node` | hardware |
| `mqtt_bridge` | ROS ↔ MQTT bridge (JSON) | hardware |
| `joy2twist` | joystick → twist with speed modes and e-stop | hardware |
| `ldlidar_stl_ros2` | LDROBOT LiDAR driver | hardware |
| `dual_laser_merger` | merges the two LiDARs of the CMEXA III (fork, no `jazzy_dev`) | hardware |
| `cmeresearch_environments` | prebuilt maps | nav |
| `cmeresearch_amr_webcontrol` | Django dashboard, own image and own releases | webapp |
| `cmeresearch_simulation` | Webots/Stage simulation (not in the robot images) | — |

## Containers on a robot

`docker-compose.prod.yml`, all `network_mode: host`, started by `deploy.sh`:

```
mosquitto ─┬─ webapp (cmexa-webapp) ── UNIX socket ── control (cmexa-control) ── Docker socket
           └─ hardware (<robot>-hardware) ── nav (<robot>-nav, profile "nav")
brickd (cmexa-brickd, USB access to the TinkerForge bricks)
```

| Container | Runs |
|---|---|
| `<robot>-hardware` | ros2_control + cmexa_base, stepper drivers, LiDAR, twist_mux, joy2twist, mqtt_bridge, sm_robot, map_pose_node |
| `<robot>-nav` | Nav2, slam_toolbox, map_manager, rosbridge (read-only `/map` for the webapp) |
| `cmexa-webapp` | Django dashboard, talks to the robot only via MQTT; no Docker access |
| `cmexa-control` | the only container with the Docker socket; fixed actions for the webapp (below) |
| `mosquitto` | broker on 127.0.0.1 only, bridges to the fleet broker |

Images: `ghcr.io/cme-research/cmexa_hardware|cmexa_nav|cmexa_brickd:<distro>-<version>`
and `ghcr.io/cme-research/cmeresearch_amr_webcontrol:<distro>-<version>`. All public.
`cmexa-control:local` is built on the robot by deploy.sh from `control/`
(official `docker:cli` image + python3/PyYAML), never pulled.

## Webapp ↔ Docker: cmexa-control

The webapp is reachable from the LAN/VPN, so it must not be able to start
containers: with the Docker API, any bug in it would be root on the robot. It
has no Docker socket, CLI or compose. `control/cmexa_control.py` (container
`cmexa-control`, `network_mode: none`) holds the socket and listens on
`/run/cmexa-control/control.sock` (volume `control_run`, mode 660, group 64100;
the webapp mounts it read-only and is in that group). No TCP port.

| Action | Does | Webapp feature |
|---|---|---|
| `apply_config` | `scripts/render_config.py` (validates robot.yaml), then `compose up -d --no-deps --force-recreate mosquitto hardware`, and nav (profile `nav`) if it is running | config page "Apply & restart" |
| `restart_nav` | render as above, then recreate only nav | load a map, start a new map |
| `status` | state, image, created and revision labels of the stack's containers | version badge |
| `logs` | `docker logs [-f] --tail <=1000` of an allow-listed container | log viewer |

Requests are one JSON line; anything else (another action, an extra
parameter, a container outside `cmexa-webapp`, `cmexa-brickd`, `mosquitto`,
`<robot>-hardware`, `<robot>-nav`) is refused. Every request is logged to the
container's stdout with the caller's uid/pid (`docker logs cmexa-control`).
render_config runs as the owner of the deploy dir, so `.compose.env` and
`bridge.conf` stay writable for deploy.sh.

The webapp mounts only `robot.yaml`, `config-audit.log` and `webapp-data/` from
the deploy dir, not the whole dir: cmexa-control runs the compose file and
`scripts/render_config.py` from there as root, so the webapp must not be able
to change them. It can still change robot.yaml, which is why render_config
validates every value before anything is started.

## How a drive command reaches a wheel

```
joystick (prio 100) ─┐
keyboard (prio 90)  ─┤
webapp → MQTT → mqtt_bridge → /mqtt/cmd_vel (prio 80) ─┼→ twist_mux → <controller>/cmd_vel
Nav2 (prio 10)      ─┘
<controller> → ros2_control → cmexa_base (hardware plugin)
  → /cmexa_base/<wheel>/cmd_vel  (TinkerStepperCommand)
  → stepper_driver_node per wheel → bricklet
  ← /cmexa_base/<wheel>/feedback (TinkerStepperFeedback) → cmexa_base → odometry
  ← /cmexa_base/<wheel>/state → sm_robot
```

The `/cmexa_base/` prefix comes from the ros2_control component name in the
URDF (`<ros2_control name="cmexa_base">`), because the plugin uses `~/<wheel>/...`
on its node. bringup remaps the drivers onto the same names. The two repos must
always agree; `docker/smoke_test.sh` checks it for both robots.

## Webapp ↔ robot

The webapp never talks DDS. Everything goes through MQTT topics
`cmeresearch/<instance>/...`, mapped to ROS by `config/<robot>/mqtt_bridge_params.yaml`
in bringup (`~/` = the instance prefix). Examples:

| MQTT | ROS | Direction |
|---|---|---|
| `~/mqtt/cmd_vel` | `/mqtt/cmd_vel` | to robot |
| `~/robot_cmd` | `/robot_cmd` (start_mission, emergency_stop, reset) | to robot |
| `~/amr_control/move_base_goal` | `/goal_pose` | to robot |
| `~/map/command` | `/map_manager/command` | to robot |
| `~/base/odometry`, `~/base/robot_pose`, `~/robot_state`, `~/navigation/status` | … | from robot |
| `~/map/status` | `/map_manager/status` (every 2 s) | from robot |

From the fleet broker only `robot_cmd` reaches the robot: the fleet publishes on
`cmeresearch/<instance>/cmd/robot_cmd` and the bridge in
`docker/mosquitto/bridge.conf.template` delivers it locally as
`cmeresearch/<instance>/robot_cmd`. Everything under `cmeresearch/<instance>/`
goes out to the fleet broker.

`mqtt_bridge` only reads `bridge1 … bridge<n_bridges>`; when adding a bridge,
raise `n_bridges` (a bringup test checks it).

## Navigation and maps

- slam_toolbox is the only localizer, in both modes. Nav2's own localization
  (AMCL, map_server) is switched off with `use_localization: False`.
- Mapping: `<robot>_nav_mapping.launch.py`. Localization: `<robot>_nav_localization.launch.py`,
  loads `/maps/<NAV_MAP>` (host `/robot/data/maps`).
- `map_manager` saves maps (`.posegraph/.data` for slam_toolbox, `.pgm/.yaml`,
  `.json` with the mapping session) and reports the current map. It never
  overwrites a map.
- Saved poses in the webapp belong to a map id: the map name, or the mapping
  session while mapping. "Navigate" refuses poses from another map.
- When loading a map, slam_toolbox starts at the map origin: the robot must be
  where the map was started. "Save & navigate" hands the current position over
  instead.
