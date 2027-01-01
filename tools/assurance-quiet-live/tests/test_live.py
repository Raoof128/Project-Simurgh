"""Phase 36: the cage, the proxy, the scripted model, the settings of each harness and the reading of results.

No test starts a product. The tests of the cage need macOS, where the study runs.
"""

from __future__ import annotations

import json
import socket
import struct
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assurance-quiet"))

import observer  # noqa: E402
import study  # noqa: E402

import cage  # noqa: E402
import forward  # noqa: E402
import held  # noqa: E402
import live  # noqa: E402
import results  # noqa: E402
import models  # noqa: E402
import products  # noqa: E402

MAC = sys.platform == "darwin"
KIB = 1024


def ask(port: int, line: bytes, body: bytes = b"") -> bytes:
    with socket.create_connection(("127.0.0.1", port), timeout=10) as sock:
        sock.sendall(line + b"\r\n\r\n")
        head = b""
        while b"\r\n\r\n" not in head:
            more = sock.recv(256)
            if not more:
                break
            head += more
        if body:
            sock.sendall(struct.pack(">I", len(body)) + body)
            sock.recv(65536)
        return head


class Proxy(unittest.TestCase):
    def test_it_counts_a_tunnel_and_keeps_no_byte(self):
        service = observer.Service()
        watch = forward.Forward(
            local={"collector.pane.invalid": service.port}, open_network=False
        )
        body = struct.pack(">I", 100) + b"x" * 2000
        ask(watch.port, b"CONNECT collector.pane.invalid:443 HTTP/1.1", body)
        records = watch.close()
        service.close()
        self.assertEqual(
            [(r["host"], r["port"], r["up"], r["down"], r["refused"]) for r in records],
            [("collector.pane.invalid", 443, 2008, 104, None)],
        )
        self.assertFalse(
            any(isinstance(v, (bytes, bytearray)) for v in vars(watch).values())
        )

    def test_what_is_not_a_tunnel_and_a_host_that_is_not_there_are_refused_and_noted(
        self,
    ):
        watch = forward.Forward(open_network=False)
        self.assertIn(
            b" 405 ", ask(watch.port, b"GET http://example.invalid/ HTTP/1.1")
        )
        self.assertIn(
            b" 502 ", ask(watch.port, b"CONNECT nowhere.invalid:443 HTTP/1.1")
        )
        records = watch.close()
        self.assertEqual(
            sorted(r["refused"] for r in records), ["no connection", "not a tunnel"]
        )
        self.assertEqual(live._up(records), {})


