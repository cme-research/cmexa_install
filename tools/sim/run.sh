#!/bin/bash
# Run a nav scenario against a released nav image with a simulated robot.
#
#   tools/sim/run.sh [--image IMG] [--bringup DIR] <cmexaiii|cmexa|cmexamini> <scenario.sh>
#
# --bringup DIR  a cmeresearch_bringup checkout; its launch/, config/ and node
#                scripts replace the ones in the image (test before release)
# The scenario is sourced after lib.sh, see scenarios/. Logs and saved maps
# (scenario.log, nav-*.log, robot.log) land in a new folder under ${SIM_OUT:-/tmp}. No network: nothing reaches robots.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
IMAGE=ghcr.io/cme-research/cmexa_nav:jazzy-latest
BRINGUP=()
while [[ $# -gt 2 ]]; do
  case $1 in
    --image) IMAGE=$2; shift 2 ;;
    --bringup) BRINGUP=(-v "$(cd "$2" && pwd):/bringup:ro"); shift 2 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[[ $# -eq 2 ]] || { sed -n 2,10p "$0"; exit 2; }
ROBOT=$1; SCENARIO=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
OUT=$(mktemp -d "${SIM_OUT:-/tmp}/sim.XXXX"); mkdir -p "$OUT/maps"
echo "output: $OUT"
docker run --rm --network none \
  -v "$HERE:/sim:ro" -v "$SCENARIO:/scenario.sh:ro" "${BRINGUP[@]}" \
  -v "$OUT:/out" -v "$OUT/maps:/maps" -e ROBOT="$ROBOT" \
  "$IMAGE" bash -c '. /sim/lib.sh; . /scenario.sh' 2>&1 \
  | grep --line-buffered -v ddsi_udp | tee "$OUT/scenario.log"
