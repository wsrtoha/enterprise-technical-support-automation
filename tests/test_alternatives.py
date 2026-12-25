"""A clock tick cannot settle a diagnosis. Only new observations can close an open lead."""
import itertools
import json
import unittest

from support import ROOT, USAGE, encode, event, report, run_cli, ticket, triage


def check(book, signal, reason):
    return {"runbook": book, "check": signal, "reason": reason}


class Alternatives(unittest.TestCase):
    def test_expiring_a_competitor_does_not_break_a_tie(self):
        items = [event("QUEUE", "FAIL", 325), event("WORKER", "FAIL", 325), event("CAPACITY", "FAIL", 300)]
        for minute, reason in [(330, "AMBIGUOUS"), (331, "OPEN_ALTERNATIVES")]:
            code, data, errors = run_cli(encode(ticket(*items, as_of=minute)))
            self.assertEqual((code, errors), (1, b""))
            got = json.loads(data)
            self.assertEqual((got["decision"], got["reason"], got["hypothesis"]), ("REVIEW", reason, None))
        self.assertEqual(got["not_ruled_out"], [check("RB02", "CAPACITY", "STALE"), check("RB03", "STORE", "MISSING")])

    def test_store_observation_resolves_or_restores_the_tie(self):
        original = json.loads((ROOT / "examples/resolved.json").read_bytes())
        for states, expected in [
            ([], ("REVIEW", "OPEN_ALTERNATIVES", None)),
            (["FAIL"], ("REVIEW", "AMBIGUOUS", None)),
            (["PASS"], ("ESCALATE", "MATCHED", "WORKER_STALL")),
            (["PASS", "FAIL"], ("REVIEW", "CONFLICT", None)),
        ]:
            events = original["events"] + [event("STORE", s, 310) for s in states]
            code, output, errors = run_cli(encode(dict(original, events=events)))
            self.assertEqual((code, errors), (1, b""))
            answer = json.loads(output)
            self.assertEqual((answer["decision"], answer["reason"], answer["hypothesis"]), expected)
            why = "MISSING" if not states else "CONFLICT" if len(states) == 2 else None
            self.assertEqual(answer["not_ruled_out"], [check("RB03", "STORE", why)] if why else [])

    def test_site_urgency_is_independent_of_the_hypothesis(self):
        got = report(event("QUEUE", "FAIL"), event("WORKER", "FAIL"), impact="SITE")
        self.assertEqual((got["decision"], got["reason"], got["hypothesis"]), ("ESCALATE", "SITE_IMPACT", None))
        self.assertEqual(got["not_ruled_out"], [check("RB02", "CAPACITY", "MISSING"), check("RB03", "STORE", "MISSING")])

    def test_both_signals_of_a_competitor_can_expire_together(self):
        items = [event("QUEUE", "FAIL"), event("WORKER", "FAIL"), event("STORE", "PASS"),
                 event("CAPACITY", "PASS"), event("CLIENT", "FAIL", 70), event("SESSION", "FAIL", 70)]
        self.assertEqual(report(*items)["reason"], "AMBIGUOUS")
        after = report(*items, as_of=101)
        self.assertIsNone(after["hypothesis"])
        self.assertEqual(after["not_ruled_out"], [check("RB04", s, "STALE") for s in ("CLIENT", "SESSION")])
        self.assertEqual(report(*items, event("CLIENT", "PASS", 101), as_of=101)["reason"], "MATCHED")

    def test_time_alone_cannot_create_a_hypothesis(self):
        # Each signal can stay fresh, expire at the next tick or be missing.
        observations = [[], [("FAIL", 100)], [("PASS", 100)], [("FAIL", 70)], [("PASS", 70)],
                        [("FAIL", 70), ("PASS", 70)]]
        for states in itertools.product(observations, repeat=6):
            events = [event(signal, state, minute) for signal, values in zip(triage.SIGNALS, states)
                      for state, minute in values]
            doc = ticket(events=events)
            later = triage.analyze(dict(doc, as_of=101))
            if later["hypothesis"] is not None:
                self.assertEqual(later["hypothesis"], triage.analyze(doc)["hypothesis"], states)

    def test_legacy_mode_requires_the_exact_flag(self):
        for args in (["--legacy", "x"], ["--legacy", "--legacy"], ["--Legacy"]):
            self.assertEqual(run_cli(b"", args), (2, USAGE, b""))