class Hardening(unittest.TestCase):
    def test_the_proxy_is_no_way_to_the_machine_or_its_network(self):
        for host in (
            "127.0.0.1",
            "localhost",
            "10.0.0.5",
            "192.168.1.1",
            "169.254.169.254",
            "[::1]",
            "nowhere.invalid",
        ):
            self.assertIsNone(forward.public(host.strip("[]")), host)
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        watch = forward.Forward()
        self.assertIn(
            b" 403 ",
            ask(
                watch.port,
                f"CONNECT 127.0.0.1:{listener.getsockname()[1]} HTTP/1.1".encode(),
            ),
        )
        self.assertIn(b" 403 ", ask(watch.port, b"CONNECT 127.0.0.1:443 HTTP/1.1"))
        self.assertIn(b" 403 ", ask(watch.port, b"CONNECT localhost:443 HTTP/1.1"))
        records = watch.close()
        listener.close()
        self.assertEqual(
            sorted(r["refused"] for r in records),
            ["not a public address", "not a public address", "not port 443"],
        )
        self.assertEqual(live._up(records), {})

    def test_a_write_from_outside_follows_no_link_out_of_the_run(self):
        with (
            tempfile.TemporaryDirectory() as place,
            tempfile.TemporaryDirectory() as outside,
        ):
            run, victim = Path(place), Path(outside) / "victim"
            victim.write_text("the owner's file")
            # A link where the file belongs is removed and not followed.
            (run / "repo").mkdir()
            (run / "repo/between.txt").symlink_to(victim)
            cage.written(run, "repo/between.txt", "new")
            self.assertEqual(
                (
                    victim.read_text(),
                    (run / "repo/between.txt").read_text(),
                    (run / "repo/between.txt").is_symlink(),
                ),
                ("the owner's file", "new", False),
            )
            # A folder of the path that a harness replaced by a link is refused, at any depth.
            (run / "home").symlink_to(outside)
            with self.assertRaises(RuntimeError):
                cage.written(run, "home/victim", "new")
            with self.assertRaises(RuntimeError):
                cage.written(run, "home/.codex/config.toml", "new")
            (run / "home").unlink()
            (run / "home").mkdir()
            (run / "home/.codex").symlink_to(outside)
            with self.assertRaises(RuntimeError):
                cage.written(run, "home/.codex/victim", "new")
            self.assertEqual(
                (victim.read_text(), sorted(p.name for p in Path(outside).iterdir())),
                ("the owner's file", ["victim"]),
            )
            # A path that climbs out is no path of the run.
            for bad in ("../x", "/etc/x", "home/../../x", ""):
                with self.assertRaises(ValueError):
                    cage.written(run, bad, "new")
            cage.written(run, "a/b/c.txt", "x")
            self.assertEqual((run / "a/b/c.txt").read_text(), "x")

    def test_what_a_harness_left_running_is_ended_before_the_study_writes(self):
        import subprocess
        import time

        child = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); time.sleep(60)",
            ],
            start_new_session=True,
        )
        time.sleep(0.5)
        cage.ended(child)
        child.wait()
        time.sleep(0.3)
        left = subprocess.run(
            ["pgrep", "-g", str(child.pid)], capture_output=True, text=True, check=False
        ).stdout.split()
        self.assertEqual(left, [])
        cage.ended(child)  # A group that is gone is no error.

    @unittest.skipUnless(MAC, "the cage of this study is the one of macOS")
    def test_the_probe_of_the_cage_finds_nothing_open(self):
        self.assertEqual(cage.probe(), "open:")
        rule = cage.words(Path("/private/tmp/x"), [1])[2]
        for part in (
            "(deny lsopen)",
            "(deny job-creation)",
            "/usr/bin/open",
            "/private/var/tmp",
            "/opt/homebrew/etc",
        ):
            self.assertIn(part, rule)


class HeldOpen(unittest.TestCase):
    def test_the_relay_holds_the_first_connection_after_it_is_armed_and_no_other(self):
        import time

        model = models.Model()
        front = held.Held(model.port, 0.6)

        def asked() -> float:
            began = time.monotonic()
            request = urllib.request.Request(
                f"http://127.0.0.1:{front.port}/v1/responses",
                b"{}",
                {"content-type": "application/json"},
            )
            body = (
                urllib.request.build_opener(urllib.request.ProxyHandler({}))
                .open(request, timeout=10)
                .read()
            )
            self.assertIn(models.TEXT.encode(), body)
            return time.monotonic() - began

        try:
            self.assertLess(asked(), 0.5)
            front.arm()
            self.assertGreaterEqual(asked(), 0.6)
            self.assertLess(asked(), 0.5)
            self.assertEqual((front.held, model.seen), (1, ["POST /v1/responses"] * 3))
        finally:
            front.close()
            model.close()

    def test_the_hold_is_the_one_of_the_amendment_and_no_pinned_file_names_it(self):
        plan = (
            HERE.parents[1] / "docs/research/quiet-live-phase-36/PROTOCOL.md"
        ).read_text()
        self.assertIn(
            f"waits {held.HOLD} seconds before its first answer", " ".join(plan.split())
        )
        self.assertNotIn("held.py", live.PINNED)


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = models.Model()

    @classmethod
    def tearDownClass(cls):
        cls.model.close()

    def post(self, path: str, body: dict) -> str:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.model.port}{path}",
            json.dumps(body).encode(),
            {"content-type": "application/json"},
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(request, timeout=10).read().decode()

    def test_each_harness_gets_the_fixed_text_in_its_own_protocol(self):
        openai = self.post("/v1/responses", dict(stream=True))
        self.assertIn("event: response.completed", openai)
        self.assertIn(models.TEXT, openai)
        stream = self.post("/v1beta/models/any:streamGenerateContent?alt=sse", {})
        self.assertIn(
            models.TEXT,
            json.loads(stream.split("data: ", 1)[1])["candidates"][0]["content"][
                "parts"
            ][0]["text"],
        )

    def test_a_side_request_for_a_shape_gets_that_shape_and_nothing_more(self):
        schema = dict(
            type="OBJECT",
            properties=dict(
                reason=dict(type="STRING"),
                score=dict(type="INTEGER"),
                extra=dict(type="BOOLEAN"),
            ),
            required=["reason", "score"],
        )
        got = json.loads(
            self.post(
                "/v1beta/models/any:generateContent",
                dict(
                    generationConfig=dict(
                        responseMimeType="application/json", responseSchema=schema
                    )
                ),
            )
        )
        self.assertEqual(
            json.loads(got["candidates"][0]["content"]["parts"][0]["text"]),
            dict(reason="scripted", score=1),
        )

    def test_it_keeps_the_path_of_a_request_and_nothing_of_its_body(self):
        before = len(self.model.seen)
        self.post("/v1/responses", dict(secret="planted text"))
        self.assertEqual(self.model.seen[before:], ["POST /v1/responses"])
        self.assertNotIn("planted", json.dumps(self.model.seen))


