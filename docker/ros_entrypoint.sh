#!/bin/bash

# Read before sourcing ROS: its setup sets ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET
# when the variable is unset, which would defeat the LOCALHOST default below.
DISCOVERY_RANGE="${ROS_AUTOMATIC_DISCOVERY_RANGE:-LOCALHOST}"

source "/robot/ros2_ws/install/setup.bash"

#/usr/bin/brickd &

# Robot identity + DDS domain are overridable from the environment (set by
# docker-compose per robot). Defaults preserve the production mecanum cmexaiii.
# Without the ${VAR:-default} form these exports would clobber the compose env
# and every robot would come up as cmexaiii on domain 12.
export ROBOT="${ROBOT:-cmexaiii}"
export ROBOT_ENV="${ROBOT_ENV:-house}"
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-12}"
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# DDS stays on this host unless robot.yaml ros.discovery_range is SUBNET
# (service work: RViz / ros2 CLI from a laptop). The rmw alone does not bind
# LOCALHOST to loopback with CycloneDDS, so the config file restricts the
# interface too. A CYCLONEDDS_URI from the environment (e.g. tools/sim) wins.
case "${DISCOVERY_RANGE}" in
  SUBNET)
    export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET
    export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///cyclonedds.xml}" ;;
  LOCALHOST)
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///cyclonedds_localhost.xml}" ;;
  *)
    echo "ros_entrypoint: ROS_AUTOMATIC_DISCOVERY_RANGE='${DISCOVERY_RANGE}'" \
         "is not LOCALHOST or SUBNET; using LOCALHOST." >&2
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///cyclonedds_localhost.xml}" ;;
esac

exec "$@"
