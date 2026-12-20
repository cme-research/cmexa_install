# Development

## Workspace

```bash
mkdir -p ~/git/ros2_ws/src && cd ~/git/ros2_ws/src
git clone git@github.com:cme-research/cmexa_install.git
bash cmexa_install/clone_repos.sh          # vcs import of cmexa_robot.repos
cd ~/git/ros2_ws && rosdep update && rosdep install --from-paths src -y --ignore-src
colcon build && source install/setup.bash
```

`clone_repos.sh` checks out branches, not the SHAs a release uses. To see what
a robot actually runs, read `docker/hardware.repos` / `docker/nav.repos` on the
release tag.

If `colcon build` fails with `No module named 'catkin_pkg'`, another Python is
first on `PATH`: `export PATH=/usr/bin:$PATH` and build with
`--cmake-args -DPython3_EXECUTABLE=/usr/bin/python3`.

## Where to make a change

| Change | Repo / file |
|---|---|
| Launch, parameters, Nav2/SLAM config, MQTT topic mapping | `cmeresearch_bringup` `launch/`, `config/<robot>/` |
| Robot geometry, joints, ros2_control block | `cmeresearch_description` `urdf/` |
| Wheel command/feedback handling, odometry inputs | `cmexa_base` |
| Stepper bricklet behaviour, fault handling | `cmeresearch_stepper_driver` |
| Robot states (idle, mission, e-stop), pose/nav status for the webapp | `cmeresearch_robot_state` |
| Dashboard pages, MQTT client, config page | `cmeresearch_amr_webcontrol` |
| Which repo versions a robot gets, compose, deploy, robot.yaml schema | `cmexa_install` |

New behaviour usually touches bringup **and** another repo. Plan the order:
the robot only sees it after both are on `jazzy` and bumped together here.

## Tests per repo

Every ROS repo runs on push/PR (`build.yml`): `action-ros-ci` builds the
package in `ros:jazzy` and runs its tests with ament linters excluded
(`ctest -LE linter`, `pytest -m "not linter"`). Run the same locally:

```bash
colcon build --packages-select <pkg>
colcon test --packages-select <pkg> --ctest-args -LE linter --pytest-args -m "not linter"
colcon test-result --verbose
```

Quicker for the pure-Python tests in bringup (configs, launch files, map_manager):

```bash
cd cmeresearch_bringup && python3 -m pytest -q test
```

| Repo | Main tests |
|---|---|
| cmeresearch_bringup | `test/test_bringup_config.py` (launch files load, configs consistent, mqtt `n_bridges`), `test/test_map_manager.py` |
| cmeresearch_description | `test/test_urdf.py` (xacro expands, joints, ros2_control names) |
| cmexa_base | `test/test_cmexa_base_system.cpp` |
| cmeresearch_stepper_driver | gtest math/driver + launch tests with the node in simulation mode |
| cmeresearch_robot_state | state transitions, driver faults, telemetry nodes |
| cmeresearch_msgs | `test/interface_hashes.yaml`: a changed message must update the hash on purpose |
| mqtt_bridge | bridge and config tests |
| cmeresearch_amr_webcontrol | `python manage.py test` (Django), own CI and docker build |
| cmexa_install | `scripts/test_render_config.py`, `control/test_cmexa_control.py`; PR CI builds the images and runs `docker/smoke_test.sh` |

Tests that expect a known bug are marked `xfail`; don't "fix" them by deleting
the marker without fixing the bug.

The cmexa_install PR CI (`pr-test.yml`) builds the **whole** set of pinned
repos and both images. That is where cross-repo breakage shows: launch files
referencing executables that are not in the image, topic names that differ
between description and bringup (`smoke_test.sh` checks wheel topics), etc.

## Testing against the real stack

Unit tests do not start Nav2 or slam_toolbox. For anything in launch files or
nav/SLAM configs, run it in the released image with a simulated robot:
[testing-without-hardware.md](testing-without-hardware.md).

For hardware-side changes, the smoke test runs in a locally built image:

```bash
bash build.sh --hardware        # or --nav
docker run --rm -v "$PWD/docker/smoke_test.sh:/smoke_test.sh:ro" \
  cmeresearch/cmexaiii-hardware:test bash /smoke_test.sh hardware
```

`build.sh` clones the SHAs in `docker/*.repos`. To test an unmerged branch,
point the repo's entry in that file at the branch's commit in a local
(uncommitted) change.

## Conventions

- Conventional commits (`feat(scope): …`, `fix: …`, `docs: …`); release-please
  builds the changelog from them in cmexa_install and the webapp.
- One topic per PR. Small PRs merge themselves when CI is green.
- Language and coding rules: [coding.md](coding.md). Control, vision and
  time-critical code in C++, everything else in Python.
- Topic and parameter names used across repos are contracts: change them in
  all repos at once, and add a test that fails on the old name.
- Robot-specific values live in `config/<robot>/`, not in code. Both robots
  should get every feature unless the hardware rules it out (the Mini cannot
  strafe).
