#!/bin/bash
# Deploy a robot stack from GHCR.
#
# robot.yaml is the single source of truth for this host (identity, DDS domain,
# image versions, nav mode). This script compiles it via scripts/render_config.py
# into the generated compose env-file (.compose.env) and the mosquitto bridge
# config, then brings the stack up. CLI flags below edit robot.yaml in place.
#
# Robot images (cmexa_hardware, cmexa_nav) and webapp (cmeresearch_amr_webcontrol)
# share the same '<distro>-<semver>' tag scheme on GHCR. By default --version
# applies to both; pass --webapp-version to pin the webapp separately.
#
# Usage:
#   bash deploy.sh --version jazzy-0.1.0                          # pin both
#   bash deploy.sh --version jazzy-0.1.0 --webapp-version jazzy-0.1.0
#   bash deploy.sh --version jazzy-latest                         # rolling stable
#   bash deploy.sh --reset-web-password                           # new web login password
#
# Accepted version formats: <distro>-<tag> where <tag> is
#   - latest                       (rolling, stable releases only)
#   - <major>                      e.g. jazzy-1
#   - <major>.<minor>              e.g. jazzy-1.4
#   - <major>.<minor>.<patch>      e.g. jazzy-1.4.0
#   - <major>.<minor>.<patch>-<id> e.g. jazzy-1.4.0-rc1
#   - <40-char-commit-sha>         e.g. jazzy-abcd1234...

set -euo pipefail

CONFIG_FILE="robot.yaml"
ENV_FILE=".compose.env"
RENDER="scripts/render_config.py"

# Absolute host path of this deploy dir. The webapp mounts it at the SAME path
# (compose bind-mount path resolution) and uses it for the one-click Apply flow.
export DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Web login of the webapp. Generated on the first deploy (random, never a
# shared default), kept out of git (.gitignore), passed to the webapp with
# env_file in docker-compose.prod.yml. Never overwritten, except with
# --reset-web-password.
SECRETS_DIR="${DEPLOY_DIR}/secrets"
WEB_SECRET_FILE="${SECRETS_DIR}/webapp.env"
# Exists while the password in WEB_SECRET_FILE still has to be set in the
# webapp's database; removed once set_web_password succeeded.
WEB_SECRET_PENDING="${SECRETS_DIR}/.webapp-password-pending"
# The webapp's set_web_password creates this account if missing and also
# disables the old default password of every other account (the former
# shared 'robot' login on robots deployed before).
WEB_USER="admin"
WEB_CONTAINER="cmexa-webapp"   # container_name in docker-compose.prod.yml

# Regex: <lowercase-distro>-<latest|semver|sha40>
VERSION_REGEX='^[a-z]+-(latest|[0-9]+(\.[0-9]+){0,2}(-[0-9A-Za-z.-]+)?|[0-9a-f]{40})$'

usage() {
  cat <<EOF
Usage: bash deploy.sh [--version <distro>-<tag>] [--webapp-version <distro>-<tag>]
                      [--robot <name>] [--instance <name>] [--domain <id>] [--nav|--no-nav]
                      [--reset-web-password]

Config lives in robot.yaml (the single source of truth). The flags below edit it;
omitting a flag keeps whatever robot.yaml already has. On a fresh host robot.yaml
is seeded from robot.example.yaml (or migrated from a legacy .env).

This deploys mosquitto, webapp, brickd and hardware, plus the navigation
container if ros.nav_enabled is true in robot.yaml. --nav / --no-nav set it.
Once robot.yaml is complete, 'bash deploy.sh' without arguments is enough.

Identity (defaults preserve the production mecanum robot):
  --robot      robot type; selects launch/description/config + container names
  --instance   MQTT instance id -> cmeresearch/<instance>/... + bridge routing
  --domain     ROS_DOMAIN_ID; give robots on one subnet distinct domains

Web login:
  The first deploy generates a random password for the webapp login, stores
  it in secrets/webapp.env (mode 600, not in git) and prints it once.
  --reset-web-password   generate a new one, set it in the webapp, print it

Examples:
  bash deploy.sh --version jazzy-0.1.0                # cmexaiii hardware stack
  bash deploy.sh --version jazzy-0.1.0 --nav          # cmexaiii + nav
  bash deploy.sh --version jazzy-latest --robot cmexamini --instance cmexamini-001 --domain 13 --nav

Versions must match: ${VERSION_REGEX}
EOF
}

validate_version() {
  local label="$1"
  local value="$2"
  if [[ -z "$value" ]]; then
    echo "ERROR: ${label} is empty — pass --version <distro>-<semver> (robot.yaml has no image version yet)." >&2
    usage >&2
    exit 1
  fi
  if [[ "$value" == "latest" ]]; then
    echo "ERROR: ${label}='latest' is not allowed — use '<distro>-latest' (e.g. jazzy-latest) so the ROS distro is unambiguous." >&2
    exit 1
  fi
  if ! [[ "$value" =~ $VERSION_REGEX ]]; then
    echo "ERROR: ${label}='${value}' does not match the expected '<distro>-<tag>' format." >&2
    usage >&2
    exit 1
  fi
}

# Overrides collected from flags and applied to robot.yaml via render_config.
SETS=()
RESET_WEB_PASSWORD=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)         SETS+=(--set "images.robot_version=${2:-}");   shift 2 ;;
    --webapp-version)  SETS+=(--set "images.webapp_version=${2:-}");  shift 2 ;;
    --robot)           SETS+=(--set "identity.robot=${2:-}");         shift 2 ;;
    --instance)        SETS+=(--set "identity.instance=${2:-}");      shift 2 ;;
    --domain)          SETS+=(--set "ros.domain_id=${2:-}");          shift 2 ;;
    --nav)             SETS+=(--set "ros.nav_enabled=true");          shift ;;
    --no-nav)          SETS+=(--set "ros.nav_enabled=false");         shift ;;
    --reset-web-password) RESET_WEB_PASSWORD=true;                    shift ;;
    -h|--help)         usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 1 ;;
  esac
