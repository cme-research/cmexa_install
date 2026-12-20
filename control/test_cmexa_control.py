#!/usr/bin/env python3
"""Tests for cmexa_control (stdlib only). Run: python3 control/test_cmexa_control.py"""
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cmexa_control as cc  # noqa: E402

DEPLOY = "/srv/cmexa_install"
COMPOSE = ["docker", "compose", "--env-file", ".compose.env", "-f",
           "docker-compose.prod.yml", "--project-directory", DEPLOY]


def parse(obj):
    return cc.parse_request(json.dumps(obj).encode())


class ParseRequestTests(unittest.TestCase):

    def test_fixed_actions_with_defaults(self):
        self.assertEqual(parse({"action": "apply_config"}), ("apply_config", {}))
        self.assertEqual(parse({"action": "restart_nav"}), ("restart_nav", {}))
        self.assertEqual(parse({"action": "status"}), ("status", {}))
        self.assertEqual(parse({"action": "logs", "container": "cmexamini-hardware"}),
                         ("logs", {"container": "cmexamini-hardware", "tail": 100,
                                   "follow": True}))
        self.assertEqual(
            parse({"action": "logs", "container": "mosquitto", "tail": 1000, "follow": False}),
            ("logs", {"container": "mosquitto", "tail": 1000, "follow": False}))
        self.assertEqual(
            parse({"action": "status", "containers": ["cmexa-webapp", "cmexa-webapp", "cmexa-nav"]}),
            ("status", {"containers": ["cmexa-webapp", "cmexa-nav"]}))

    def test_rejects_unknown_actions(self):
        for req in ({}, {"action": "exec"}, {"action": "run"}, {"action": "pull"},
                    {"action": "APPLY_CONFIG"}, {"action": ["apply_config"]},
                    {"action": "__init__"}, {"action": "render"}, {"action": "compose"}):
            with self.subTest(req=req):
                with self.assertRaisesRegex(cc.RequestError, "unknown action"):
                    parse(req)

    def test_rejects_malformed(self):
        for raw in (b"", b"x", b"[]", b'"apply_config"', b"\xff\xfe", b"null"):
            with self.subTest(raw=raw):
                with self.assertRaises(cc.RequestError):
                    cc.parse_request(raw)

    def test_rejects_extra_parameters(self):
        for req in ({"action": "apply_config", "services": ["hardware"]},
                    {"action": "restart_nav", "args": ["--build"]},
                    {"action": "status", "format": "{{json .}}"},
                    {"action": "logs", "container": "mosquitto", "since": "1h"}):
            with self.subTest(req=req):
                with self.assertRaisesRegex(cc.RequestError, "unknown parameter"):
                    parse(req)

    def test_rejects_unknown_containers(self):
        for name in ("decota-postgres", "--privileged", "-f", "cmexaiii-hardware; id",
                     "cmexaiii-hardware ", "CMEXAIII-HARDWARE", "", None, 3, ["mosquitto"],
                     "cmexa-socket-proxy", "cmexa-control", "../mosquitto"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(cc.RequestError, "unknown container"):
                    parse({"action": "logs", "container": name})
                with self.assertRaises(cc.RequestError):
                    parse({"action": "status", "containers": [name]})
        with self.assertRaisesRegex(cc.RequestError, "needs container"):
            parse({"action": "logs"})
        for bad in ([], "mosquitto", {"a": 1}, ["mosquitto"] * 20):
            with self.assertRaises(cc.RequestError):
                parse({"action": "status", "containers": bad})

    def test_rejects_bad_tail_and_follow(self):
        for tail in (-1, 1001, 10 ** 9, True, "5", 5.0, None):
            with self.subTest(tail=tail):
                with self.assertRaisesRegex(cc.RequestError, "tail"):
                    parse({"action": "logs", "container": "mosquitto", "tail": tail})
        for follow in ("yes", 1, None):
            with self.subTest(follow=follow):
                with self.assertRaisesRegex(cc.RequestError, "follow"):
                    parse({"action": "logs", "container": "mosquitto", "follow": follow})

    def test_allow_list(self):
        self.assertEqual(set(cc.allowed_containers()), {
            "cmexa-webapp", "cmexa-brickd", "mosquitto",
            "cmexaiii-hardware", "cmexaiii-nav", "cmexa-hardware", "cmexa-nav",
            "cmexamini-hardware", "cmexamini-nav"})

    def test_robot_types_match_render_config(self):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
        try:
            import render_config
        except SystemExit:   # no PyYAML here
            self.skipTest("render_config needs PyYAML")
        self.assertEqual(tuple(cc.ROBOT_TYPES), tuple(render_config.ROBOT_TYPES))


class CommandLineTests(unittest.TestCase):
    """The exact command lines, as the webapp and deploy.sh ran them before."""

    def test_render(self):
        self.assertEqual(cc.render_cmd(), [
            "python3", "scripts/render_config.py", "--config", "robot.yaml",
            "--emit-env", ".compose.env", "--render-bridge"])

    def test_compose(self):
        self.assertEqual(cc.up_ros_cmd(DEPLOY), COMPOSE + [
            "up", "-d", "--no-deps", "--force-recreate", "mosquitto", "hardware"])
        self.assertEqual(cc.up_nav_cmd(DEPLOY), COMPOSE + [
            "--profile", "nav", "up", "-d", "--no-deps", "--force-recreate", "nav"])

    def test_docker(self):
        self.assertEqual(cc.logs_cmd("cmexaiii-hardware", 50, True),
                         ["docker", "logs", "-f", "--tail", "50", "--", "cmexaiii-hardware"])
        self.assertEqual(cc.logs_cmd("mosquitto", 0, False),
                         ["docker", "logs", "--tail", "0", "--", "mosquitto"])
        self.assertEqual(cc.inspect_cmd(["mosquitto", "cmexa-nav"]),
                         ["docker", "inspect", "--type", "container", "mosquitto", "cmexa-nav"])
        self.assertEqual(cc.running_cmd("cmexa-nav"),
                         ["docker", "inspect", "--type", "container", "--format",
                          "{{.State.Running}}", "cmexa-nav"])

    def test_render_warnings(self):
        stderr = ("WARNING: no fleet broker configured (mqtt.remote_broker) — fleet bridge "
                  "disabled.\n    Set mqtt.remote_broker: <host>[:port] in robot.yaml and "
                  "redeploy.\nsomething else\n")
        self.assertEqual(cc.render_warnings(stderr), [
            "WARNING: no fleet broker configured (mqtt.remote_broker) — fleet bridge "
            "disabled. Set mqtt.remote_broker: <host>[:port] in robot.yaml and redeploy."])
        self.assertEqual(cc.render_warnings(""), [])


class FakeDocker:
    """Stands in for subprocess.run; records every call."""

    def __init__(self, deploy_dir):
        self.dir = deploy_dir
        self.calls = []
        self.robot = "cmexamini"
        self.render_rc, self.render_err = 0, "WARNING: no fleet broker configured\n"
        self.compose_rc = {"hardware": 0, "nav": 0}
        self.nav_running = True
        self.inspect = ([], 0, "")

    def __call__(self, cmd, **kwargs):
        self.calls.append(cmd)
        assert kwargs["cwd"] == self.dir and kwargs["timeout"] > 0
        if cmd == cc.render_cmd():
            with open(os.path.join(self.dir, ".compose.env"), "w") as f:
                f.write(f"# GENERATED\nROBOT='{self.robot}'\nNAV_MAP='hall'\n")
            return mock.Mock(returncode=self.render_rc, stdout="", stderr=self.render_err)
        if cmd[:2] == ["docker", "compose"]:
            what = "nav" if cmd[-1] == "nav" else "hardware"
            return mock.Mock(returncode=self.compose_rc[what], stdout="",
                             stderr="x" * 1000 + " boom")
        if "{{.State.Running}}" in cmd:
            return mock.Mock(returncode=0, stdout="true\n" if self.nav_running else "false\n",
                             stderr="")
        if cmd[:2] == ["docker", "inspect"]:
            found, rc, err = self.inspect
            return mock.Mock(returncode=rc, stdout=json.dumps(found), stderr=err)
        raise AssertionError(f"unexpected command {cmd}")


class ControllerTests(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.docker = FakeDocker(self.dir)
        self.c = cc.Controller(self.dir, run=self.docker)
        self.compose = ["docker", "compose", "--env-file", ".compose.env", "-f",
                        "docker-compose.prod.yml", "--project-directory", self.dir]

    def test_apply_restarts_ros_containers_and_running_nav(self):
        result = self.c.apply_config()
        self.assertEqual(result, {"warnings": ["WARNING: no fleet broker configured"],
                                  "nav_restarted": True})
        self.assertEqual(self.docker.calls, [
            cc.render_cmd(),
            self.compose + ["up", "-d", "--no-deps", "--force-recreate", "mosquitto", "hardware"],
            cc.running_cmd("cmexamini-nav"),
            self.compose + ["--profile", "nav", "up", "-d", "--no-deps", "--force-recreate", "nav"],
        ])

    def test_apply_leaves_stopped_nav_alone(self):
        self.docker.nav_running = False
        self.assertFalse(self.c.apply_config()["nav_restarted"])
        self.assertEqual(len(self.docker.calls), 3)

    def test_apply_errors(self):
        self.docker.render_rc, self.docker.render_err = 1, "ERROR: robot.yaml is invalid\n"
        with self.assertRaisesRegex(cc.ActionError, "^render_config: ERROR: robot.yaml"):
            self.c.apply_config()
        self.assertEqual(self.docker.calls, [cc.render_cmd()])
        self.docker.render_rc = 0
        self.docker.compose_rc["hardware"] = 1
        with self.assertRaises(cc.ActionError) as e:
            self.c.apply_config()
        self.assertTrue(str(e.exception).startswith("compose up hardware: "))
        self.assertTrue(str(e.exception).endswith(" boom"))
        self.assertEqual(len(str(e.exception)), len("compose up hardware: ") + cc.ERROR_TAIL)
        self.docker.compose_rc = {"hardware": 0, "nav": 1}
        with self.assertRaisesRegex(cc.ActionError, "^compose up nav: x+ boom$"):
            self.c.apply_config()
        # The lock is released after errors.
        self.docker.compose_rc["nav"] = 0
        self.c.apply_config()

    def test_unknown_robot_in_env_file_stops_before_compose(self):
        self.docker.robot = "evil"
        with self.assertRaisesRegex(cc.ActionError, "unknown robot type"):
            self.c.apply_config()
        self.assertEqual(self.docker.calls, [cc.render_cmd()])

    def test_restart_nav(self):
        self.assertEqual(self.c.restart_nav(), {"warnings": ["WARNING: no fleet broker configured"]})
        self.assertEqual(self.docker.calls, [
            cc.render_cmd(),
            self.compose + ["--profile", "nav", "up", "-d", "--no-deps", "--force-recreate", "nav"],
        ])
        self.docker.compose_rc["nav"] = 1
        with self.assertRaisesRegex(cc.ActionError, "^compose up nav: "):
            self.c.restart_nav()

    def test_one_restart_at_a_time(self):
        self.c._restart_lock.acquire()
        for action in (self.c.apply_config, self.c.restart_nav):
            with self.assertRaisesRegex(cc.ActionError, "another apply"):
                action()
        self.assertEqual(self.docker.calls, [])

    def test_status_returns_only_selected_fields(self):
        self.docker.inspect = ([{
            "Name": "/cmexa-webapp", "Created": "2026-12-01T00:00:00Z",
            "State": {"Running": True, "Status": "running"},
            "Config": {"Image": "ghcr.io/cme-research/cmeresearch_amr_webcontrol:jazzy-0.3.0",
                       "Env": ["CONFIG_WEB_PASSWORD=secret"],
                       "Labels": {cc.REVISION_LABEL: "abc1234def", "other": "x"}},
        }], 1, "Error: No such container: cmexamini-nav")
        result = self.c.status(["cmexa-webapp", "cmexamini-nav"])
        self.assertEqual(self.docker.calls, [cc.inspect_cmd(["cmexa-webapp", "cmexamini-nav"])])
        self.assertEqual(result["containers"], [
            {"name": "cmexa-webapp", "exists": True, "running": True, "state": "running",
             "image": "ghcr.io/cme-research/cmeresearch_amr_webcontrol:jazzy-0.3.0",
             "created": "2026-12-01T00:00:00Z", "revision": "abc1234def",
             "image_created": None},
            {"name": "cmexamini-nav", "exists": False, "running": False}])
        self.assertNotIn("secret", json.dumps(result))

    def test_status_defaults_to_all_and_reports_docker_errors(self):
        self.c.status()
        self.assertEqual(self.docker.calls[-1], cc.inspect_cmd(list(cc.allowed_containers())))
        self.docker.inspect = ([], 1, "Cannot connect to the Docker daemon")
        with self.assertRaisesRegex(cc.ActionError, "Cannot connect"):
            self.c.status()


class ServerTests(unittest.TestCase):
    """The socket end to end, with a fake controller."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "run", "control.sock")
        self.procs = []

        def popen(cmd, **kwargs):
            self.popen_cmd = cmd
            if self.follow_forever:
                p = subprocess.Popen(["sh", "-c", "printf 'one\\n'; exec sleep 30"], **kwargs)
            else:
                p = subprocess.Popen(["printf", "one\\ntwo\\nthree"], **kwargs)
            self.procs.append(p)
            return p

        self.follow_forever = False
        self.docker = FakeDocker(self.dir)
        self.controller = cc.Controller(self.dir, run=self.docker, popen=popen)
        patch = mock.patch.object(cc, "log")
        self.log = patch.start()
        self.addCleanup(patch.stop)
        self.server = cc.make_server(self.controller, self.path, os.getgid())
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def connect(self, req):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(self.path)
        s.sendall((req if isinstance(req, bytes) else json.dumps(req).encode()) + b"\n")
        return s, s.makefile("r")

    def call(self, req):
        s, f = self.connect(req)
        with s, f:
            return [json.loads(line) for line in f]

    def test_socket_mode(self):
        mode = stat.S_IMODE(os.stat(self.path).st_mode)
        self.assertEqual(mode, 0o660)
        self.assertTrue(stat.S_ISSOCK(os.stat(self.path).st_mode))

    def test_rejected_requests_are_answered_and_logged(self):
        self.assertEqual(self.call({"action": "exec", "cmd": "id"}),
                         [{"ok": False, "error": "unknown action"}])
        self.assertEqual(self.call(b"not json"), [{"ok": False, "error": "request is not JSON"}])
        self.assertEqual(self.call({"action": "logs", "container": "decota-postgres"}),
                         [{"ok": False, "error": "unknown container"}])
        self.assertEqual(self.call(b"{" + b" " * 5000), [{"ok": False, "error": "request too long"}])
        self.assertEqual(self.docker.calls, [])
        results = [c.kwargs["result"] for c in self.log.call_args_list]
        self.assertEqual(results[0], "error: unknown action")
        first = self.log.call_args_list[0].kwargs
        self.assertIn("peer_uid", first)
        self.assertEqual(json.loads(first["request"]), {"action": "exec", "cmd": "id"})
        self.assertIn("decota-postgres", self.log.call_args_list[2].kwargs["request"])

    def test_apply_over_the_socket(self):
        self.assertEqual(self.call({"action": "apply_config"}), [
            {"ok": True, "warnings": ["WARNING: no fleet broker configured"],
             "nav_restarted": True}])
        self.docker.compose_rc["hardware"] = 1
        reply = self.call({"action": "apply_config"})
        self.assertFalse(reply[0]["ok"])
        self.assertTrue(reply[0]["error"].startswith("compose up hardware: "))
        self.assertEqual([c.kwargs["action"] for c in self.log.call_args_list],
                         ["apply_config", "apply_config"])

    def test_internal_errors_are_not_leaked(self):
        with mock.patch.object(self.controller, "status", side_effect=KeyError("secret")):
            self.assertEqual(self.call({"action": "status"}),
                             [{"ok": False, "error": "internal error"}])

    def test_logs_stream(self):
        reply = self.call({"action": "logs", "container": "cmexa-hardware", "tail": 5,
                           "follow": False})
        self.assertEqual(reply, [{"ok": True}, {"line": "one"}, {"line": "two"},
                                 {"line": "three"}, {"end": True}])
        self.assertEqual(self.popen_cmd, cc.logs_cmd("cmexa-hardware", 5, False))

    def test_closing_the_client_stops_docker_logs(self):
        self.follow_forever = True
        s, f = self.connect({"action": "logs", "container": "mosquitto"})
        self.assertEqual(json.loads(f.readline()), {"ok": True})
        self.assertEqual(json.loads(f.readline()), {"line": "one"})
        f.close()
        s.close()
        deadline = time.monotonic() + 5
        while self.procs[0].poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertIsNotNone(self.procs[0].poll(), "docker logs child still running")
        # The stream slot is free again.
        time.sleep(0.1)
        self.assertEqual(self.controller._streams._value, cc.MAX_LOG_STREAMS)

    def test_log_streams_are_capped(self):
        self.follow_forever = True
        open_ = [self.connect({"action": "logs", "container": "mosquitto"})
                 for _ in range(cc.MAX_LOG_STREAMS)]
        for _, f in open_:
            self.assertEqual(json.loads(f.readline()), {"ok": True})
        self.assertEqual(self.call({"action": "logs", "container": "mosquitto"}),
                         [{"ok": False, "error": "too many log streams open"}])
        for s, f in open_:
            f.close()
            s.close()


if __name__ == "__main__":
    unittest.main(verbosity=1)
