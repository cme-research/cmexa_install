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
#
# SUBNET: multicast stays off; the peers are localhost plus robot.yaml
# ros.dds_peers (ROS_DDS_PEERS, comma-separated, from .compose.env). The config
# is generated from /cyclonedds.xml on every start. Also sourced from
# ~/.bashrc (docker exec), so no exit and no leftover variables.
_cmexa_subnet_dds_config() {
  local template="${CYCLONEDDS_SUBNET_TEMPLATE:-/cyclonedds.xml}"
  local out="${CYCLONEDDS_SUBNET_CONFIG:-/tmp/cyclonedds_subnet.xml}"
  local peers="" peer tmp
  local -a entries
  IFS=', ' read -r -a entries <<< "${ROS_DDS_PEERS:-}"
  for peer in "${entries[@]}"; do
    [ -n "$peer" ] || continue
    # Same characters render_config allows (host name or IPv4); anything else
    # must not reach the XML.
    if [[ "$peer" =~ ^[A-Za-z0-9]([A-Za-z0-9.-]{0,252})$ ]]; then
      peers+="        <Peer address=\"${peer}\"/>"$'\n'
    else
      echo "ros_entrypoint: ignoring invalid DDS peer '${peer}'" >&2
    fi
  done
  tmp=$(mktemp "${out}.XXXXXX") || return 1
  chmod 644 "$tmp"
  if PEERS="$peers" awk '
      index($0, "<!-- ROS_DDS_PEERS -->") { printf "%s", ENVIRON["PEERS"]; next }
      { print }' "$template" > "$tmp" && mv -f "$tmp" "$out"; then
    echo "$out"
  else
    rm -f "$tmp"
    return 1
  fi
}

case "${DISCOVERY_RANGE}" in
  SUBNET)
    export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET
    if [ -z "${CYCLONEDDS_URI:-}" ]; then
      if _cmexa_subnet_dds_file=$(_cmexa_subnet_dds_config); then
        export CYCLONEDDS_URI="file://${_cmexa_subnet_dds_file}"
      else
        echo "ros_entrypoint: could not write the SUBNET DDS config;" \
             "using /cyclonedds.xml (localhost peer only)." >&2
        export CYCLONEDDS_URI="file:///cyclonedds.xml"
      fi
      unset _cmexa_subnet_dds_file
    fi ;;
  LOCALHOST)
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///cyclonedds_localhost.xml}" ;;
  *)
    echo "ros_entrypoint: ROS_AUTOMATIC_DISCOVERY_RANGE='${DISCOVERY_RANGE}'" \
         "is not LOCALHOST or SUBNET; using LOCALHOST." >&2
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///cyclonedds_localhost.xml}" ;;
esac
unset -f _cmexa_subnet_dds_config

exec "$@"
