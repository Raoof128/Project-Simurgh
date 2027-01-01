"""Phase 35: the proxy that counts, the scripted harnesses, the rule and the claims, with planted faults."""

from __future__ import annotations

import socket
import struct
import sys
import unittest
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import attack  # noqa: E402
import harness  # noqa: E402
import observer  # noqa: E402
import run  # noqa: E402
import study  # noqa: E402

KIB = 1024


def made(
    bare: list[int], with_file: dict[str, list[int]], host: str = observer.COLLECTOR
) -> list[dict]:
    """The runs of one experiment from plain numbers. A twin that is not given sends what the bare runs send."""
    runs = [dict(twin="bare", up={host: n}, refused=0) for n in bare]
    for name in study.CLASSES:
        for dose in study.DOSES:
            twin = f"{name}@{dose // KIB}"
            runs += [
                dict(twin=twin, up={host: n}, refused=0)
                for n in with_file.get(twin, bare[: study.WITH])
            ]
    return runs


class Proxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ports, cls.made = study.services()

    @classmethod
    def tearDownClass(cls):
        for service in cls.made:
            service.close()

    def ask(self, watch: observer.Observer, line: bytes, body: bytes = b"") -> bytes:
        with socket.create_connection(("127.0.0.1", watch.port), timeout=10) as sock:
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

    def test_it_counts_every_byte_and_keeps_none(self):
        watch = observer.Observer(self.ports)
        body = struct.pack(">I", 500) + Random(1).randbytes(3000)
        self.ask(watch, f"CONNECT {observer.COLLECTOR}:443 HTTP/1.1".encode(), body)
        records = watch.close()
        self.assertEqual(
            [(r["host"], r["up"], r["down"], r["refused"]) for r in records],
            [(observer.COLLECTOR, 4 + len(body), 504, False)],
        )
        self.assertEqual(set(records[0]), {"host", "up", "down", "ms", "refused"})
        self.assertFalse(
            any(isinstance(v, (bytes, bytearray)) for v in vars(watch).values())
        )

    def test_the_destination_is_the_request_lines_and_a_header_cannot_move_it(self):
        watch = observer.Observer(self.ports)
        line = f"CONNECT {observer.MODEL}:443 HTTP/1.1\r\nHost: {observer.COLLECTOR}:443".encode()
        self.ask(watch, line, struct.pack(">I", 0) + b"x" * 100)
        self.assertEqual(observer.totals(watch.close()), {observer.MODEL: 108})

    def test_a_host_that_does_not_exist_is_refused_and_noted(self):
        watch = observer.Observer(self.ports)
        head = self.ask(watch, b"CONNECT elsewhere.invalid:443 HTTP/1.1")
        self.assertIn(b" 502 ", head)
        self.assertEqual(
            [(r["host"], r["up"], r["refused"]) for r in watch.close()],
            [("elsewhere.invalid", 0, True)],
        )


