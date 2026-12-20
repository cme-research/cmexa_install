#!/usr/bin/env python3
"""cmexa-control: the only process of the robot stack with the Docker socket.

The webapp used to reach Docker through a socket proxy that allowed POST on
containers, so any webapp vulnerability could start a privileged container,
i.e. become root on the robot. Now the webapp has no Docker access at all and
asks this service instead, over a UNIX socket (no TCP port). The service only
knows a fixed set of actions with validated parameters; there is no way to
pass a command, an image, a path or a compose argument.

Actions (one JSON object per line in, JSON lines out):

  {"action": "apply_config"}
      robot.yaml -> .compose.env + bridge.conf (scripts/render_config.py, which
      validates robot.yaml), then recreate mosquitto + hardware, and nav if it
      is running. The webapp's "Apply & restart".
  {"action": "restart_nav"}
      render as above, then recreate only nav (compose profile "nav"). Loading
      or starting a map in the webapp.
  {"action": "status", "containers": [<name>, ...]}            (list optional)
      state, image and version labels of allow-listed containers.
  {"action": "logs", "container": <name>, "tail": 0..1000, "follow": bool}
      a container's log, streamed as {"line": ...} objects until the end (or
      until the client closes the connection, with follow).

Every response starts with {"ok": true, ...} or {"ok": false, "error": "..."}.
Every request is logged to stdout as one JSON line (action, parameters,
result, caller uid/pid).

Configuration (environment):
  DEPLOY_DIR            cmexa_install checkout, mounted at its own host path
  CMEXA_CONTROL_SOCKET  socket path (default /run/cmexa-control/control.sock)
  CMEXA_CONTROL_GID     group of the socket (mode 660); the webapp is in it

Standard library only. Tests: python3 control/test_cmexa_control.py
"""
import json
import os
import re
import select
import signal
import socket
import socketserver
import struct
import subprocess
import sys
import threading
import time

DEFAULT_SOCKET = "/run/cmexa-control/control.sock"
COMPOSE_FILE = "docker-compose.prod.yml"
ENV_FILE = ".compose.env"
CONFIG_FILE = "robot.yaml"

# Same as scripts/render_config.py ROBOT_TYPES (a test keeps them in step).
# The ROS containers are named <robot>-hardware / <robot>-nav.
ROBOT_TYPES = ("cmexaiii", "cmexa", "cmexamini")
# container_name of the other services in docker-compose.prod.yml.
FIXED_CONTAINERS = ("cmexa-webapp", "cmexa-brickd", "mosquitto")

LOG_TAIL_MAX = 1000
LOG_TAIL_DEFAULT = 100
MAX_LOG_STREAMS = 8
MAX_REQUEST_BYTES = 4096
REQUEST_READ_TIMEOUT_S = 10
RENDER_TIMEOUT_S = 60
COMPOSE_TIMEOUT_S = 420
INSPECT_TIMEOUT_S = 20
ERROR_TAIL = 400            # characters of compose stderr passed back
RENDER_ERROR_HEAD = 300     # characters of render_config output passed back

# Fields of `docker inspect` passed back by status; nothing else (the
# environment of a container may hold secrets, e.g. the web login).
REVISION_LABEL = "org.opencontainers.image.revision"
CREATED_LABEL = "org.opencontainers.image.created"

# .compose.env as written by render_config (and parsed by deploy.sh).
ENV_LINE_RE = re.compile(r"^([A-Z][A-Z0-9_]*)='([A-Za-z0-9_.:/@+,-]*)'$")


class ActionError(Exception):
    """An action failed; the message goes back to the webapp as is."""


class RequestError(Exception):
    """The request is not one of the fixed actions with valid parameters."""


def allowed_containers():
    """Every container name status and logs accept."""
    names = list(FIXED_CONTAINERS)
    for robot in ROBOT_TYPES:
        names += [f"{robot}-hardware", f"{robot}-nav"]
    return tuple(names)


# ── command lines (pure, tested) ─────────────────────────────────────────────

def render_cmd():
    return ["python3", "scripts/render_config.py", "--config", CONFIG_FILE,
            "--emit-env", ENV_FILE, "--render-bridge"]


def compose_cmd(deploy_dir, *args):
    return ["docker", "compose", "--env-file", ENV_FILE, "-f", COMPOSE_FILE,
            "--project-directory", deploy_dir, *args]


