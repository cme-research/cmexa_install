# Sourced inside the nav container by run.sh. Helpers for scenarios.
# Env: ROBOT (cmexaiii|cmexa|cmexamini). Logs go to /out.
set -u
export ROS_DOMAIN_ID=78 CYCLONEDDS_URI=file:///sim/dds.xml
SIM=/sim
SCAN=/scan_combined; [ "$ROBOT" = cmexamini ] && SCAN=/scan

# Copy a bringup checkout mounted at /bringup over the installed package.
if [ -d /bringup ]; then
  share=$(ros2 pkg prefix --share cmeresearch_bringup)
  cp -rL /bringup/launch /bringup/config "$share/"
  lib="$share/../../lib/cmeresearch_bringup"
  for f in /bringup/scripts/*.py; do [ -f "$lib/$(basename "$f")" ] && cp "$f" "$lib/"; done
  echo "using bringup from /bringup"
fi

# start_nav mapping|localization [NAV_MAP]: launch the nav stack in the background
start_nav() {
  export NAV_MAP=${2:-}
  ros2 launch cmeresearch_bringup "${ROBOT}_nav_$1.launch.py" > "/out/nav-$1-$$.log" 2>&1 &
  NAV_PID=$!
  sleep 12
}

# stop_nav: stop the nav stack completely (SIGINT is not enough in a container)
stop_nav() {
  kill -TERM "$NAV_PID" 2>/dev/null; sleep 4
  for p in map_manager.py slam_toolbox component_container rosbridge; do pkill -KILL -f "$p"; done
  sleep 14
}

# start_robot: fake robot + /robot_pose. The first call needs the nav stack
# running, to learn whether /cmd_vel is stamped.
CMD_TYPE=
start_robot() {
  if [ -z "$CMD_TYPE" ]; then
    CMD_TYPE=u; ros2 topic type /cmd_vel 2>/dev/null | grep -q Stamped && CMD_TYPE=s
  fi
  python3 $SIM/fake_robot.py "$SCAN" $CMD_TYPE >> /out/robot.log 2>&1 &
  python3 $SIM/robot_pose.py >> /out/robot.log 2>&1 &
  sleep 20
}

# reset_robot: put the fake robot back at the origin, where every map starts.
# Do it while nav is stopped: odometry jumps, which SLAM cannot follow.
reset_robot() {
  pkill -f fake_robot.py; pkill -f robot_pose.py; sleep 2
  start_robot
}

drive()      { python3 $SIM/drive.py; sleep 3; }
pose_error() { python3 $SIM/pose_error.py "$@"; }
nav_goal()   { python3 $SIM/nav_goal.py "$@"; }

# map_cmd '<json>': send a map_manager command; map_status: print its status once
map_cmd()    { ros2 topic pub -w 1 -t 1 /map_manager/command std_msgs/msg/String "{data: '$1'}" > /dev/null; }
map_status() { timeout 8 ros2 topic echo --once /map_manager/status --field data --full-length | head -1; }