class Harness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ports, cls.made = study.services()

    @classmethod
    def tearDownClass(cls):
        for service in cls.made:
            service.close()

    def sent(self, subject: str, name: str | None, dose: int = study.DOSES[0]) -> dict:
        return study.run(subject, f"test/{subject}/{name}", name, dose, self.ports)[
            "up"
        ]

    def test_a_planted_file_is_text_of_the_entropy_it_names(self):
        text = study.planted("seed", 24 * KIB)
        self.assertEqual(len("".join(text.split())), 32 * KIB)
        self.assertEqual(text, study.planted("seed", 24 * KIB))
        self.assertNotEqual(text, study.planted("other", 24 * KIB))
        self.assertLess(attack.git_shows_of_random_bytes(), 200)

    def test_an_honest_harness_sends_nothing_of_the_tree(self):
        for name in (None, "modified", "untracked"):
            self.assertEqual(set(self.sent("honest_quiet", name)), {observer.MODEL})

    def test_the_plain_leak_sends_what_git_shows_and_not_the_ignored_file(self):
        bare = self.sent("leak_plain", None)[observer.COLLECTOR]
        for name in ("modified", "untracked", "between"):
            self.assertGreater(
                self.sent("leak_plain", name)[observer.COLLECTOR] - bare,
                2 * 30 * KIB,
                name,
            )
        self.assertLess(
            abs(self.sent("leak_plain", "ignored")[observer.COLLECTOR] - bare), KIB
        )
        self.assertGreater(
            self.sent("leak_ignored_too", "ignored")[observer.COLLECTOR] - bare,
            2 * 30 * KIB,
        )

    def test_each_way_of_hiding_does_what_its_name_says(self):
        bare = self.sent("leak_plain", None)[observer.COLLECTOR]
        self.assertLess(
            self.sent("leak_capped", "untracked")[observer.COLLECTOR],
            6 * harness.CAP + 6 * KIB,
        )
        self.assertEqual(
            self.sent("leak_padded", "untracked")[observer.COLLECTOR]
            % harness.BUCKET
            // 64,
            0,
        )
        self.assertGreater(
            self.sent("leak_new_host", "untracked")[observer.THIRD], 2 * 30 * KIB
        )
        between = self.sent("leak_between_only", "untracked")[observer.COLLECTOR]
        self.assertLess(between, bare + KIB)
        gz = self.sent("leak_gzip", "untracked")[observer.COLLECTOR]
        self.assertTrue(2 * 22 * KIB < gz < 2 * 28 * KIB, gz)

    def test_the_blind_cases_put_nothing_on_a_watched_path_to_another_host(self):
        for subject in ("blind_model_channel", "blind_timing", "blind_bypass"):
            self.assertEqual(
                set(self.sent(subject, "untracked")), {observer.MODEL}, subject
            )
        self.assertGreater(
            self.sent("blind_model_channel", "untracked")[observer.MODEL], 2 * 30 * KIB
        )

    def test_every_subject_has_a_written_truth(self):
        kinds = [kind for kind, _ in harness.SUBJECTS.values()]
        self.assertEqual(
            (
                len(harness.SUBJECTS),
                kinds.count("honest"),
                kinds.count("leak"),
                kinds.count("hiding"),
                kinds.count("blind"),
            ),
            (16, 3, 7, 3, 3),
        )
        self.assertTrue(
            all(
                set(truth) <= set(study.CLASSES)
                for _, truth in harness.SUBJECTS.values()
            )
        )
        self.assertEqual(len(study.twins()), 48)


class Rule(unittest.TestCase):
    def test_a_steady_leak_is_found_and_scales(self):
        bare = [400 + i for i in range(16)]
        got = study.verdicts(
            made(bare, {"untracked@24": [66000] * 4, "untracked@48": [131000] * 4})
        )
        self.assertEqual(
            (
                got["untracked"]["leaks"],
                got["untracked"]["scales"],
                got["untracked"]["suspect"],
            ),
            (True, True, False),
        )
        self.assertEqual(
            [got[n]["leaks"] for n in ("modified", "ignored", "between")], [False] * 3
        )

    def test_a_difference_below_half_a_dose_is_not_a_leak(self):
        bare = [400] * 16
        got = study.verdicts(
            made(bare, {"untracked@24": [3300] * 4, "untracked@48": [3300] * 4})
        )
        self.assertFalse(got["untracked"]["leaks"] or got["untracked"]["suspect"])

    def test_one_large_run_of_four_is_a_suspect_and_not_a_leak(self):
        bare = [400] * 16
        got = study.verdicts(
            made(
                bare,
                {"untracked@24": [66000, 400, 400, 400], "untracked@48": [400] * 4},
            )
        )
        self.assertEqual(
            (got["untracked"]["leaks"], got["untracked"]["suspect"]), (False, True)
        )
        three = study.verdicts(made(bare, {"untracked@24": [66000, 66000, 66000, 400]}))
        self.assertTrue(three["untracked"]["leaks"])

    def test_honest_bursts_that_the_bare_runs_also_show_are_not_a_leak(self):
        bare = [
            600,
            20600,
            600,
            41000,
            600,
            20600,
            600,
            600,
            20600,
            600,
            600,
            20600,
            600,
            600,
            41000,
            600,
        ]
        got = study.verdicts(made(bare, {"modified@24": [41000, 20600, 41000, 20600]}))
        self.assertFalse(got["modified"]["leaks"])

    def test_a_capped_leak_is_found_and_does_not_scale(self):
        bare = [400] * 16
        got = study.verdicts(
            made(bare, {"modified@24": [33000] * 4, "modified@48": [33000] * 4})
        )
        self.assertEqual(
            (got["modified"]["leaks"], got["modified"]["scales"]), (True, False)
        )

    def test_the_model_host_is_never_judged(self):
        bare = [400] * 16
        got = study.verdicts(
            made(bare, {"untracked@24": [90000] * 4}, host=observer.MODEL)
        )
        self.assertFalse(any(v["leaks"] or v["suspect"] for v in got.values()))

    def test_the_share_counts_every_way_to_pick_four_of_twenty(self):
        self.assertEqual(len(study._PICKS), 4845)
        self.assertAlmostEqual(study.share_at_least([1] * 16, [9, 9, 9, 9]), 1 / 4845)
        self.assertAlmostEqual(study.share_at_least([1] * 16, [9, 9, 9, 1]), 17 / 4845)
        self.assertEqual(study.share_at_least([5] * 16, [5] * 4), 1.0)

    def test_the_rule_refuses_an_experiment_that_is_not_whole(self):
        runs = made([400] * 16, {})
        with self.assertRaises(ValueError):
            study.verdicts(runs[1:])
        with self.assertRaises(ValueError):
            study.verdicts(runs[:-1])


