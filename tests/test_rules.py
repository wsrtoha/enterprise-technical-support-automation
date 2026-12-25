"""S3 and S4: evidence, retrieval and decisions, checked against tables written by hand and a second implementation."""
import copy
import itertools
import random
import unittest

from support import SIGNALS, encode, event, report, run_cli, ticket, triage

# Written by hand from the signal side. The product stores the same facts from the runbook side.
LISTED_IN = {"QUEUE": ("RB01", "RB02"), "WORKER": ("RB01", "RB03"), "STORE": ("RB03",), "CAPACITY": ("RB02",),
             "CLIENT": ("RB04",), "SESSION": ("RB04",)}
MEANS = {"RB01": "WORKER_STALL", "RB02": "STORAGE_PRESSURE", "RB03": "STORE_UNAVAILABLE", "RB04": "SESSION_FAILURE"}
CONFLICT = [event("CLIENT", "FAIL"), event("CLIENT", "PASS")]


def by_index(active):
    """Ranked runbooks and the hypothesis, looked up in the hand-written index."""
    hits = [name for signal in active for name in LISTED_IN[signal]]
    full = [name for name in ("RB01", "RB02", "RB03", "RB04") if hits.count(name) == 2]
    half = [name for name in ("RB01", "RB02", "RB03", "RB04") if hits.count(name) == 1]
    return ([{"id": name, "score": 2} for name in full] + [{"id": name, "score": 1} for name in half],
            MEANS[full[0]] if len(full) == 1 else None, len(full))


def second_opinion(value):
    """The whole policy written again as one pass over the newest event of each signal."""
    order = {name: rank for rank, name in enumerate(SIGNALS)}
    kept = []
    for item in value["events"]:
        if item not in kept:
            kept.append(item)
    kept.sort(key=lambda e: e["minute"] * 100 + order[e["signal"]] * 10 + (e["state"] == "PASS"))
    lists = {"active": [], "stale": [], "conflict": [], "missing": []}
    for name in SIGNALS:
        own = [e for e in kept if e["signal"] == name]
        if not own:
            lists["missing"].append(name)
        elif own[-1]["minute"] < value["as_of"] - 30:
            lists["stale"].append(name)
        elif len(own) > 1 and own[-2]["minute"] == own[-1]["minute"]:
            lists["conflict"].append(name)
        elif own[-1]["state"] == "FAIL":
            lists["active"].append(name)
    matches, hypothesis, full = by_index(lists["active"])
    # Derive the missing checks from the signal index, independently of the product's pairs.
    pending = {s: k.upper() for k in ("stale", "missing", "conflict") for s in lists[k]}
    checks = []
    for book in MEANS:
        pair = [s for s in SIGNALS if book in LISTED_IN[s]]
        if any(s not in pending and s not in lists["active"] for s in pair):
            continue
        latest_failure = False
        for signal in pair:
            own = [e for e in kept if e["signal"] == signal]
            if own and any(e["state"] == "FAIL" and e["minute"] == own[-1]["minute"] for e in own):
                latest_failure = True
        if latest_failure:
            checks.extend({"runbook": book, "check": s, "reason": pending[s]} for s in pair if s in pending)
    if checks:
        hypothesis = None
    rules = ((value["impact"] == "SITE" and lists["active"], "ESCALATE", "SITE_IMPACT"),
             (lists["conflict"], "REVIEW", "CONFLICT"), (full > 1, "REVIEW", "AMBIGUOUS"),
             (full == 1 and checks, "REVIEW", "OPEN_ALTERNATIVES"),
             (full == 1, "ESCALATE", "MATCHED"), (lists["active"], "COLLECT", "PARTIAL"),
             (lists["stale"] or lists["missing"], "COLLECT", "INCOMPLETE"), (True, "MONITOR", "ALL_CLEAR"))
    decision, reason = next(rule[1:] for rule in rules if rule[0])
    return dict(lists, not_ruled_out=checks, ticket=value["ticket"], timeline=kept, matches=matches, hypothesis=hypothesis, decision=decision,
                reason=reason)


def random_ticket(seed):
    """A valid ticket whose times cluster around the freshness limit and repeat often."""
    pick = random.Random(seed)
    as_of = pick.choice([0, 29, 30, 31, 100, 1000000])
    minutes = [m for m in (as_of, as_of - 1, as_of - 29, as_of - 30, as_of - 31, as_of - 60) if m >= 0]
    events = [event(pick.choice(SIGNALS), pick.choice(("FAIL", "PASS")), pick.choice(minutes))
              for _ in range(pick.choice([0, 1, 3, 6, 12, 30, 64]))]
    return ticket(events=events, as_of=as_of, impact=pick.choice(("SINGLE", "TEAM", "SITE")))