done

command -v python3 >/dev/null 2>&1 || {
  echo "ERROR: python3 is required (deploy uses scripts/render_config.py)." >&2
  exit 1
}

# 20 characters [A-Za-z0-9] from /dev/urandom (~119 bit). Reads a fixed block
# instead of cutting a pipe short, which would trip pipefail with SIGPIPE.
random_password() {
  local pw=""
  while [ "${#pw}" -lt 20 ]; do
    pw+=$(head -c 256 /dev/urandom | LC_ALL=C tr -dc 'A-Za-z0-9')
  done
  printf '%s' "${pw:0:20}"
}

# Create secrets/webapp.env if it is missing, or on --reset-web-password.
# An existing file is never touched otherwise.
WEB_PASSWORD_NEW=""
ensure_web_secret() {
  if [ -f "$WEB_SECRET_FILE" ] && ! $RESET_WEB_PASSWORD; then
    return 0
  fi
  local pw tmp
  pw=$(random_password)
  (
    umask 077
    mkdir -p "$SECRETS_DIR"
    chmod 700 "$SECRETS_DIR"
    tmp=$(mktemp "${SECRETS_DIR}/.webapp.env.XXXXXX")
    {
      echo "# Generated by deploy.sh: login of the webapp. Keep private, not in git."
      echo "# New password: bash deploy.sh --reset-web-password"
      echo "CONFIG_WEB_USER=${WEB_USER}"
      echo "CONFIG_WEB_PASSWORD=${pw}"
    } > "$tmp"
    chmod 600 "$tmp"
    mv -f "$tmp" "$WEB_SECRET_FILE"
    : > "$WEB_SECRET_PENDING"
  )
  WEB_PASSWORD_NEW="$pw"
}

