"""S2: exact fields, ids, types, limits before deduplication, and refusal of the whole document."""
import copy
import unittest

from support import INVALID, SIGNALS, encode, event, run_cli, ticket, triage

WRONG = [None, True, False, 1.5, "", "x", [], {}, ["PASS"], {"PASS": 1}]


class Schema(unittest.TestCase):
    def ok(self, value):
        triage.validate(value)

    def bad(self, value, note=None):
        with self.assertRaises(triage.Invalid, msg=note):
            triage.validate(value)

    def test_every_impact_signal_and_state_is_accepted(self):
        for impact in ("SINGLE", "TEAM", "SITE"):
            for signal in SIGNALS:
                for state in ("FAIL", "PASS"):
                    self.ok(ticket(event(signal, state), impact=impact))

    def test_other_words_are_refused(self):
        def near(word):
            return [word.lower(), word.title(), word + " ", " " + word, word + "\n", word + "\u0000", "\u0405" + word[1:],
                    word + word, 0, 1] + WRONG
        for value in near("SITE") + ["ALL", "SINGLE,TEAM"]:
            self.bad(ticket(impact=value), repr(value))
        for value in near("STORE") + ["DISK", "\uff31UEUE"]:
            self.bad(ticket(event(value, "FAIL")), repr(value))
        for value in near("PASS") + ["STALE", "OK", "PA\u017fS"]:
            self.bad(ticket(event("QUEUE", value)), repr(value))

    def test_ticket_ids(self):
        for value in ("T001", "T010", "T100", "T999"):
            self.ok(ticket(ticket=value))
        for value in ["T000", "T1", "T01", "T0001", "T1000", "t001", "S001", "T001 ", " T001", "T001\n", "\nT001", "T-01",
                      "T+01", "T0x1", "T00\u0661", "T\uff10\uff10\uff11", "\u0422001", 1, 0, *WRONG]:
            self.bad(ticket(ticket=value), repr(value))

    def test_times_at_and_past_their_limits(self):
        for as_of in (0, 1, 1000000):
            self.ok(ticket(event("QUEUE", "FAIL", as_of), event("QUEUE", "FAIL", 0), as_of=as_of))
            self.bad(ticket(event("QUEUE", "FAIL", as_of + 1), as_of=as_of), "an event from the future")
        for as_of in [-1, 1000001, 10 ** 400, "100", 100.0, *WRONG]:
            self.bad(ticket(event("QUEUE", "FAIL", 0), as_of=as_of), repr(as_of)[:20])
        for minute in [-1, 101, 10 ** 400, "100", 100.0, *WRONG]:
            self.bad(ticket(event("QUEUE", "FAIL", minute)), repr(minute)[:20])

    def test_the_version_is_the_integer_one(self):
        for value in WRONG + [0, 2, -1, 1.0, "1"]:
            self.bad(ticket(version=value), repr(value))

    def test_64_events_are_counted_before_duplicates_are_removed(self):
        same = event("QUEUE", "FAIL")
        self.ok(ticket(events=[]))
        self.ok(ticket(events=[same] * 64))
        self.bad(ticket(events=[same] * 65))

    def test_containers_have_the_right_type(self):
        for value in WRONG + [1]:
            self.bad(value)
            self.bad(ticket(events=[value]))
            if value != []:
                self.bad(ticket(events=value))

    def test_missing_extra_and_misspelled_fields_at_every_level(self):
        for place in (lambda d: d, lambda d: d["events"][3]):
            for field in list(place(ticket())):
                value = copy.deepcopy(ticket())
                kept = place(value).pop(field)
                self.bad(value, field)
                place(value)[field.upper()] = kept
                self.bad(value, field)
            value = copy.deepcopy(ticket())
            place(value)["note"] = 1
            self.bad(value)

    def test_one_bad_event_rejects_the_whole_ticket(self):
        good = [event(signal, "FAIL") for signal in SIGNALS]
        for position in range(7):
            events = good[:position] + [event("QUEUE", "MAYBE")] + good[position:]
            self.assertEqual(run_cli(encode(ticket(events=events))), (2, INVALID, b""))


if __name__ == "__main__":
    unittest.main()