class Exhaustive(unittest.TestCase):
    def test_all_64_active_subsets_for_each_impact(self):
        seen = 0
        for impact in ("SINGLE", "TEAM", "SITE"):
            for flags in itertools.product((False, True), repeat=6):
                active = [name for name, on in zip(SIGNALS, flags) if on]
                answer = report(*(event(n, "FAIL" if n in active else "PASS") for n in SIGNALS), impact=impact)
                matches, hypothesis, full = by_index(active)
                self.assertEqual((answer["active"], answer["matches"], answer["hypothesis"]),
                                 (active, matches, hypothesis))
                self.assertEqual((answer["stale"], answer["conflict"], answer["missing"]), ([], [], []))
                expected = (("MONITOR", "ALL_CLEAR") if not active else
                            ("ESCALATE", "SITE_IMPACT") if impact == "SITE" else
                            ("COLLECT", "PARTIAL") if full == 0 else
                            ("ESCALATE", "MATCHED") if full == 1 else ("REVIEW", "AMBIGUOUS"))
                self.assertEqual((answer["decision"], answer["reason"]), expected)
                seen += 1
        self.assertEqual(seen, 192)

    def test_every_mix_of_five_conditions_for_each_impact(self):
        shape = {"active": [event("X", "FAIL")], "healthy": [event("X", "PASS")], "stale": [event("X", "FAIL", 69)],
                 "conflict": [event("X", "FAIL"), event("X", "PASS")], "missing": []}
        for impact in ("SINGLE", "TEAM", "SITE"):
            for mix in itertools.product(shape, repeat=6):
                events = [dict(e, signal=name) for name, kind in zip(SIGNALS, mix) for e in shape[kind]]
                value = ticket(events=events, impact=impact)
                self.assertEqual(triage.analyze(value), second_opinion(value))

    def test_random_tickets_match_the_second_implementation(self):
        reasons = set()
        for seed in range(3000):
            value = random_ticket(seed)
            triage.validate(value)
            answer = triage.analyze(value)
            self.assertEqual(answer, second_opinion(value), seed)
            reasons.add(answer["reason"])
        self.assertEqual(len(reasons), 8)


class Evidence(unittest.TestCase):
    def test_30_minutes_is_fresh_and_31_is_stale(self):
        self.assertEqual(report(event("QUEUE", "FAIL", 70))["active"], ["QUEUE"])
        self.assertEqual(report(event("QUEUE", "FAIL", 69))["stale"], ["QUEUE"])
        self.assertEqual(report(event("QUEUE", "PASS", 69))["stale"], ["QUEUE"])

    def test_an_old_contradiction_is_stale_and_not_a_conflict(self):
        answer = report(event("STORE", "FAIL", 69), event("STORE", "PASS", 69))
        self.assertEqual((answer["stale"], answer["conflict"], answer["reason"]), (["STORE"], [], "INCOMPLETE"))
        answer = report(event("STORE", "FAIL", 70), event("STORE", "PASS", 70))
        self.assertEqual((answer["stale"], answer["conflict"], answer["reason"]), ([], ["STORE"], "CONFLICT"))

    def test_only_the_latest_minute_counts(self):
        answer = report(event("QUEUE", "FAIL", 98), event("QUEUE", "PASS", 98), event("QUEUE", "FAIL", 99))
        self.assertEqual((answer["active"], answer["conflict"]), (["QUEUE"], []))
        answer = report(event("QUEUE", "FAIL", 98), event("QUEUE", "FAIL", 97), event("QUEUE", "PASS", 99))
        self.assertEqual((answer["active"], answer["missing"]), ([], list(SIGNALS[1:])))

    def test_a_new_event_after_a_gap_makes_a_signal_fresh_again(self):
        answer = report(event("CLIENT", "PASS", 1), event("CLIENT", "FAIL", 90))
        self.assertEqual((answer["active"], answer["stale"]), (["CLIENT"], []))

    def test_the_timeline_keeps_every_distinct_event_in_order(self):
        events = [event("SESSION", "PASS", 5), event("QUEUE", "PASS", 100), event("QUEUE", "FAIL", 100),
                  event("SESSION", "FAIL", 5), event("CLIENT", "FAIL", 100), event("QUEUE", "FAIL", 100),
                  event("STORE", "FAIL", 40)]
        self.assertEqual(report(*events)["timeline"], [events[3], events[0], events[6], events[2], events[1], events[4]])

    def test_repeating_an_event_changes_nothing(self):
        once = [event("QUEUE", "FAIL"), event("WORKER", "FAIL")]
        self.assertEqual(report(*once), report(*(once * 32)))


