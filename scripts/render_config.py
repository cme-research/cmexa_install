#!/usr/bin/env python3
"""Single source-of-truth translator: robot.yaml -> compose env-file + bridge.conf.

robot.yaml is the ONLY authored config for a robot host. This script compiles it
into the derived artifacts the stack actually consumes:
  * a generated env-file    -> docker compose --env-file (variable interpolation)
  * docker/mosquitto/bridge.conf (rendered from bridge.conf.template)

Both deploy.sh and (later) the webapp's Apply flow call this, so the CLI and the
web UI can never drift. Keep ALL yaml->env derivation logic here and nowhere else.

Usage:
  render_config.py --config robot.yaml --emit-env .compose.env --render-bridge
  render_config.py --config robot.yaml --set identity.robot=cmexamini \
                   --set images.robot_version=jazzy-1.2.3 --write   # persist edits
  render_config.py --config robot.yaml --print ROBOT ROBOT_INSTANCE  # read values
  render_config.py --migrate-env .env --config robot.yaml           # .env -> yaml
"""
import argparse
import os
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("render_config: PyYAML is required "
             "(apt install python3-yaml, or pip install pyyaml)")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRIDGE_TEMPLATE = os.path.join(REPO_ROOT, "docker/mosquitto/bridge.conf.template")
BRIDGE_OUT = os.path.join(REPO_ROOT, "docker/mosquitto/bridge.conf")

# Defaults preserve the production mecanum robot when a field is absent.
DEFAULTS = {
    "robot": "cmexaiii",
    "domain_id": 12,
    "robot_env": "house",
}


# DDS discovery of the hardware/nav containers. LOCALHOST keeps it on the
# robot; SUBNET is for RViz / ros2 CLI from a laptop during service work.
DISCOVERY_RANGES = ("LOCALHOST", "SUBNET")

# Same rule as map_manager (cmeresearch_bringup): the name becomes a file name.
MAP_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def load(path):
    if not path or not os.path.exists(path):
        return {}
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"render_config: {path} is not a mapping")
    return data


def _set_dotted(cfg, dotted, value):
    """cfg['a']['b'] = value for dotted='a.b'."""
    keys = dotted.split(".")
    node = cfg
    for k in keys[:-1]:
        node = node.setdefault(k, {})
        if not isinstance(node, dict):
            raise SystemExit(f"render_config: cannot set '{dotted}' (not a mapping at '{k}')")
    node[keys[-1]] = value


def _coerce(value):
    """Turn a CLI string into int/bool/str for yaml storage."""
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    try:
        return int(value)
    except ValueError:
        return value


def resolve(cfg):
    """Compute the derived env vars the compose stack consumes.

    Mirrors (and is the single home of) the identity resolution rules that used
    to live inline in deploy.sh.
    """
    ident = cfg.get("identity", {}) or {}
    ros = cfg.get("ros", {}) or {}
    images = cfg.get("images", {}) or {}
    host = cfg.get("host", {}) or {}
    hardware = cfg.get("hardware", {}) or {}

    robot = ident.get("robot") or DEFAULTS["robot"]
    instance = ident.get("instance") or f"{robot}-001"
    domain = ros.get("domain_id", DEFAULTS["domain_id"])
    discovery_range = ros.get("discovery_range") or DISCOVERY_RANGES[0]
    robot_env = ros.get("robot_env") or DEFAULTS["robot_env"]

    # nav launch: use the authored value only if it belongs to this robot,
    # else fall back to the robot's mapping launch (auto-corrects a stale
    # cross-robot value, matching the old deploy.sh behaviour).
    nav_launch = ros.get("nav_launch") or ""
    if not nav_launch or not nav_launch.startswith(f"{robot}_"):
        nav_launch = f"{robot}_nav_mapping.launch.py"

    hardware_launch = f"{robot}_hardware.launch.py"

    robot_version = images.get("robot_version") or ""
    webapp_version = images.get("webapp_version") or ""
    if not webapp_version or webapp_version == "latest":
        webapp_version = robot_version

    return {
        "ROBOT": robot,
        "ROBOT_INSTANCE": instance,
        "ROS_DOMAIN_ID": str(domain),
        "ROS_AUTOMATIC_DISCOVERY_RANGE": str(discovery_range),
        "ROBOT_ENV": robot_env,
        "LAUNCH_FILE": nav_launch,
        "HARDWARE_LAUNCH_FILE": hardware_launch,
        # Saved map that localization mode loads from /robot/data/maps.
        "NAV_MAP": str(ros.get("nav_map") or f"{robot}_house"),
        # Read by deploy.sh: start the nav container? Off unless switched on.
        "NAV_ENABLED": "true" if ros.get("nav_enabled") is True else "false",
        "ROBOT_VERSION": robot_version,
        "WEBAPP_VERSION": webapp_version,
        "INPUT_GID": str(host.get("input_gid", "")),
        # brickd has no authentication: loopback only, unless robot.yaml opens
        # it for Brick Viewer during service work (hardware.brickd_lan).
        "BRICKD_LISTEN_ADDRESS": "0.0.0.0" if hardware.get("brickd_lan") is True
                                 else "127.0.0.1",
    }


def _is_int_in(value, low, high):
    """True for an int (or its string form) in [low, high]; bools don't count."""
    if isinstance(value, bool):
        return False
    try:
        return low <= int(str(value)) <= high
    except ValueError:
        return False


