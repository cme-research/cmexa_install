#!/usr/bin/env python3
"""Standalone tests for render_config. Run: python3 scripts/test_render_config.py"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_config as rc  # noqa: E402

failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")


# --- defaults (empty config) preserve cmexaiii ---
env = rc.resolve({})
check("default robot", env["ROBOT"], "cmexaiii")
check("default instance", env["ROBOT_INSTANCE"], "cmexaiii-001")
check("default domain", env["ROS_DOMAIN_ID"], "12")
check("default nav", env["LAUNCH_FILE"], "cmexaiii_nav_mapping.launch.py")
check("default hw", env["HARDWARE_LAUNCH_FILE"], "cmexaiii_hardware.launch.py")

# --- instance derives from robot when unset ---
env = rc.resolve({"identity": {"robot": "cmexamini"}})
check("derived instance", env["ROBOT_INSTANCE"], "cmexamini-001")
check("derived hw launch", env["HARDWARE_LAUNCH_FILE"], "cmexamini_hardware.launch.py")

# --- stale cross-robot nav_launch is auto-corrected ---
env = rc.resolve({"identity": {"robot": "cmexamini"},
                  "ros": {"nav_launch": "cmexaiii_nav_mapping.launch.py"}})
check("nav auto-correct", env["LAUNCH_FILE"], "cmexamini_nav_mapping.launch.py")

# --- a valid same-robot nav choice (localization) is preserved ---
env = rc.resolve({"identity": {"robot": "cmexamini"},
                  "ros": {"nav_launch": "cmexamini_nav_localization.launch.py"}})
check("nav preserve", env["LAUNCH_FILE"], "cmexamini_nav_localization.launch.py")

# --- webapp version falls back to robot version when empty/latest ---
env = rc.resolve({"images": {"robot_version": "jazzy-1.2.3", "webapp_version": "latest"}})
check("webapp fallback", env["WEBAPP_VERSION"], "jazzy-1.2.3")
env = rc.resolve({"images": {"robot_version": "jazzy-1.2.3", "webapp_version": "jazzy-0.9.0"}})
check("webapp explicit", env["WEBAPP_VERSION"], "jazzy-0.9.0")

# --- domain + input_gid pass through ---
env = rc.resolve({"ros": {"domain_id": 13}, "host": {"input_gid": 995}})
check("domain", env["ROS_DOMAIN_ID"], "13")
check("input_gid", env["INPUT_GID"], "995")

# --- .env migration maps flat keys to dotted yaml ---
cfg = {}
import tempfile  # noqa: E402
with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as f:
    f.write("ROBOT=cmexamini\nROS_DOMAIN_ID=13\nINPUT_GID=995\nROBOT_VERSION=jazzy-0.4.0\n")
    envpath = f.name
cfg = rc.migrate_env(envpath, cfg)
os.unlink(envpath)
check("migrate robot", cfg["identity"]["robot"], "cmexamini")
check("migrate domain", cfg["ros"]["domain_id"], 13)
check("migrate gid", cfg["host"]["input_gid"], 995)
check("migrate version", cfg["images"]["robot_version"], "jazzy-0.4.0")

# --- a deploy needs input_gid and domain_id ---
def problems(gid, domain):
    return [p.split()[0] for p in rc.validate(
        {"host": {"input_gid": gid}, "ros": {"domain_id": domain}})]


for gid, domain in ((102, 12), ("102", "13"), (995, 0), (1, 101)):
    check(f"valid {gid!r}/{domain!r}", problems(gid, domain), [])
for gid in (None, "", 0, -1, "input", True):
    check(f"bad gid {gid!r}", problems(gid, 12), ["host.input_gid"])
for domain in (None, "", -1, 102, "abc", True):
    check(f"bad domain {domain!r}", problems(102, domain), ["ros.domain_id"])
for empty in ({}, {"host": None, "ros": None}):
    check(f"empty {empty!r}", len(rc.validate(empty)), 2)

# --- nav is off unless ros.nav_enabled is true ---
for value, want in ((True, "true"), (False, "false"), (None, "false")):
    env = rc.resolve({"ros": {"nav_enabled": value}})
    check(f"nav_enabled {value!r}", env["NAV_ENABLED"], want)
check("nav_enabled absent", rc.resolve({})["NAV_ENABLED"], "false")
bad_nav = {"host": {"input_gid": 102}, "ros": {"domain_id": 12, "nav_enabled": "maybe"}}
check("bad nav_enabled", len(rc.validate(bad_nav)), 1)

# --- DDS discovery: LOCALHOST unless ros.discovery_range is SUBNET ---
for value, want in (("SUBNET", "SUBNET"), ("LOCALHOST", "LOCALHOST"), (None, "LOCALHOST"),
                    ("", "LOCALHOST")):
    env = rc.resolve({"ros": {"discovery_range": value}})
    check(f"discovery_range {value!r}", env["ROS_AUTOMATIC_DISCOVERY_RANGE"], want)
for value, count in (("SUBNET", 0), ("LOCALHOST", 0), (None, 0), ("subnet", 1),
                     ("SYSTEM_DEFAULT", 1), ("OFF", 1), (True, 1)):
    cfg = {"host": {"input_gid": 102}, "ros": {"domain_id": 12, "discovery_range": value}}
    check(f"validate discovery_range {value!r}", len(rc.validate(cfg)), count)

# --- brickd: loopback unless hardware.brickd_lan is true ---
for value, want in ((True, "0.0.0.0"), (False, "127.0.0.1"), (None, "127.0.0.1"),
                    ("true", "127.0.0.1")):
    env = rc.resolve({"hardware": {"brickd_lan": value}})
    check(f"brickd_lan {value!r}", env["BRICKD_LISTEN_ADDRESS"], want)
check("brickd_lan absent", rc.resolve({})["BRICKD_LISTEN_ADDRESS"], "127.0.0.1")
for value, count in ((True, 0), (False, 0), (None, 0), ("yes", 1), (1, 1)):
    cfg = {"host": {"input_gid": 102}, "ros": {"domain_id": 12},
           "hardware": {"brickd_lan": value}}
    check(f"validate brickd_lan {value!r}", len(rc.validate(cfg)), count)

# --- saved map for localization ---
check("nav_map default", rc.resolve({"identity": {"robot": "cmexamini"}})["NAV_MAP"],
      "cmexamini_house")
check("nav_map set", rc.resolve({"ros": {"nav_map": "hall_1"}})["NAV_MAP"], "hall_1")
for value, count in (("hall_1", 0), ("", 0), (None, 0), (7, 0),
                     ("../x", 1), ("a b", 1), ("a\n", 1), ("x;reboot", 1)):
    cfg = {"host": {"input_gid": 102}, "ros": {"domain_id": 12, "nav_map": value}}
    check(f"nav_map {value!r}", len(rc.validate(cfg)), count)

# --- S5: allow-lists for everything that reaches env/bridge/container names ---
BASE = {"host": {"input_gid": 102}, "ros": {"domain_id": 12}}


def with_field(dotted, value):
    cfg = {k: dict(v) for k, v in BASE.items()}
    section, key = dotted.split(".")
    cfg.setdefault(section, {})[key] = value
    return cfg


GOOD = {
    "identity.robot": ["cmexaiii", "cmexa", "cmexamini", None, ""],
    "identity.instance": ["cmexaiii-001", "a", "0x", "a" * 63, None],
    "identity.name": ["CMEXA III", "Halle 3 – Wagen \"B\" $(x)", "x" * 64, None],
    "ros.domain_id": [0, 101, "13"],
    "ros.nav_launch": ["cmexaiii_nav_mapping.launch.py", None, ""],
    "ros.robot_env": ["house", "hall_2", None],
    "images.robot_version": ["jazzy-latest", "jazzy-1.4.0", "jazzy-1.4.0-rc1",
                             "jazzy-" + "a" * 40, "latest", "", None],
    "images.webapp_version": ["jazzy-0.9.0", None],
    "map.map_id": ["cmexaiii_house", None],
    "control.drive_type": ["mecanum", "diff", None],
}
BAD = {
    "identity.robot": ["cmexaiv", "CMEXAIII", "cmexaiii;reboot", 3],
    "identity.instance": ["Cmexa", "-a", "a_b", "a" * 64, "a b", "x$(reboot)", "a\n", 7],
    "identity.name": ["x" * 65, "a\nb", "a\rb", "a\x00", "a\u2028b", 5],
    "ros.domain_id": [102, -1, "1;reboot", True],
    "ros.nav_launch": ["x.py", "../x.launch.py", "a b.launch.py", "$(reboot).launch.py",
                       "cmexaiii_nav_mapping.launch.py\n"],
    "ros.robot_env": ["a b", "$(x)", "a'b"],
    "images.robot_version": ["jazzy-1.0;reboot", "jazzy-$(id)", "1.0", "jazzy-1.0 x"],
    "images.webapp_version": ["x'y"],
    "map.map_id": ["../x", "a b"],
    "control.drive_type": ["tank"],
}
for dotted, values in GOOD.items():
    for value in values:
        check(f"good {dotted}={value!r}", rc.validate(with_field(dotted, value)), [])
for dotted, values in BAD.items():
    for value in values:
        got = rc.validate(with_field(dotted, value))
        check(f"bad {dotted}={value!r}", [p.split()[0] for p in got], [dotted])
check("section not a mapping", len(rc.validate({**BASE, "identity": "x"})), 1)
check("resolve tolerates bad section", rc.resolve({"identity": "x"})["ROBOT"], "cmexaiii")

# --- the env-file: every value single-quoted, unsafe values refused ---
check("quote", rc.env_quote("jazzy-1.4.0"), "'jazzy-1.4.0'")
check("quote empty", rc.env_quote(""), "''")
for unsafe in ("a'b", "$(reboot)", "a b", "a\nb", "`id`", 'a"b', "a;b"):
    try:
        rc.env_quote(unsafe)
        failures.append(f"env_quote accepted {unsafe!r}")
    except SystemExit:
        pass
# Every value resolve() derives from a valid config must be writable.
full = {**BASE, "identity": {"robot": "cmexamini", "instance": "cmexamini-007",
                             "name": "Mini \"7\" $(x)"},
        "images": {"robot_version": "jazzy-1.4.0"}, "hardware": {"brickd_lan": True}}
check("full valid", rc.validate(full), [])
for k, v in rc.resolve(full).items():
    rc.env_quote(v)

# deploy.sh only accepts the keys render_config writes; keep both in step.
with open(os.path.join(rc.REPO_ROOT, "deploy.sh")) as f:
    deploy = f.read()
keys = deploy.split('ENV_KEYS="', 1)[1].split('"', 1)[0].split()
check("deploy.sh ENV_KEYS", sorted(keys), sorted(rc.resolve({}).keys()))

# --- an invalid config must not leave an env-file behind ---
import subprocess  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    cfg_path, env_path = os.path.join(tmp, "robot.yaml"), os.path.join(tmp, "env")

    def emit(text):
        with open(cfg_path, "w") as out:
            out.write(text)
        run = subprocess.run([sys.executable, rc.__file__, "--config", cfg_path,
                              "--emit-env", env_path], capture_output=True, text=True)
        return run.returncode, "host.input_gid" in run.stderr, os.path.exists(env_path)

    check("emit invalid", emit('host:\n  input_gid: ""\nros:\n  domain_id: 12\n'),
          (1, True, False))
    check("emit valid", emit("host:\n  input_gid: 102\nros:\n  domain_id: 12\n"),
          (0, False, True))
    with open(env_path) as f:
        env_lines = [line.rstrip("\n") for line in f if not line.startswith("#")]
    check("emit all quoted",
          [line for line in env_lines if not re.fullmatch(r"[A-Z_]+='[^']*'", line)], [])
    os.unlink(env_path)
    check("emit injection refused",
          emit('host:\n  input_gid: 102\nros:\n  domain_id: 12\n'
               'identity:\n  instance: "x$(touch /tmp/pwned)"\n')[0::2], (1, False))

# --- robot.example.yaml: usable as is, and after swapping in the mini blocks ---
import yaml  # noqa: E402
with open(os.path.join(rc.REPO_ROOT, "robot.example.yaml")) as f:
    example_text = f.read()
example = yaml.safe_load(example_text)
# setup.sh fills exactly this line with the host's GID.
check("example gid placeholder", example_text.count('input_gid: ""'), 1)
check("example problems", [p.split()[0] for p in rc.validate(example)], ["host.input_gid"])

block = example_text.split("# ---- Diff-drive mini", 1)[1].split("\n#\n", 1)[1]
mini = yaml.safe_load("\n".join(line[2:] for line in block.splitlines()))
check("mini blocks", sorted(mini), ["control", "identity", "map", "ros"])
for name in mini:
    check(f"mini {name} keys", sorted(mini[name]), sorted(example[name]))
for name in ("limits", "velocities"):
    check(f"mini {name} keys", sorted(mini["control"][name]),
          sorted(example["control"][name]))
check("distinct domains", example["ros"]["domain_id"] != mini["ros"]["domain_id"], True)
for cfg, robot in ((example, "cmexaiii"), ({**example, **mini}, "cmexamini")):
    cfg = {**cfg, "host": {"input_gid": 102}}
    check(f"{robot} example valid", rc.validate(cfg), [])
    env = rc.resolve(cfg)
    check(f"{robot} example robot", env["ROBOT"], robot)
    check(f"{robot} example nav", env["LAUNCH_FILE"], cfg["ros"]["nav_launch"])
    check(f"{robot} example container", cfg["control"]["docker_log_container"],
          f"{env['ROBOT']}-hardware")

# --- fleet bridge: robot_cmd arrives from the fleet broker, no echo loop ---
with open(rc.BRIDGE_TEMPLATE) as f:
    bridge = f.read().replace("__ROBOT_INSTANCE__", "cmexamini-001")
rules = [line.split() for line in bridge.splitlines() if line.startswith("topic ")]
check("bridge inbound rules", [r for r in rules if r[2] == "in"],
      [["topic", "robot_cmd", "in", "1", "cmeresearch/cmexamini-001/",
        "cmeresearch/cmexamini-001/cmd/"]])
check("bridge outbound rules", [r for r in rules if r[2] == "out"],
      [["topic", "cmeresearch/cmexamini-001/#", "out", "1"]])

if failures:
    print("FAIL:")
    for line in failures:
        print("  -", line)
    sys.exit(1)
print("render_config: all checks passed")