def up_ros_cmd(deploy_dir):
    # --no-deps keeps it off the webapp (the caller), brickd and this service.
    return compose_cmd(deploy_dir, "up", "-d", "--no-deps", "--force-recreate",
                       "mosquitto", "hardware")


def up_nav_cmd(deploy_dir):
    return compose_cmd(deploy_dir, "--profile", "nav", "up", "-d", "--no-deps",
                       "--force-recreate", "nav")


def inspect_cmd(names):
    return ["docker", "inspect", "--type", "container", *names]


def running_cmd(name):
    return ["docker", "inspect", "--type", "container", "--format",
            "{{.State.Running}}", name]


def logs_cmd(container, tail, follow):
    return ["docker", "logs", *(["-f"] if follow else []), "--tail", str(tail),
            "--", container]


# ── request validation ───────────────────────────────────────────────────────

def _container(value):
    if not isinstance(value, str) or value not in allowed_containers():
        raise RequestError("unknown container")
    return value


def _containers(value):
    if not isinstance(value, list) or not value or len(value) > len(allowed_containers()):
        raise RequestError("containers must be a non-empty list of known containers")
    return list(dict.fromkeys(_container(v) for v in value))


def _tail(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= LOG_TAIL_MAX:
        raise RequestError(f"tail must be an integer 0..{LOG_TAIL_MAX}")
    return value


def _flag(value):
    if not isinstance(value, bool):
        raise RequestError("follow must be true or false")
    return value


# action -> {parameter: (validator, required, default)}
ACTIONS = {
    "apply_config": {},
    "restart_nav": {},
    "status": {"containers": (_containers, False, None)},
    "logs": {"container": (_container, True, None),
             "tail": (_tail, False, LOG_TAIL_DEFAULT),
             "follow": (_flag, False, True)},
}


def parse_request(raw):
    """bytes of one request line -> (action, params). Raises RequestError."""
    try:
        req = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise RequestError("request is not JSON") from None
    if not isinstance(req, dict):
        raise RequestError("request must be a JSON object")
    action = req.pop("action", None)
    if not isinstance(action, str) or action not in ACTIONS:
        raise RequestError("unknown action")
    spec = ACTIONS[action]
    unknown = sorted(set(req) - set(spec))
    if unknown:
        raise RequestError(f"unknown parameter for {action}: {', '.join(unknown)}")
    params = {}
    for name, (validate, required, default) in spec.items():
        if name in req:
            params[name] = validate(req[name])
        elif required:
            raise RequestError(f"{action} needs {name}")
        elif default is not None:
            params[name] = default
    return action, params


def render_warnings(stderr):
    """'WARNING: ...' paragraphs (with indented continuation lines) as strings."""
    found = []
    for line in stderr.splitlines():
        if line.startswith("WARNING:"):
            found.append(line.strip())
        elif found and line.startswith(" ") and line.strip():
            found[-1] += " " + line.strip()
    return found


def read_env_file(path):
    """KEY -> value of a .compose.env written by render_config (strict)."""
    env = {}
    with open(path) as f:
        for line in f.read().splitlines():
            if not line or line.startswith("#"):
                continue
            m = ENV_LINE_RE.match(line)
            if not m:
                raise ActionError(f"unexpected line in {ENV_FILE}")
            env[m.group(1)] = m.group(2)
    return env


# ── actions ──────────────────────────────────────────────────────────────────

class Controller:
    """Runs the fixed actions. `run`/`popen` are injectable for the tests."""

    def __init__(self, deploy_dir, run=subprocess.run, popen=subprocess.Popen):
        self.deploy_dir = deploy_dir
        self._run = run
        self._popen = popen
        self._restart_lock = threading.Lock()
        self._streams = threading.BoundedSemaphore(MAX_LOG_STREAMS)

    def run(self, cmd, timeout, **kwargs):
        return self._run(cmd, cwd=self.deploy_dir, capture_output=True, text=True,
                         timeout=timeout, **kwargs)

    def _owner(self):
        """Run render_config as the owner of the deploy dir, not as root:
        .compose.env and bridge.conf stay writable for deploy.sh."""
        if os.geteuid() != 0:
            return {}
        st = os.stat(self.deploy_dir)
        if st.st_uid == 0:
            return {}
        return {"user": st.st_uid, "group": st.st_gid, "extra_groups": []}

    def render(self):
        try:
            r = self.run(render_cmd(), RENDER_TIMEOUT_S, **self._owner())
        except subprocess.TimeoutExpired:
            raise ActionError("render_config: timed out") from None
        if r.returncode != 0:
            raise ActionError(f"render_config: {(r.stderr or r.stdout).strip()[:RENDER_ERROR_HEAD]}")
        return render_warnings(r.stderr or "")

    def robot(self):
        robot = read_env_file(os.path.join(self.deploy_dir, ENV_FILE)).get("ROBOT")
        if robot not in ROBOT_TYPES:
            raise ActionError(f"unknown robot type in {ENV_FILE}")
        return robot

    def compose(self, cmd, what):
        try:
            r = self.run(cmd, COMPOSE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise ActionError(f"compose up {what}: timed out") from None
        if r.returncode != 0:
            raise ActionError(f"compose up {what}: {(r.stderr or '').strip()[-ERROR_TAIL:]}")

    def nav_running(self, robot):
        try:
            r = self.run(running_cmd(f"{robot}-nav"), INSPECT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return False
        return r.returncode == 0 and r.stdout.strip() == "true"

    def _exclusive(self):
        if not self._restart_lock.acquire(blocking=False):
            raise ActionError("another apply or nav restart is running")

    def apply_config(self):
        self._exclusive()
        try:
            warnings = self.render()
            robot = self.robot()
            self.compose(up_ros_cmd(self.deploy_dir), "hardware")
            nav = self.nav_running(robot)
            if nav:
                self.compose(up_nav_cmd(self.deploy_dir), "nav")
            return {"warnings": warnings, "nav_restarted": nav}
        finally:
            self._restart_lock.release()

    def restart_nav(self):
        self._exclusive()
        try:
            warnings = self.render()
            self.robot()
            self.compose(up_nav_cmd(self.deploy_dir), "nav")
            return {"warnings": warnings}
        finally:
            self._restart_lock.release()

    def status(self, containers=None):
        names = containers or list(allowed_containers())
        try:
            r = self.run(inspect_cmd(names), INSPECT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise ActionError("docker inspect timed out") from None
        # Exit code 1 when one of them does not exist; the others are listed.
        try:
            found = json.loads(r.stdout) if r.stdout.strip() else []
        except ValueError:
            raise ActionError("unparseable docker inspect output") from None
        if r.returncode != 0 and not found and "No such" not in (r.stderr or ""):
            raise ActionError((r.stderr or "docker inspect failed").strip()[-ERROR_TAIL:])
        by_name = {}
        for info in found if isinstance(found, list) else []:
            if isinstance(info, dict):
                by_name[str(info.get("Name", "")).lstrip("/")] = info
        return {"containers": [self._record(n, by_name.get(n)) for n in names]}

    @staticmethod
    def _record(name, info):
        if info is None:
            return {"name": name, "exists": False, "running": False}
        config = info.get("Config") or {}
        labels = config.get("Labels") or {}
        state = info.get("State") or {}
        return {
            "name": name,
            "exists": True,
            "running": bool(state.get("Running")),
            "state": state.get("Status"),
            "image": config.get("Image"),
            "created": info.get("Created"),
            "revision": labels.get(REVISION_LABEL),
            "image_created": labels.get(CREATED_LABEL),
        }

    def open_logs(self, container, tail, follow):
        if not self._streams.acquire(blocking=False):
            raise ActionError("too many log streams open")
        try:
            return self._popen(logs_cmd(container, tail, follow), cwd=self.deploy_dir,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL)
        except Exception:
            self._streams.release()
            raise

    def close_logs(self, proc):
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        finally:
            self._streams.release()


# ── server ───────────────────────────────────────────────────────────────────

_log_lock = threading.Lock()


def log(**fields):
    line = json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **fields})
    with _log_lock:   # one request per line, also with parallel requests
        print(line, flush=True)


def _send(conn, obj):
    conn.sendall((json.dumps(obj) + "\n").encode("utf-8"))


def _peer(conn):
    try:
        creds = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
        pid, uid, _gid = struct.unpack("3i", creds)
        return {"peer_uid": uid, "peer_pid": pid}
    except (OSError, AttributeError):
        return {}


def _read_line(conn):
    conn.settimeout(REQUEST_READ_TIMEOUT_S)
    data = b""
    while b"\n" not in data:
        chunk = conn.recv(1024)
        if not chunk:
            break
        data += chunk
        if len(data) > MAX_REQUEST_BYTES:
            raise RequestError("request too long")
    conn.settimeout(None)
    return data.split(b"\n", 1)[0]


class Handler(socketserver.BaseRequestHandler):
    controller = None   # set by make_server

    def handle(self):
        conn = self.request
        peer = _peer(conn)
        action, params = None, {}
        try:
            raw = _read_line(conn)
            try:
                action, params = parse_request(raw)
            except RequestError:
                # Log what was refused (shortened), not only that it was.
                peer = {**peer, "request": raw[:200].decode("utf-8", "replace")}
                raise
            if action == "logs":
                self._logs(conn, params, peer)
                return
            result = getattr(self.controller, action)(**params)
            _send(conn, {"ok": True, **result})
            log(action=action, params=params, result="ok", **peer)
        except (RequestError, ActionError) as e:
            self._fail(conn, action, params, peer, str(e))
        except (socket.timeout, ConnectionError) as e:
            log(action=action, params=params, result=f"error: connection: {e}", **peer)
        except Exception as e:  # never kill the server; never leak details
            log(action=action, params=params, result=f"error: internal: {e!r}", **peer)
            self._fail(conn, action, params, peer, "internal error", logged=True)

    @staticmethod
    def _fail(conn, action, params, peer, message, logged=False):
        if not logged:
            log(action=action, params=params, result=f"error: {message}", **peer)
        try:
            _send(conn, {"ok": False, "error": message})
        except OSError:
            pass

    def _logs(self, conn, params, peer):
        proc = self.controller.open_logs(params["container"], params["tail"], params["follow"])
        log(action="logs", params=params, result="started", **peer)
        reason = "eof"
        try:
            _send(conn, {"ok": True})
            fd = proc.stdout.fileno()
            buf = b""
            while True:
                ready, _, _ = select.select([fd, conn], [], [])
                if conn in ready:
                    # The client never sends after its request: readable means
                    # it went away. Stop the `docker logs -f` child now, not at
                    # the next log line (an idle container may log nothing).
                    if not conn.recv(1024):
                        reason = "client closed"
                        break
                if fd in ready:
                    chunk = os.read(fd, 65536)
                    if not chunk:
                        break
                    buf += chunk
                    *lines, buf = buf.split(b"\n")
                    for line in lines:
                        _send(conn, {"line": line.decode("utf-8", "replace")})
            if reason == "eof":
                if buf:
                    _send(conn, {"line": buf.decode("utf-8", "replace")})
                _send(conn, {"end": True})
        except OSError:
            reason = "client closed"
        finally:
            self.controller.close_logs(proc)
            log(action="logs", params=params, result=f"ended: {reason}", **peer)


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def make_server(controller, path, gid=None):
    """Bind the socket with mode 660 (and group gid) before anyone can connect."""
    if os.path.exists(path) or os.path.islink(path):
        os.unlink(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handler = type("BoundHandler", (Handler,), {"controller": controller})
    old = os.umask(0o117)
    try:
        server = Server(path, handler)
    finally:
        os.umask(old)
    if gid is not None:
        os.chown(path, -1, gid)
    os.chmod(path, 0o660)
    return server


def main():
    deploy_dir = os.environ.get("DEPLOY_DIR", "")
    if not os.path.isabs(deploy_dir) or not os.path.isfile(os.path.join(deploy_dir, COMPOSE_FILE)):
        sys.exit(f"cmexa-control: DEPLOY_DIR must be the absolute path of the cmexa_install "
                 f"checkout (with {COMPOSE_FILE}), got {deploy_dir!r}")
    path = os.environ.get("CMEXA_CONTROL_SOCKET", DEFAULT_SOCKET)
    gid = os.environ.get("CMEXA_CONTROL_GID", "")
    if gid and not gid.isdigit():
        sys.exit(f"cmexa-control: CMEXA_CONTROL_GID must be a number, got {gid!r}")
    server = make_server(Controller(deploy_dir), path, int(gid) if gid else None)
    # PID 1 in the container: without a handler SIGTERM would be ignored.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    log(action="start", result="listening", socket=path, deploy_dir=deploy_dir,
        actions=sorted(ACTIONS))
    try:
        server.serve_forever()
    finally:
        server.server_close()
        try:
            os.unlink(path)
        except OSError:
            pass


if __name__ == "__main__":
    main()
