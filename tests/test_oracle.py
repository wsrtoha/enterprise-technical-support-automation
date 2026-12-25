"""The frozen acceptance oracle: its exact bytes, every case through the real command, and proof that a miss fails."""
import hashlib
import json
import unittest

from support import ROOT, run_cli

ORACLE = ROOT / "tests" / "oracle" / "acceptance-oracle-v1.0.json"
SHA256 = "6ae00ae2bad26782bfec98d52cb41951c20b84db9b9a0b2db0df2a4e8c41f2aa"


def matches(case, answer):
    return answer == (case["exit"], case["stdout"].encode("ascii"), case["stderr"].encode("ascii"))


class Oracle(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(ORACLE.read_bytes())["cases"]

    def test_the_oracle_is_the_frozen_file(self):
        self.assertEqual(hashlib.sha256(ORACLE.read_bytes()).hexdigest(), SHA256)
        self.assertEqual([c["id"] for c in self.cases], ["C%03d" % n for n in range(1, 73)])

    def test_every_case_matches_exit_stdout_and_stderr(self):
        for case in self.cases:
            with self.subTest(case["id"]):
                answer = run_cli(bytes(case["stdin_bytes"]), case["argv"] or ["--legacy"])
                self.assertTrue(matches(case, answer), answer)

    def test_default_reports_on_all_frozen_inputs(self):
        from test_rules import second_opinion
        for case in self.cases:
            with self.subTest(case["id"]):
                data = bytes(case["stdin_bytes"])
                got = run_cli(data, case["argv"])
                if case["exit"] == 2:
                    self.assertTrue(matches(case, got))
                    continue
                expected = second_opinion(json.loads(data))
                old = json.loads(case["stdout"])
                for field in old.keys() - {"decision", "reason", "hypothesis"}:
                    self.assertEqual(expected[field], old[field])
                line = json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n"
                self.assertEqual(got, (case["exit"], line.encode("ascii"), b""))

    def test_a_wrong_exit_output_or_error_text_is_rejected(self):
        case = self.cases[0]
        code, out, err = good = run_cli(bytes(case["stdin_bytes"]), ["--legacy"])
        self.assertTrue(matches(case, good))
        for wrong in ((0, out, err), (code, out[:-1], err), (code, out + b"\n", err), (code, out[:-1] + b"\r\n", err),
                      (code, out.replace(b"T001", b"T002"), err), (code, out, b"\n")):
            self.assertFalse(matches(case, wrong), wrong)


if __name__ == "__main__":
    unittest.main()
