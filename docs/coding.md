# Coding conventions and standards

## Which language

| C++ (rclcpp) | Python (rclpy) |
|---|---|
| Control: ros2_control hardware interfaces and controllers, motor/stepper drivers, anything inside a control loop | Orchestration and management: map_manager, state reporting, mode switching |
| Vision and other large data: images, point clouds, scan processing and fusion | Bridges and integration: MQTT, web, files, external services |
| Anything time-critical: fixed rate with a deadline, low latency, high frequency (roughly > 20 Hz in the data path) | Launch files (always Python), tools, scripts, tests, the webapp |

When unsure, ask: does a late or jittery result make the robot behave
wrongly? Then C++. Otherwise Python, which is quicker to write and change. A
Python node that turns out to be too slow is moved to C++ once there is a
measurement showing it, not before.

Existing code follows this split: cmexa_base, stepper driver, LiDAR driver,
laser merger, joy2twist and sm_robot are C++; mqtt_bridge and map_manager are
Python. Keep it that way.

How to write each: skills `ros2-cpp` and `ros2-python` in `.claude/skills/`.

## Our rules on top of the ROS 2 standards

- ROS 2 Jazzy: C++17, Python 3.12, Ubuntu 24.04, amd64 + arm64 (REP 2000).
- Style as in the official ROS 2 code style guide; Python lines ≤ 99
  characters (`ament_flake8` enforces 99), C++ ≤ 100.
- New C++ packages: `-Wall -Wextra -Wpedantic`, `ament_lint_auto` with
  `ament_lint_common` in the test dependencies. CI currently skips the ament
  linters (`-LE linter`), so run them locally:
  `colcon test --packages-select <pkg>` (without the filter).
- Python: type hints on public functions, docstrings (pep257).
- Units SI (REP 103), frames `map → odom → base_link` (REP 105), sensor
  topics with SensorDataQoS, maps transient-local (REP 2003).
- Package names lowercase with underscores, prefixed `cmeresearch_` for our
  own packages (REP 144); `package.xml` format 3 (REP 149).
- License: `GPL-3.0-only` for all our own repos, as SPDX identifier in
  `package.xml` and `SPDX-License-Identifier: GPL-3.0-only` in new files.
  Forks (mqtt_bridge, joy2twist, ldlidar_stl_ros2, dual_laser_merger) keep
  their upstream license. Code copied from other projects keeps its header;
  add its license text (e.g. `LICENSE-Apache-2.0`) and list the license in
  `package.xml` too (see cmexa_base, cmeresearch_description).
- Every parameter declared with a default and a description; robot-specific
  values in `cmeresearch_bringup/config/<robot>/`, never hard-coded.
- Topic names: absolute only where they are shared contracts (`/odom`,
  `/scan`); node-private things under `~/`. Renaming a shared topic means
  changing all repos at once (see development.md).
- Tests: gtest for C++, pytest for Python, `launch_testing` for node-level
  behaviour. Pure logic in plain functions/classes without ROS, so it can be
  tested without spinning nodes.

## Standards (official)

- [ROS 2 code style and language versions (Jazzy)](https://docs.ros.org/en/jazzy/The-ROS2-Project/Contributing/Code-Style-Language-Versions.html)
- [ROS 2 developer guide](https://docs.ros.org/en/jazzy/The-ROS2-Project/Contributing/Developer-Guide.html),
  [quality guide](https://docs.ros.org/en/jazzy/The-ROS2-Project/Contributing/Quality-Guide.html)
- [ament_lint_common (which linters)](https://github.com/ament/ament_lint/blob/jazzy/ament_lint_common/doc/index.rst)
- REPs: [103 units and coordinates](https://reps.openrobotics.org/rep-0103/),
  [105 frames for mobile platforms](https://reps.openrobotics.org/rep-0105/),
  [117 special range values](https://reps.openrobotics.org/rep-0117/),
  [144 package naming](https://reps.openrobotics.org/rep-0144/),
  [149 package.xml format 3](https://reps.openrobotics.org/rep-0149/),
  [2000 Jazzy platforms](https://reps.openrobotics.org/rep-2000/),
  [2003 sensor and map QoS](https://reps.openrobotics.org/rep-2003/),
  [2004 package quality](https://reps.openrobotics.org/rep-2004/)
- [Topic and service names](https://design.ros2.org/articles/topic_and_service_names.html),
  [node lifecycle](https://design.ros2.org/articles/node_lifecycle.html),
  [real-time background](https://design.ros2.org/articles/realtime_background.html)
- Jazzy docs: [executors](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Executors.html),
  [callback groups](https://docs.ros.org/en/jazzy/How-To-Guides/Using-callback-groups.html),
  [QoS](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html),
  [composition](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Composition.html),
  [parameters](https://docs.ros.org/en/jazzy/Concepts/Basic/About-Parameters.html),
  [launch for large projects](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Launch/Using-ROS2-Launch-For-Large-Projects.html),
  [testing](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Testing/Testing-Main.html),
  [real-time programming](https://docs.ros.org/en/jazzy/Tutorials/Demos/Real-Time-Programming.html),
  [Jazzy release notes (API changes)](https://docs.ros.org/en/jazzy/Releases/Release-Jazzy-Jalisco.html)
- ros2_control: [writing a hardware component](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/writing_new_hardware_component.html),
  [writing a controller](https://control.ros.org/jazzy/doc/ros2_controllers/doc/writing_new_controller.html),
  [realtime_tools](https://control.ros.org/jazzy/doc/realtime_tools/doc/index.html)

## Community guides worth reading

- [ROS 2 Cookbook](https://github.com/mikeferguson/ros2_cookbook): short rclcpp/rclpy snippets for everyday tasks
- [Autoware coding guidelines](https://docs.autoware.org/main/contributing/coding-guidelines/): ROS node design, parameters, topic namespaces, launch files, logging
- [generate_parameter_library](https://github.com/PickNikRobotics/generate_parameter_library): typed, validated parameters from YAML (C++ and Python), used across ros2_control
- [Nav2 plugin tutorials](https://docs.nav2.org/jazzy/tutorials/plugin_tutorials/)
- [ROS real-time working group](https://ros-realtime.github.io/), [examples](https://github.com/ros-realtime/ros2-realtime-examples)

## Existing AI skills for ROS 2 (checked 2026-12)

- [dbwls99706/ros2-engineering-skills](https://github.com/dbwls99706/ros2-engineering-skills)
  (Apache-2.0, maintained, tested on Jazzy): the most thorough; 27 reference
  files (executors, lifecycle, launch, hardware interfaces, real-time,
  testing). Good to read. Its RealtimePublisher example uses the older
  lock/unlock pattern (Jazzy: `try_publish`). Its hooks run code: don't
  install the plugin unreviewed.
- [arpitg1304/robotics-agent-skills](https://github.com/arpitg1304/robotics-agent-skills)
  (Apache-2.0): broad overview, but partly outdated (Humble paths,
  `ROS_LOCALHOST_ONLY`, which is deprecated). Inspiration only.
- [wimblerobotics/ros2-copilot-skills](https://github.com/wimblerobotics/ros2-copilot-skills):
  many Nav2/SLAM tuning notes, young and unreviewed.

Our own skills reference the official sources above rather than copying these.
