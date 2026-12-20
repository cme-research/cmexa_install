#!/bin/sh
# Start brickd with the listen address from BRICKD_LISTEN_ADDRESS.
#
# brickd has no authentication enabled, so anyone who reaches TCP 4223 can
# drive the wheels directly. It therefore listens on 127.0.0.1 only (the
# hardware container reaches it via host networking). deploy.sh sets
# BRICKD_LISTEN_ADDRESS=0.0.0.0 only while robot.yaml has
# hardware.brickd_lan: true (Brick Viewer from a laptop during service work).
set -eu

addr="${BRICKD_LISTEN_ADDRESS:-127.0.0.1}"
case "$addr" in
  127.0.0.1|0.0.0.0) ;;
  *) echo "brickd_entrypoint: BRICKD_LISTEN_ADDRESS must be 127.0.0.1 or 0.0.0.0, got '$addr'" >&2
     exit 1 ;;
esac

# The mesh gateway (WIFI Extension 2.0 mesh) is not used; keep it closed.
sed -e "s/^listen\.address *=.*/listen.address = ${addr}/" \
    -e "s/^listen\.mesh_gateway_port *=.*/listen.mesh_gateway_port = 0/" \
    /etc/brickd.conf > /tmp/brickd.conf
echo "brickd_entrypoint: listening on ${addr}:4223"
exec /usr/bin/brickd --config-file /tmp/brickd.conf "$@"
