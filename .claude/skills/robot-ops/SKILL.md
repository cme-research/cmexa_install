---
name: robot-ops
description: Inspect, deploy to or troubleshoot a CME Research robot (CMEXA III, CMEXA Mini) running the cmexa_install Docker stack: robot.yaml, deploy.sh, containers, ROS topics on the robot, maps, errors like "empty group name" or "denied" on image pull. Use when the user reports a problem on a robot, pastes robot logs, or asks how to deploy or configure one.
---

# Robot operations

Reference: `docs/operations.md` in cmexa_install.

## Rules

- Reading is fine when the user asked you to look at a robot. Anything that
  changes it (deploy, restart, `docker pull`, editing robot.yaml, writing
  files) needs the user's explicit OK for that robot, every time: someone may
  be using it, and it can move.
- Robot addresses and SSH host names are not in this repo; ask the user.
- Don't put IPs, passwords or hostnames into the repo or PRs.

## Diagnose from the robot

```bash
cd <cmexa_install checkout on the robot>
git log --oneline -1; cat robot.yaml; cat .compose.env
docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}'
docker logs --tail 200 <robot>-hardware
docker exec <robot>-hardware bash -c 'ros2 topic list; ros2 node list'
```

Compare what runs with what was intended: image tags of all containers from
the **same** release (mixed versions break wheel topics), `ROS_DOMAIN_ID`
unique per robot, `INPUT_GID` set.

## Deploy

```bash
git pull
bash deploy.sh --version jazzy-X.Y.Z --webapp-version jazzy-A.B.C
```

Afterwards check `docker ps`, wheel feedback
(`ros2 topic echo --once /cmexa_base/<wheel>/feedback`) and the LiDAR rate,
and ask the user to test driving.