# Print new credentials once, at the very end (also when the deploy fails
# later), so they don't scroll away.
print_web_password() {
  [ -n "$WEB_PASSWORD_NEW" ] || return 0
  echo ""
  echo "==> Web login (shown only this once; stored in ${WEB_SECRET_FILE}):"
  echo "      user:     ${WEB_USER}"
  echo "      password: ${WEB_PASSWORD_NEW}"
  echo "    Robots deployed before: the old shared login 'robot' and its default"
  echo "    password stop working once set_web_password ran; log in as '${WEB_USER}'."
  if [ -f "$WEB_SECRET_PENDING" ]; then
    echo "    Possibly not yet set in the webapp (see warning above); the next deploy retries."
  fi
}
trap print_web_password EXIT

# Set the password from secrets/webapp.env in the webapp's database. Robots
# deployed before still have the old default password there, and the webapp
# never changes an existing account by itself. Retries while the webapp starts
# (migrations). On failure the pending marker stays, so the next deploy retries.
apply_web_password() {
  [ -f "$WEB_SECRET_PENDING" ] || return 0
  echo "==> Setting the web login password in the webapp..."
  local _ out
  for _ in $(seq 1 30); do
    # Reads CONFIG_WEB_USER/CONFIG_WEB_PASSWORD from the container env
    # (env_file above; up -d recreated the webapp when the file changed).
    if out=$(docker exec "$WEB_CONTAINER" python3 manage.py set_web_password 2>&1); then
      echo "$out"
      rm -f "$WEB_SECRET_PENDING"
      return 0
    fi
    # An older webapp image: no point in waiting.
    if grep -q "Unknown command" <<<"$out"; then
      break
    fi
    sleep 2
  done
  echo "$out" | tail -n 5 >&2
  echo "WARNING: 'manage.py set_web_password' in the webapp failed (output above;" >&2
  echo "         an older webapp image does not have it). The new password is NOT" >&2
  echo "         active yet and the old login may still work. The next deploy tries" >&2
  echo "         again." >&2
}

# Ensure robot.yaml exists: migrate a legacy .env, else seed from setup.sh.
MIGRATE_ARGS=()
if [ ! -f "$CONFIG_FILE" ]; then
  if [ -f .env ]; then
    echo "==> No robot.yaml — migrating legacy .env into it..."
    MIGRATE_ARGS=(--migrate-env .env)
  else
    echo "==> No robot.yaml — seeding host config via setup.sh..."
    bash setup.sh
  fi
fi

