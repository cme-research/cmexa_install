---
name: ros2-cpp
description: Write or change ROS 2 Jazzy C++ (rclcpp) code in the CME Research repos — ros2_control hardware interfaces and controllers, drivers, control loops, vision and point-cloud processing, anything time-critical. Use whenever C++ ROS code is written, reviewed or a new C++ node/package is created, and when deciding whether something should be C++ or Python.
---

# ROS 2 C++ (rclcpp, Jazzy)

C++ is for control, vision and anything time-critical; everything else is
Python (`ros2-python` skill). The split and our rules: `docs/coding.md`.
Style reference: [ROS 2 code style](https://docs.ros.org/en/jazzy/The-ROS2-Project/Contributing/Code-Style-Language-Versions.html).

## Package

- `include/<pkg>/*.hpp`, `src/*.cpp`, `test/`, `launch/`, `config/`;
  `package.xml` format 3 ([REP 149](https://reps.openrobotics.org/rep-0149/)).
- CMake: C++17, `add_compile_options(-Wall -Wextra -Wpedantic)`, dependencies
  in alphabetical order, `ament_lint_auto` + `ament_lint_common` as test deps.
- Nodes as **components** (`rclcpp_components_register_node`) so they can be
  composed into one process with intra-process communication; add a thin
  executable only if needed.
- ros2_control parts are pluginlib plugins (`PLUGINLIB_EXPORT_CLASS` +
  `pluginlib_export_plugin_description_file`), see
  [hardware component](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/writing_new_hardware_component.html)
  and [controller](https://control.ros.org/jazzy/doc/ros2_controllers/doc/writing_new_controller.html).

## Node design

- Keep the algorithm in a plain class without ROS (testable with gtest);
  the node only converts messages and parameters.
- Parameters: `declare_parameter` with default and `ParameterDescriptor`
  (description, range), validate in `add_on_set_parameters_callback`; for
  many parameters use [generate_parameter_library](https://github.com/PickNikRobotics/generate_parameter_library).
- Use timers (`create_wall_timer`), not `rclcpp::Rate` loops or sleeps in
  callbacks. Never call a service/action synchronously inside a callback;
  use `async_send_request` and a separate callback group
  ([callback groups](https://docs.ros.org/en/jazzy/How-To-Guides/Using-callback-groups.html)).
- Jazzy API: subscription callbacks take `ConstSharedPtr` or `UniquePtr`
  (plain `shared_ptr<Msg>` was removed), `rclcpp/event_handler.hpp`, tf2
  headers `.hpp`.
- QoS: `rclcpp::SensorDataQoS()` for sensors, transient-local reliable for
  maps and latched state ([REP 2003](https://reps.openrobotics.org/rep-2003/)).
- Units SI and frames per [REP 103](https://reps.openrobotics.org/rep-0103/) /
  [REP 105](https://reps.openrobotics.org/rep-0105/).
- Logging with `RCLCPP_*` (use `_THROTTLE` in loops), never `std::cout`.
- Lifecycle nodes for anything that owns hardware: configure (open, allocate),
  activate (start), deactivate, cleanup.

## Time-critical code

In the real-time path (ros2_control `read`/`write`/`update`, control loop
callbacks) — see [real-time background](https://design.ros2.org/articles/realtime_background.html):

- No allocation: preallocate in `on_init`/`on_configure` (reserve vectors,
  fixed-size messages). No `std::string` building, no exceptions thrown.
- No blocking: no mutex that a non-RT thread holds long, no I/O, no logging
  without throttle, no plain `publish`.
- Exchange data with [realtime_tools](https://control.ros.org/jazzy/doc/realtime_tools/doc/index.html):
  `RealtimePublisher::try_publish(msg)` (not the deprecated `tryPublish`),
  `RealtimeBuffer` (`writeFromNonRT`/`readFromRT`) or `RealtimeThreadSafeBox`.
- Separate callback group + executor thread for RT work; SCHED_FIFO, memory
  lock and CPU affinity via `realtime_tools/realtime_helpers.hpp` where the
  host allows it (the robots run in Docker: needs `--cap-add SYS_NICE` /
  ulimits, check compose before relying on it).
- Hardware I/O that can block (TinkerForge, serial) runs in its own thread and
  hands results over through a realtime buffer.

## Large data (vision, point clouds)

- Components in one container with `use_intra_process_comms(true)`; publish
  `std::unique_ptr<Msg>` to get zero-copy.
- Don't copy images in callbacks; reuse buffers. Measure with `ros2 topic hz`
  / `ros2 topic delay` on the Raspberry Pi, not only on a PC.

## Tests and checks

- gtest for the plain classes (`ament_add_gtest`), `launch_testing` for node
  behaviour, ros2_control plugins: load test with `controller_manager`.
- `colcon build --packages-select <pkg> && colcon test --packages-select <pkg>`
  (with linters), then `colcon test-result --verbose`.
- Format with `ament_uncrustify --reformat <files>`; `ament_cpplint`,
  `ament_cppcheck` must be clean on new code.
- Build for arm64 too before calling it done (the image CI does it; locally
  `bash build.sh --hardware --platform linux/arm64`).
