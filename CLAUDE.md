# CLAUDE.md — cmexa_install

Deploy and release repo of the CME Research AMRs (CMEXA III mecanum, CMEXA Mini
diff drive). It pins every ROS repo by SHA, builds the robot images and deploys
them. Start here for any work on the ROS stack, not only on this repo.

## Read first

| Topic | File |
|---|---|
| Repos, containers, topics, how a command reaches the wheels | [docs/architecture.md](docs/architecture.md) |
| Workspace setup, building, tests per repo, CI conventions | [docs/development.md](docs/development.md) |
| C++ vs Python, coding rules, ROS 2 standards (REPs, style guide) | [docs/coding.md](docs/coding.md) |
| Branches, PRs, auto-merge, promotion, releases | [docs/release.md](docs/release.md) |
| robot.yaml, deploy, maps, troubleshooting on a robot | [docs/operations.md](docs/operations.md) |
| Testing launch/config changes without a robot | [docs/testing-without-hardware.md](docs/testing-without-hardware.md) |
| Web config page design | [docs/web-robot-config.md](docs/web-robot-config.md) |

Skills for these workflows are in `.claude/skills/`.

## Rules that are easy to break

- Work on `jazzy_dev`; `jazzy` only changes through promotion PRs. Never push
  to either directly (rulesets block it anyway).
- A robot only gets a change once its repo is on `jazzy`, the SHA is bumped in
  `docker/*.repos` here, and cmexa_install is released. Merging a ROS repo
  alone changes nothing on a robot.
- Changes that must land together (e.g. a topic renamed in one repo and used
  in another) need **one** combined bump PR here. The hourly bump job opens one
  PR per repo; close those instead of merging them one by one.
- Control, vision and time-critical code in C++, everything else in Python
  (docs/coding.md; skills `ros2-cpp`, `ros2-python`).
- Do not promote or release without the user's explicit request.
- This repo is public: no IP addresses, passwords or SSH details in it.
- The webapp gets no Docker access, not even read-only. Anything it needs from
  Docker is a fixed action in `control/cmexa_control.py` (docs/architecture.md,
  "Webapp ↔ Docker").
- Test changes to launch files or configs in the released images before
  proposing them (see testing-without-hardware). Unit tests alone missed real
  bugs here more than once.

## This repo

```bash
python3 scripts/test_render_config.py          # config compiler tests (run in CI)
python3 control/test_cmexa_control.py          # cmexa-control tests (run in CI)
bash -n deploy.sh
docker run --rm -v "$PWD/docker/smoke_test.sh:/smoke_test.sh:ro" \
  ghcr.io/cme-research/cmexa_hardware:<tag> bash /smoke_test.sh hardware
```

`robot.yaml` is the only config a robot host authors; `scripts/render_config.py`
compiles it into `.compose.env` and the mosquitto `bridge.conf`. `deploy.sh` and
the webapp's Apply button both use it, so put any new derivation logic there.