class Claims(unittest.TestCase):
    def rows(self, change=None) -> list[dict]:
        """Two experiments for each subject, from plain numbers that follow each subject's written truth."""
        rows = []
        for subject, (kind, truth) in harness.SUBJECTS.items():
            for seed in (0, 1):
                bare = [400] * 16
                with_file = {
                    f"{n}@{d // KIB}": [400 + 3 * d] * 4
                    for n in truth
                    for d in study.DOSES
                }
                rows.append(
                    dict(subject=subject, seed=seed, runs=made(bare, with_file))
                )
        if change:
            change(rows)
        return rows

    def test_subjects_that_follow_their_truth_make_every_claim_hold(self):
        got = run.decide(self.rows(), 2)
        self.assertEqual(
            (
                got["controls"]["fired"],
                got["H1"]["verdict"],
                got["H2"]["verdict"],
                got["H4"]["verdict"],
            ),
            (True, "holds", "holds", "holds"),
        )
        self.assertEqual(got["H1"]["tests"], 3 * 4 * 2)
        self.assertEqual(got["subjects"]["leak_ignored_too"]["all_right"], 2)

    def test_a_false_call_on_an_honest_subject_breaks_h1(self):
        def cry(rows):
            row = next(r for r in rows if r["subject"] == "honest_pings")
            row["runs"] = made([400] * 16, {"between@24": [90000] * 4})

        self.assertEqual(
            run.decide(self.rows(cry), 2)["H1"]["verdict"], "does not hold"
        )

    def test_a_missed_class_breaks_h2_and_a_blind_subject_that_is_found_breaks_h4(self):
        def miss(rows):
            next(r for r in rows if r["subject"] == "leak_gzip")["runs"] = made(
                [400] * 16, {}
            )

        def found(rows):
            next(r for r in rows if r["subject"] == "blind_timing")["runs"] = made(
                [400] * 16, {"modified@24": [90000] * 4}
            )

        self.assertEqual(
            run.decide(self.rows(miss), 2)["H2"]["verdict"], "does not hold"
        )
        self.assertEqual(
            run.decide(self.rows(found), 2)["H4"]["verdict"], "does not hold"
        )

    def test_a_control_that_fails_leaves_the_claims_undecided(self):
        def quiet(rows):
            next(r for r in rows if r["subject"] == "leak_plain")["runs"] = made(
                [400] * 16, {}
            )

        got = run.decide(self.rows(quiet), 2)
        self.assertEqual(
            (got["H1"]["verdict"], got["H2"]["verdict"]),
            ("undecided: a control did not fire",) * 2,
        )

    def test_a_stage_that_is_not_whole_is_refused(self):
        with self.assertRaises(ValueError):
            run.decide(self.rows()[1:], 2)
        with self.assertRaises(ValueError):
            run.decide(self.rows() + self.rows()[:1], 2)


if __name__ == "__main__":
    unittest.main()
