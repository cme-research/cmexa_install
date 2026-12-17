---
name: ros2-python
description: Write or change ROS 2 Jazzy Python (rclpy) code in the CME Research repos — management and orchestration nodes, bridges (MQTT, web), launch files, tools and tests. Use whenever Python ROS code or a launch file is written or reviewed, or a new ament_python package is created. Time-critical, control and vision code belongs in C++ (ros2-cpp skill).
---

# ROS 2 Python (rclpy, Jazzy)

Python is for everything that is not control, vision or time-critical (then:
`ros2-cpp`). Our rules: `docs/coding.md`.
Style reference: [ROS 2 code style, Python](https://docs.ros.org/en/jazzy/The-ROS2-Project/Contributing/Code-Style-Language-Versions.html):
PEP 8, lines ≤ 99, single quotes, pep257 docstrings. We add type hints.

## Package

- Pure Python: `ament_python` with `<pkg>/`, `resource/<pkg>`, `test/`,
  `setup.py`, `setup.cfg` (`script_dir=$base/lib/<pkg>` for develop and
  install), executables as `console_scripts` entry points, launch and config
  installed via `data_files` with `glob`
  ([launch system](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Launch/Launch-system.html)).
  `mqtt_bridge` is a working example.
- A Python node inside a C++ package (like `map_manager` in bringup):
  `install(PROGRAMS scripts/x.py DESTINATION lib/${PROJECT_NAME})`.
- `package.xml` format 3 with every imported ROS package as `exec_depend`
  (rosdep keys for pip packages; check with `rosdep check`).

## Node design

- Logic that can be tested without ROS goes into module-level functions or
  plain classes (see `map_manager.py`: `valid_name`, `grid_to_pgm`, …); the
  Node class wires topics, parameters and timers.
- Parameters: `declare_parameter(name, default, ParameterDescriptor(description=...))`;
  validate changes in `add_on_set_parameters_callback`.
- Never `time.sleep()` or a synchronous `client.call()` in a callback: it
  blocks the executor (and deadlocks with the default callback group). Use
  timers, `call_async` with a done-callback, or a `MultiThreadedExecutor`
  with a separate callback group
  ([callback groups](https://docs.ros.org/en/jazzy/How-To-Guides/Using-callback-groups.html)).
- Long work (file I/O, network) in a thread or in steps driven by a timer;
  callbacks return quickly.
- QoS per [REP 2003](https://reps.openrobotics.org/rep-2003/):
  `qos_profile_sensor_data` for sensor input, transient-local for latched
  state/maps.
- Log with `self.get_logger()`, never `print`.
- Shut down cleanly: catch `KeyboardInterrupt`/`ExternalShutdownException`
  in `main`, `destroy_node()`, `rclpy.try_shutdown()`.
- JSON over `std_msgs/String` only for webapp/MQTT interfaces; ROS-internal
  interfaces get proper messages in `cmeresearch_msgs`.

## Launch files

- Python launch files, one per robot (`<robot>_<purpose>.launch.py`); shared
  parts as included launch files, values in `config/<robot>/*.yaml`
  ([large projects](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Launch/Using-ROS2-Launch-For-Large-Projects.html)).
- Arguments with `DeclareLaunchArgument` + description; parameter overrides
  via `RewrittenYaml` rather than copied YAML.
- Every launch file is checked by bringup's `test_bringup_config.py`; keep it
  loadable without hardware.

## Tests and checks

- pytest for the plain logic, `launch_testing` for node behaviour
  ([testing](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Testing/Python.html)).
- `python3 -m pytest -q test` for quick runs; `colcon test --packages-select <pkg>`
  includes `ament_flake8`/`ament_pep257`/`ament_copyright`.
- Nav/launch changes: run `tools/sim` (skill `test-without-hardware`).