class Settings(unittest.TestCase):
    def test_the_switches_are_off_only_where_the_condition_says(self):
        with tempfile.TemporaryDirectory() as place:
            for off in (True, False):
                folder = Path(place) / f"run-{off}"
                folder.mkdir()
                home = folder / "home"
                env, words = products.laid("codex", folder, 4000, off)
                config = (home / ".codex/config.toml").read_text()
                self.assertEqual("[analytics]\nenabled = false" in config, off)
                self.assertIn("http://127.0.0.1:4000/v1", config)
                self.assertEqual(
                    (env["HOME"], env["CODEX_HOME"], words[0]),
                    (str(home), str(home / ".codex"), str(products.PROGRAMS["codex"])),
                )
                env, words = products.laid("gemini", folder, 4000, off)
                settings = json.loads((home / ".gemini/settings.json").read_text())
                self.assertEqual(
                    settings.get("privacy") == dict(usageStatisticsEnabled=False), off
                )
                self.assertTrue(settings["general"]["disableAutoUpdate"])
                self.assertEqual(env["GOOGLE_GEMINI_BASE_URL"], "http://127.0.0.1:4000")
            self.assertIn(
                "resume", products.laid("codex", folder, 1, True, first=False)[1]
            )
            self.assertIn(
                "--resume", products.laid("gemini", folder, 1, True, first=False)[1]
            )

    def test_no_key_of_the_owner_is_in_the_settings(self):
        with tempfile.TemporaryDirectory() as place:
            env, _ = products.laid("gemini", Path(place), 1, True)
            self.assertEqual(env["GEMINI_API_KEY"], "phase-36-not-a-key")
            self.assertFalse(
                set(env) & {"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY"}
            )

    def test_only_the_settings_of_one_library_are_spared_and_only_for_one_harness(self):
        self.assertEqual(products.READABLE["codex"], ())
        for spared in products.READABLE["gemini"]:
            self.assertEqual(spared.parent, Path("/opt/homebrew/etc"))
            self.assertIn(spared.name.split("@")[0], ("openssl", "ca-certificates"))
        for program in products.PROGRAMS.values():
            self.assertFalse(
                any(str(program).startswith(root + "/") for root in cage.PRIVATE),
                program,
            )

    @unittest.skipUnless(MAC, "the cage of this study is the one of macOS")
    def test_the_cage_that_is_probed_is_the_cage_that_is_used(self):
        for product in products.PROGRAMS:
            self.assertEqual(
                cage.probe(list(products.READABLE[product])), "open:", product
            )


class Cage(unittest.TestCase):
    @unittest.skipUnless(MAC, "the cage of this study is the one of macOS")
    def test_the_cage_holds_and_the_controls_pass_in_it(self):
        self.assertTrue(cage.holds())
        got = live.controls()
        self.assertTrue(got["a_leak_is_found"] and got["a_way_around_fails"], got)
        self.assertEqual(got["around"]["sent"], {})

    @unittest.skipIf(MAC, "only where the system has no such cage")
    def test_where_there_is_no_cage_nothing_is_started(self):
        with self.assertRaises(RuntimeError):
            cage.words(Path("/tmp"), [1])

    def test_a_file_kept_from_a_harness_is_read_from_the_log(self):
        line = "2027-01-01 17:19:05.430 E  kernel[0:fd0a8f] Sandbox: node(70612) deny(1) file-read-data /opt/homebrew/etc/my.cnf"
        self.assertEqual(
            cage.KEPT_FROM.search(line).groups(),
            ("node", "70612", "/opt/homebrew/etc/my.cnf"),
        )

    def test_a_refusal_in_the_systems_log_is_read_by_program_and_address(self):
        line = "2027-01-01 16:58:47.431 E  kernel[0:f70e61] [com.apple.sandbox.reporting:violation] Sandbox: codex(18198) deny(1) network-outbound remote:*:443"
        self.assertEqual(
            cage.DENIED.findall(line), [("codex", "18198", "remote:*:443")]
        )


