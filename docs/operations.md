# Operating a robot

## Deploy or update

On the robot (Raspberry Pi 5), in the cmexa_install checkout:

```bash
git pull
bash deploy.sh --version jazzy-X.Y.Z --webapp-version jazzy-A.B.C
```

`deploy.sh` writes the flags into `robot.yaml`, renders `.compose.env` and the
mosquitto `bridge.conf`, pulls the images and starts the stack. Once
`robot.yaml` is complete, `bash deploy.sh` alone redeploys.

First deploy on a host: `robot.yaml` is created from `robot.example.yaml` (or
migrated from an old `.env`). Check the fields marked `CHECK`:

| Field | Meaning |
|---|---|
| `identity.robot` | `cmexaiii`, `cmexa` or `cmexamini`: selects launch files, URDF, configs, container names |
| `identity.instance` | MQTT id, `cmeresearch/<instance>/…` (`cmexaiii-001`, `cmexa-001`, `cmexamini-001`) |
| `ros.domain_id` | different on every robot (cmexa 11, cmexaiii 12, cmexamini 13) |
| `ros.nav_enabled` | also start the nav container |
| `ros.discovery_range` | `LOCALHOST` (default) or `SUBNET` for RViz from a laptop |
| `hardware.brickd_lan` | `false` (default); `true` opens brickd to the LAN for Brick Viewer |
| `host.input_gid` | `getent group input \| cut -d: -f3` on that robot; joystick access |

The mini needs the diff-drive blocks at the end of `robot.example.yaml`
(`drive_type: diff`, two feedback wheels, no strafing).

Don't edit `.compose.env`, `bridge.conf` or `.env` by hand; they are generated.

`render_config.py` (deploy.sh and the webapp's Apply) refuses a robot.yaml
with values outside the allowed set and deploys nothing: `identity.robot`
one of the three robots, `identity.instance` `[a-z0-9][a-z0-9-]{0,62}`,
`identity.name` at most 64 characters without line breaks or other control
characters, `ros.domain_id` 0–101, `ros.discovery_range` LOCALHOST/SUBNET,
`hardware.brickd_lan` true/false, plus launch file, map and image version
names. `.compose.env` holds only single-quoted, allow-listed values, and
deploy.sh parses it instead of sourcing it.

## Web login

There is no default password. The first `deploy.sh` run on a host generates a
random one for the user `admin`, stores it in `secrets/webapp.env` (mode 600,
gitignored), sets it in the webapp (`manage.py set_web_password`) and prints it
once at the end. On robots deployed before, the same run also disables the old
shared login `robot` with its default password; log in as `admin` from then on.

- Forgotten: `sudo cat secrets/webapp.env` in the deploy dir.
- New password: `bash deploy.sh --reset-web-password` (prints it again).
- The webapp never changes an existing account by itself; if setting the
  password fails (webapp image too old), deploy.sh warns and retries on the
  next deploy.

## Service work: RViz / ros2 CLI from a laptop

ROS 2 (DDS) stays on the robot: `ros.discovery_range: LOCALHOST` (default)
binds the hardware and nav containers to loopback; they share the host network
and still see each other, and `docker exec … ros2 topic list` on the robot
works. For RViz or `ros2` from a laptop set `ros.discovery_range: SUBNET` and
run `bash deploy.sh` (README: "Connecting a Linux PC"). Anyone on that network
can then publish to the robot, `cmd_vel` included. Set it back to `LOCALHOST`
and redeploy when done.

## Service work: Brick Viewer

brickd (TinkerForge, port 4223) has no password, so it listens on 127.0.0.1
only; the wheel drivers in the hardware container reach it there. To use Brick
Viewer from a laptop, set `hardware.brickd_lan: true` in robot.yaml and run
`bash deploy.sh`; brickd then listens on the LAN and anyone on that network can
drive the wheels. Set it back to `false` and redeploy when done.
(brickd authentication needs support in the wheel drivers and is a follow-up.)

## Useful commands on a robot

```bash
docker ps                                          # cmexaiii-hardware, -nav, cmexa-webapp, …
docker logs --tail 100 cmexaiii-hardware
docker exec -it cmexaiii-hardware bash             # ROS environment is sourced
  ros2 topic list | grep cmexa_base                # /cmexa_base/<wheel>/{cmd_vel,feedback,state}
  ros2 topic echo --once /cmexa_base/front_left/feedback
  ros2 topic hz /scan_combined                     # cmexamini: /scan
docker compose --env-file .compose.env -f docker-compose.prod.yml --profile nav restart nav
```

Robots must stand still before nav is restarted or a map is switched.

## Maps

- Record: nav in mapping mode (`ros.nav_launch: <robot>_nav_mapping.launch.py`),
  drive around, save in the webapp (Navigation → Maps). Files go to
  `/robot/data/maps` on the host.
- Load: in the webapp. It sets `ros.nav_launch` to localization and
  `ros.nav_map`, then recreates only the nav container. The robot must be at the
  place where the map was started: localization starts at the map origin and
  nothing warns when that is wrong.
- Saved poses belong to a map. After a new map they must be saved again.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `empty group name` when starting hardware | `host.input_gid` empty in robot.yaml |
| `denied` pulling from ghcr.io | a stale `docker login ghcr.io` on the host; `docker logout ghcr.io` (images are public) |
| Driving one robot moves another | both on the same ROS domain |
| Wheels don't turn, no errors | wheel topic names differ between images (mixed versions); deploy one release for all containers |
| Robot at the wrong place after loading a map | it was not at the map's start point when nav started |
| `/dev/input/js0` is a folder | udev rule `KERNEL=="js[0-9]*", MODE="0666"` in `/etc/udev/rules.d/99-joystick.rules` |
| brickd finds no bricks | the `cmexa-brickd` container must run privileged with `/dev/bus/usb` |

Every change to a robot (deploy, restart, robot.yaml edit) is done only on
explicit request: someone may be working with it.