class Decisions(unittest.TestCase):
    def outcome(self, *events, impact="TEAM"):
        answer = report(*events, impact=impact)
        return answer["decision"], answer["reason"], answer["hypothesis"]

    def test_a_site_failure_comes_before_a_conflict_and_a_tie(self):
        pair = [event("QUEUE", "FAIL"), event("WORKER", "FAIL")]
        self.assertEqual(self.outcome(*pair, *CONFLICT, impact="SITE"), ("ESCALATE", "SITE_IMPACT", None))
        self.assertEqual(self.outcome(*pair, event("STORE", "FAIL"), impact="SITE"), ("ESCALATE", "SITE_IMPACT", None))

    def test_site_impact_without_an_active_failure_does_not_escalate(self):
        self.assertEqual(self.outcome(*CONFLICT, impact="SITE"), ("REVIEW", "CONFLICT", None))
        self.assertEqual(self.outcome(event("QUEUE", "FAIL", 0), impact="SITE"), ("COLLECT", "INCOMPLETE", None))
        self.assertEqual(self.outcome(*(event(s, "PASS") for s in SIGNALS), impact="SITE"),
                         ("MONITOR", "ALL_CLEAR", None))

    def test_a_conflict_comes_before_open_alternatives(self):
        pair = [event("QUEUE", "FAIL"), event("WORKER", "FAIL")]
        self.assertEqual(self.outcome(*pair, *CONFLICT), ("REVIEW", "CONFLICT", None))
        self.assertEqual(self.outcome(*pair, event("CAPACITY", "FAIL"), *CONFLICT), ("REVIEW", "CONFLICT", None))

    def test_a_contradicted_signal_does_not_complete_a_runbook(self):
        answer = report(*CONFLICT, event("SESSION", "FAIL"))
        self.assertEqual((answer["matches"], answer["hypothesis"]), ([{"id": "RB04", "score": 1}], None))

    def test_a_stale_queue_leaves_a_competing_runbook_open(self):
        pair = [event("STORE", "FAIL"), event("WORKER", "FAIL")]
        self.assertEqual(self.outcome(*pair, event("QUEUE", "FAIL", 0)), ("REVIEW", "OPEN_ALTERNATIVES", None))

    def test_one_pass_cannot_settle_an_unchecked_store(self):
        tied = [event("QUEUE", "FAIL", 90), event("WORKER", "FAIL", 90), event("CAPACITY", "FAIL", 90)]
        self.assertEqual(self.outcome(*tied), ("REVIEW", "AMBIGUOUS", None))
        self.assertEqual(self.outcome(*tied, event("CAPACITY", "PASS", 91)), ("REVIEW", "OPEN_ALTERNATIVES", None))

    def test_the_report_has_exactly_the_specified_fields(self):
        self.assertEqual(set(report()), {"ticket", "timeline", "active", "stale", "conflict", "missing", "matches",
                                         "hypothesis", "decision", "reason", "not_ruled_out"})

    def test_event_and_key_order_do_not_matter_and_the_input_is_unchanged(self):
        for seed in range(60):
            value, pick = random_ticket(seed), random.Random(seed)
            answer = triage.triage(encode(value))
            for _ in range(3):
                pick.shuffle(value["events"])
                value["events"] = [dict(pick.sample(sorted(e.items()), 3)) for e in value["events"]]
                value = dict(pick.sample(sorted(value.items()), 5))
                before = copy.deepcopy(value)
                triage.analyze(value)
                self.assertEqual(value, before)
                self.assertEqual(triage.triage(encode(value)), answer)

    def test_only_monitor_exits_0(self):
        self.assertEqual(run_cli(encode(ticket()))[0], 0)
        for events in ([], [event("QUEUE", "FAIL")], CONFLICT, [event("QUEUE", "PASS")]):
            self.assertEqual(run_cli(encode(ticket(events=events)))[0], 1)


if __name__ == "__main__":
    unittest.main()