def validate(cfg):
    """Return the problems that must stop a deploy (empty list = OK).

    Both fields otherwise fail late or silently: without input_gid Docker only
    reports "empty group name", and without domain_id the robot lands on the
    default domain, where another AGV's drive commands reach its wheels.
    """
    problems = []
    gid = (cfg.get("host") or {}).get("input_gid")
    if not _is_int_in(gid, 1, 2**32 - 2):
        state = "is missing" if gid in (None, "") else f"must be a group ID, got {gid!r}"
        problems.append(
            f"host.input_gid {state}. Look it up on the robot with\n"
            "      getent group input | cut -d: -f3\n"
            "    and enter the number in robot.yaml.")
    domain = (cfg.get("ros") or {}).get("domain_id")
    if not _is_int_in(domain, 0, 101):
        state = ("is missing" if domain in (None, "")
                 else f"must be a number from 0 to 101, got {domain!r}")
        problems.append(
            f"ros.domain_id {state}. Every AGV on a network needs its own\n"
            "    (cmexa: 11, cmexaiii: 12, cmexamini: 13). Set it with deploy.sh --domain <id>\n"
            "    or in robot.yaml.")
    discovery = (cfg.get("ros") or {}).get("discovery_range")
    if discovery not in (None, "") and discovery not in DISCOVERY_RANGES:
        problems.append(
            f"ros.discovery_range must be LOCALHOST or SUBNET, got {discovery!r}.")
    nav = (cfg.get("ros") or {}).get("nav_enabled")
    if nav not in (None, "") and not isinstance(nav, bool):
        problems.append(f"ros.nav_enabled must be true or false, got {nav!r}.")
    brickd_lan = (cfg.get("hardware") or {}).get("brickd_lan")
    if brickd_lan not in (None, "") and not isinstance(brickd_lan, bool):
        problems.append(f"hardware.brickd_lan must be true or false, got {brickd_lan!r}.")
    nav_map = (cfg.get("ros") or {}).get("nav_map")
    if nav_map not in (None, "") and not MAP_NAME_RE.fullmatch(str(nav_map)):
        problems.append(
            f"ros.nav_map may only contain letters, digits, - and _, got {nav_map!r}.")
    return problems


def emit_env(env, path):
    lines = ["# GENERATED by render_config.py from robot.yaml — do not edit.\n"]
    for k, v in env.items():
        lines.append(f"{k}={v}\n")
    with open(path, "w") as f:
        f.writelines(lines)


def render_bridge(robot, instance):
    if not os.path.exists(BRIDGE_TEMPLATE):
        return
    with open(BRIDGE_TEMPLATE) as f:
        text = f.read()
    text = text.replace("__ROBOT_INSTANCE__", instance).replace("__ROBOT__", robot)
    with open(BRIDGE_OUT, "w") as f:
        f.write(text)


# Map flat .env keys -> dotted robot.yaml paths (for one-shot migration).
ENV_TO_YAML = {
    "ROBOT": "identity.robot",
    "ROBOT_INSTANCE": "identity.instance",
    "ROS_DOMAIN_ID": "ros.domain_id",
    "LAUNCH_FILE": "ros.nav_launch",
    "ROBOT_ENV": "ros.robot_env",
    "ROBOT_VERSION": "images.robot_version",
    "WEBAPP_VERSION": "images.webapp_version",
    "INPUT_GID": "host.input_gid",
}


def migrate_env(env_path, cfg):
    """Fold legacy .env values into cfg (only keys not already set)."""
    if not os.path.exists(env_path):
        return cfg
    for line in open(env_path):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip()
        dotted = ENV_TO_YAML.get(key)
        if dotted and val:
            _set_dotted(cfg, dotted, _coerce(val))
    return cfg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True, help="path to robot.yaml")
    ap.add_argument("--set", action="append", default=[], metavar="dotted.key=value",
                    help="override a value (repeatable); persisted with --write")
    ap.add_argument("--migrate-env", metavar="ENV", help="fold a legacy .env into the config")
    ap.add_argument("--write", action="store_true", help="persist the config back to --config")
    ap.add_argument("--emit-env", metavar="PATH", help="write the generated compose env-file")
    ap.add_argument("--render-bridge", action="store_true", help="render docker/mosquitto/bridge.conf")
    ap.add_argument("--print", nargs="*", metavar="VAR", default=None,
                    help="print resolved VAR(s) as KEY=VALUE (all if none given)")
    args = ap.parse_args()

    cfg = load(args.config)

    if args.migrate_env:
        cfg = migrate_env(args.migrate_env, cfg)

    for pair in args.set:
        if "=" not in pair:
            raise SystemExit(f"render_config: --set expects dotted.key=value, got '{pair}'")
        key, _, val = pair.partition("=")
        _set_dotted(cfg, key.strip(), _coerce(val.strip()))

    if args.write:
        with open(args.config, "w") as f:
            yaml.safe_dump(cfg, f, sort_keys=False, default_flow_style=False)

    env = resolve(cfg)

    # After --write, so there is a robot.yaml to fix; before anything the stack
    # would be started from.
    if args.emit_env:
        problems = validate(cfg)
        if problems:
            raise SystemExit("ERROR: robot.yaml is incomplete or invalid, nothing was deployed:\n"
                             + "\n".join(f"  - {p}" for p in problems))
        emit_env(env, args.emit_env)

    if args.render_bridge:
        render_bridge(env["ROBOT"], env["ROBOT_INSTANCE"])

    if args.print is not None:
        keys = args.print or list(env.keys())
        for k in keys:
            print(f"{k}={env.get(k, '')}")


if __name__ == "__main__":
    main()
