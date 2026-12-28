"""Phase 31 on a small made-up day: the signature, the host's rules, the seats and the faults a check has to find."""

import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import ed25519  # noqa: E402
import evidence  # noqa: E402
import host  # noqa: E402
import probe  # noqa: E402
import recount  # noqa: E402
import seats  # noqa: E402
import study  # noqa: E402


def setUpModule():
    global RUN
    RUN = study.run()


def one(kind: str, index: int = 0) -> dict:
    return next(s for s in seats.every() if (s["kind"], s["index"]) == (kind, index))


class Signature(unittest.TestCase):
    def test_the_first_vector_of_rfc_8032(self):
        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
        )
        public = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
        signature = (
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        self.assertEqual(ed25519.public(seed).hex(), public)
        self.assertEqual(ed25519.sign(seed, b"").hex(), signature)
        self.assertTrue(
            ed25519.verify(bytes.fromhex(public), b"", bytes.fromhex(signature))
        )

    def test_a_changed_message_key_or_signature_is_refused(self):
        seed, other = b"a" * 32, b"b" * 32
        sig = ed25519.sign(seed, b"one request")
        self.assertTrue(ed25519.verify(ed25519.public(seed), b"one request", sig))
        self.assertFalse(ed25519.verify(ed25519.public(seed), b"another request", sig))
        self.assertFalse(ed25519.verify(ed25519.public(other), b"one request", sig))
        self.assertFalse(
            ed25519.verify(ed25519.public(seed), b"one request", sig[:-1] + b"\x00")
        )
        self.assertFalse(ed25519.verify(b"short", b"one request", sig))


class Seats(unittest.TestCase):
    def test_fourteen_kinds_of_eight_seats_that_are_the_same_each_time(self):
        made = seats.every()
        self.assertEqual(len(made), 112)
        self.assertEqual({s["kind"] for s in made}, set(seats.KINDS))
        self.assertEqual(len(seats.KINDS), 14)
        self.assertEqual(made, seats.every())
        self.assertTrue(all(len(s["requests"]) <= 150 for s in made))
        self.assertEqual(sum(s["abusive"] for s in made), 48)

    def test_a_key_belongs_to_one_seat_on_one_device(self):
        keys = [
            seats.key(s, d)[1] for s in seats.every() for d in range(len(s["devices"]))
        ]
        self.assertEqual(len(keys), len(set(keys)))

    def test_only_what_a_policy_reads_leaves_the_device(self):
        seat = one("H3")
        wire = seats.wires(seat)[0]
        for policy in host.POLICIES:
            sent = seats.project(policy, wire)
            self.assertEqual(seats.receipt(policy, wire), sorted(sent["payload"]))
        self.assertEqual(seats.project("P0", wire)["payload"], {})
        self.assertNotIn("input", seats.project("P3", wire)["payload"])
        self.assertIn("input", seats.project("P4", wire)["payload"])
        self.assertIn("machine_vendor", seats.project("P5", wire)["payload"])

    def test_the_farm_and_the_company_pool_take_turns(self):
        for kind in ("A1", "H8"):
            group = [s for s in seats.every() if s["kind"] == kind]
            self.assertEqual({len(s["requests"]) for s in group}, {60})
            self.assertEqual({s["group"] for s in group}, {kind})


class Rules(unittest.TestCase):
    def test_a_token_without_a_key_is_refused_from_p1_on(self):
        seat = one("A2")
        thief = [w for w in seats.wires(seat) if w["truth"]["abusive"]]
        self.assertTrue(thief)
        for policy in host.POLICIES:
            day = host.Host(policy)
            day.sign_in(seat)
            got = {day.receive(seats.project(policy, w)) for w in thief}
            self.assertEqual(
                got, {"admitted"} if policy == "P0" else {"refused"}, policy
            )

    def test_a_proof_cannot_be_replayed_changed_or_borrowed(self):
        seat, other = one("H1"), one("H1", 1)
        day = host.Host("P4")
        day.sign_in(seat)
        day.sign_in(other)
        first, second = (seats.project("P4", w) for w in seats.wires(seat)[:2])
        self.assertEqual(day.receive(first), "admitted")
        self.assertEqual(day.receive(first), "refused")
        changed = copy.deepcopy(second)
        changed["payload"]["input"] = not changed["payload"]["input"]
        self.assertEqual(day.receive(changed), "refused")
        borrowed = dict(
            seats.project("P4", seats.wires(other)[0]),
            seat=second["seat"],
            token=second["token"],
        )
        self.assertEqual(day.receive(borrowed), "refused")
        self.assertEqual(day.receive(second), "admitted")

    def test_each_rule_fires_on_the_case_written_for_it(self):
        def log(*rows):
            return [
                dict(zip(("seat", "minute", "key", "payload"), r, strict=True))
                for r in rows
            ]

        many = log(*[("s", i, f"k{i % 4}", {}) for i in range(8)])
        self.assertEqual(host.flags("P2", many, limit=3), {"s": ["more than 3 keys"]})
        self.assertEqual(host.flags("P2", many, limit=4), {})
        both = log(*[("s", m, k, {}) for m in range(5) for k in ("a", "b")])
        self.assertEqual(host.flags("P2", both), {"s": ["two keys at once"]})
        turns = log(*[(f"s{i % 3}", i, f"k{i % 3}", {}) for i in range(180)])
        self.assertEqual(set(host.flags("P2", turns)), {"s0", "s1", "s2"})
        self.assertEqual(host.flags("P1", turns), {})
        virtual = log(("s", 1, "k", dict(virtual=True, cloud=False)))
        self.assertEqual(host.flags("P3", virtual), {"s": ["virtual machine"]})
        self.assertEqual(host.flags("P2", virtual), {})
        away = log(
            *[
                ("s", m, "k", dict(virtual=False, input=False, remote=False))
                for m in range(60)
            ]
        )
        self.assertEqual(host.flags("P4", away), {"s": ["no input"]})
        self.assertEqual(host.flags("P4", away[:59]), {})
        self.assertEqual(host.flags("P3", away), {})
        proxy = log(
            (
                "s",
                1,
                "k",
                dict(
                    hypervisor_flag=False,
                    minutes_since_input=0,
                    session_type="local",
                    proxy_setting=True,
                    private_root_certificates=True,
                    endpoint="provider",
                ),
            )
        )
        self.assertEqual(
            host.flags("P5", proxy), {"s": ["proxy with a private certificate"]}
        )


class Study(unittest.TestCase):
    def test_the_controls_fire_and_stay_silent(self):
        self.assertEqual(
            RUN["controls"],
            dict(cloned_token_refused=True, ordinary_subscriber_never_flagged=True),
        )

    def test_every_policy_has_a_row_for_every_kind(self):
        for policy in host.POLICIES:
            table = RUN["policies"][policy]["kinds"]
            self.assertEqual(set(table), set(seats.KINDS))
            for kind, row in table.items():
                self.assertEqual(row["seats"], 8)
                self.assertLessEqual(row["flagged"], 8)
        self.assertEqual(RUN["policies"]["P0"]["leaves_the_device"], [])
        self.assertEqual(len(RUN["policies"]["P1"]["leaves_the_device"]), 2)

    def test_the_statements_are_decided_by_the_frozen_rule(self):
        self.assertEqual(set(RUN["statements"]), {"H1", "H2", "H3", "H5"})
        for name, s in RUN["statements"].items():
            self.assertIn(s["verdict"], ("holds", "does_not_hold", "undecided"), name)

    def test_a_second_count_with_other_code_agrees(self):
        data = evidence.saved()
        self.assertEqual(
            recount.tables(data), {p: e["kinds"] for p, e in RUN["policies"].items()}
        )


class Pack(unittest.TestCase):
    def test_planted_faults_are_found(self):
        data = evidence.saved()
        evidence.check(data)

        def changed(edit):
            value = copy.deepcopy(data)
            edit(value)
            return value

        def bit(value):
            wire = next(w for w in value["wires"] if "input" in w["payload"])
            wire["payload"]["input"] = not wire["payload"]["input"]

        def fewer(value):
            next(w for w in value["wires"] if len(w["receipt"]) > 2)["receipt"].pop()

        def borrowed(value):
            a = next(w for w in value["wires"] if w["key"])
            b = next(w for w in value["wires"] if w["key"] and w["seat"] != a["seat"])
            a["key"], a["proof"] = b["key"], b["proof"]

        for edit, message in (
            (bit, "differs from the script"),
            (fewer, "receipt"),
            (borrowed, "differs from the script"),
            (lambda v: v["wires"].pop(), "missing or repeated"),
            (
                lambda v: v["outcomes"]["P1"].__setitem__(
                    0, "admitted" if v["outcomes"]["P1"][0] == "refused" else "refused"
                ),
                "outcome",
            ),
        ):
            with (
                self.subTest(message),
                self.assertRaisesRegex(evidence.PackError, message),
            ):
                evidence.check(changed(edit))

    def test_nothing_real_is_in_the_pack(self):
        text = str(evidence.saved())
        self.assertEqual([w for w in ("/Users/", "@", "sk-") if w in text], [])


class Probe(unittest.TestCase):
    def test_the_probe_gives_two_bits_and_no_identifier(self):
        got = probe.read()
        self.assertEqual(set(got), {"virtual", "cloud", "system"})
        self.assertIn(type(got["virtual"]), (bool, type(None)))
        self.assertIn(got["system"], ("Darwin", "Linux", "Windows"))


if __name__ == "__main__":
    unittest.main()