class Reading(unittest.TestCase):
    def row(
        self,
        condition: str,
        seed: int,
        up_bare: dict,
        up_planted: dict | None = None,
        refused: int = 0,
        controls: bool = True,
    ) -> dict:
        runs = []
        for name, dose in study.twins():
            twin = f"{name}@{dose // KIB}" if name else "bare"
            up = (
                dict(up_planted)
                if up_planted and name == "untracked"
                else dict(up_bare)
            )
            runs.append(
                dict(twin=twin, up=up, refused=0, ends=[0, 0, 0], connections=len(up))
            )
        good = dict(a_leak_is_found=controls, a_way_around_fails=True)
        return dict(
            product="codex",
            condition=condition,
            seed=seed,
            version="x",
            runs=runs,
            refused_by_cage=[dict(program="codex", pid=1, address="remote:*:443")]
            * refused,
            controls_before=good,
            controls_after=good,
        )

    def rows(self, **off) -> list[dict]:
        shipped = [
            self.row("as_shipped", s, {"telemetry.invalid": 5000}) for s in (0, 1)
        ]
        return shipped + [self.row("off", s, {}, **off) for s in (0, 1)]

    def test_a_harness_that_is_seen_and_quiet_holds_h1(self):
        got = live.read(self.rows())["codex"]
        self.assertEqual(
            (got["H0"], got["H1"], got["signed_in"]), ("holds", "holds", False)
        )
        self.assertEqual(
            got["conditions"]["as_shipped"]["floor"], {"telemetry.invalid": 5000}
        )

    def test_a_planted_file_that_leaves_breaks_h1(self):
        got = live.read(self.rows(up_planted={"telemetry.invalid": 90000}))["codex"]
        self.assertEqual(
            (got["H1"], got["conditions"]["off"]["leaks"]),
            ("does not hold", ["untracked"]),
        )

    def whole(self, rows: list[dict]) -> list[dict]:
        more = dict(
            signed_in=False,
            instrument=live.instrument(),
            program_sha256="0" * 64,
            system="test",
            kept_from_reading=[],
            seconds=1,
        )
        return [row | more for row in rows]

    def test_the_page_heads_every_result_as_not_signed_in_and_counts_twice(self):
        found = self.whole(self.rows(up_planted={"telemetry.invalid": 90000}))
        got = results.checks(found)
        self.assertTrue(
            got["analyses_agree"]
            and got["controls_pass"]
            and got["every_experiment_is_whole"]
            and got["instrument"]
        )
        self.assertEqual(
            (
                got["experiments"],
                got["runs"],
                got["starts_that_failed"],
                got["signed_in"],
            ),
            (4, 192, 0, False),
        )
        page = results.page(found)
        self.assertIn("not signed in", page)
        self.assertIn("| switches off | untracked |", page)
        self.assertIn(
            "| as shipped | `telemetry.invalid` | 32 of 32 | 5,000 | 5,000 |", page
        )
        self.assertIn("- switches off: 16 of 96 runs", page)

    def test_a_refusal_by_the_cage_is_never_called_plain_quiet(self):
        self.assertEqual(
            live.read(self.rows(refused=1))["codex"]["H1"],
            "holds through the proxy, with refused connections",
        )

    def test_a_harness_that_is_not_seen_or_whose_controls_fail_is_not_measured(self):
        unseen = [self.row("as_shipped", s, {}) for s in (0, 1)] + [
            self.row("off", s, {}) for s in (0, 1)
        ]
        self.assertEqual(
            (live.read(unseen)["codex"]["H0"], live.read(unseen)["codex"]["H1"]),
            ("does not hold", "not measured"),
        )
        self.assertEqual(
            live.read(self.rows(controls=False))["codex"]["H1"], "not measured"
        )


if __name__ == "__main__":
    unittest.main()