# Compile robot.yaml -> env-file + bridge.conf (persisting flag edits/migration).
WRITE_ARGS=()
if [[ ${#SETS[@]} -gt 0 || ${#MIGRATE_ARGS[@]} -gt 0 ]]; then
  WRITE_ARGS=(--write)
fi
python3 "$RENDER" --config "$CONFIG_FILE" \
  "${MIGRATE_ARGS[@]}" "${SETS[@]}" "${WRITE_ARGS[@]}" \
  --emit-env "$ENV_FILE" --render-bridge

# Load the resolved values for this script's own logic (echo, nav cleanup).
# Parsed, not sourced: a value must never run as shell code. render_config
# writes KEY='value' with allow-listed characters only; anything else stops
# here. Exported so a stale variable in the caller's shell can't override the
# env-file in docker compose interpolation.
ENV_KEYS="ROBOT ROBOT_INSTANCE ROS_DOMAIN_ID ROS_AUTOMATIC_DISCOVERY_RANGE ROBOT_ENV
LAUNCH_FILE HARDWARE_LAUNCH_FILE NAV_MAP NAV_ENABLED ROBOT_VERSION WEBAPP_VERSION
INPUT_GID BRICKD_LISTEN_ADDRESS ROS_DDS_PEERS"
ENV_KEYS="${ENV_KEYS//$'\n'/ }"
load_env_file() {
  local line key value
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*) continue ;; esac
    if [[ "$line" =~ ^([A-Z][A-Z0-9_]*)=\'([A-Za-z0-9_.:/@+,-]*)\'$ ]]; then
      key="${BASH_REMATCH[1]}"
      value="${BASH_REMATCH[2]}"
      # Only the keys render_config writes (never PATH, DEPLOY_DIR, ...).
      case " ${ENV_KEYS} " in
        *" ${key} "*) ;;
        *) echo "ERROR: unexpected key ${key} in ${ENV_FILE}" >&2; exit 1 ;;
      esac
      printf -v "$key" '%s' "$value"
      export "${key?}"
    else
      echo "ERROR: unexpected line in ${ENV_FILE}: ${line}" >&2
      exit 1
    fi
  done < "$1"
}
load_env_file "$ENV_FILE"

validate_version "ROBOT_VERSION"  "${ROBOT_VERSION:-}"
validate_version "WEBAPP_VERSION" "${WEBAPP_VERSION:-}"

# Before the first docker compose call: the webapp's env_file must exist.
ensure_web_secret

# The webapp mounts only these from the deploy dir (not the whole dir, see
# docker-compose.prod.yml). A missing file would be created by Docker as a
# root-owned directory, so create them here. (Only if missing: an older
# webapp may have created the log as root, and touch would fail on it.)
[ -e config-audit.log ] || : > config-audit.log
mkdir -p webapp-data

COMPOSE_FILE="docker-compose.prod.yml"
USE_NAV=false
[ "${NAV_ENABLED:-false}" = true ] && USE_NAV=true

PROFILE_ARGS=()
if $USE_NAV; then
  PROFILE_ARGS+=("--profile" "nav")
  NAV_LABEL="enabled"
else
  NAV_LABEL="disabled"
fi

echo "==> Deploying ${ROBOT} stack (instance: ${ROBOT_INSTANCE}, domain: ${ROS_DOMAIN_ID}, robot: ${ROBOT_VERSION}, webapp: ${WEBAPP_VERSION}, nav: ${NAV_LABEL})"

# If nav is disabled, stop any previously running nav container so we don't
# leave a stale one behind from an earlier full deploy.
if ! $USE_NAV; then
  if docker ps -a --format '{{.Names}}' | grep -qx "${ROBOT}-nav"; then
    echo "==> Nav disabled: stopping leftover nav container..."
    docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" --profile nav stop nav 2>/dev/null || true
    docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" --profile nav rm -f nav 2>/dev/null || true
  fi
fi

# The webapp used to reach Docker through a socket proxy (POST allowed, i.e.
# root on this host for anyone who breaks into the webapp). cmexa-control
# replaces it; remove the old container, compose no longer knows it.
if docker ps -a --format '{{.Names}}' | grep -qx "cmexa-socket-proxy"; then
  echo "==> Removing the old Docker socket proxy (replaced by cmexa-control)..."
  docker rm -f cmexa-socket-proxy >/dev/null
fi

echo "==> Pulling images..."
# --ignore-buildable: cmexa-control is built from this checkout, not pulled.
docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" "${PROFILE_ARGS[@]}" pull --ignore-buildable

echo "==> Starting services..."
docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" "${PROFILE_ARGS[@]}" up -d

# Mosquitto's image tag is unpinned (eclipse-mosquitto:latest) and its config
# is bind-mounted from docker/mosquitto/bridge.conf. Neither bind-mount content
# changes nor unchanged image digests trigger `up -d` to recreate. Force a
# recreate so config edits actually reach the running container.
# The webapp too: it mounts robot.yaml as a single file, i.e. that file's
# inode. An editor that saves by rename (vim, sed -i) leaves the webapp on the
# old content until the container is recreated.
echo "==> Recreating mosquitto and the webapp to pick up bind-mounted file changes..."
docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" "${PROFILE_ARGS[@]}" up -d --force-recreate --no-deps mosquitto webapp

apply_web_password

echo ""
echo "==> Done. Running services:"
docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" "${PROFILE_ARGS[@]}" ps

# Repeated at the end so it does not scroll away: render_config leaves the
# bridge section out of bridge.conf when robot.yaml has no mqtt.remote_broker.
if ! grep -q '^connection ' docker/mosquitto/bridge.conf; then
  echo "" >&2
  echo "WARNING: no fleet broker configured (mqtt.remote_broker) — fleet bridge disabled." >&2
  echo "         Set mqtt.remote_broker: <host>[:port] in robot.yaml and run deploy.sh again." >&2
fi
