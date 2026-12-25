"""S5 and S6: documents, diagram, examples and version agree with the code, and the workflow keeps its limits."""
import ast
import json
import re
import subprocess
import unittest
import zlib

from support import ROOT, run_cli, triage


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Documents(unittest.TestCase):
    def test_the_readme_diagram_is_the_component_file(self):
        blocks = re.findall(r"```mermaid\n(.*?)```", read("README.md"), re.S)
        self.assertEqual(blocks, [read("architecture/components.mmd")])

    def test_the_quick_start_output_and_the_exit_codes_named_beside_it(self):
        expected = {"ambiguous": 1, "resolved": 1, "clear": 0}
        self.assertEqual({p.stem for p in (ROOT / "examples").iterdir()}, set(expected))
        for name, code in expected.items():
            got = run_cli((ROOT / "examples" / (name + ".json")).read_bytes())
            self.assertEqual((got[0], got[2]), (code, b""))
            if name != "clear":
                self.assertIn("```\n" + got[1].decode("ascii") + "```", read("README.md"))

    def test_the_worked_case_adds_exactly_one_newer_pass(self):
        before, after = (json.loads(read("examples/%s.json" % name)) for name in ("ambiguous", "resolved"))
        added = [event for event in after["events"] if event not in before["events"]]
        self.assertEqual(added, [{"minute": 308, "signal": "CAPACITY", "state": "PASS"}])
        self.assertEqual(dict(after, events=before["events"]), before)

    def test_the_version_is_the_same_everywhere(self):
        self.assertEqual(triage.VERSION, "0.1.0")
        self.assertIn("Version 0.1.0.", read("README.md"))
        self.assertIn("version 0.1.0", read("docs/known-limitations.md"))

    def test_the_documented_runbooks_and_limits_match_the_code(self):
        for path in ("README.md", "docs/triage-policy.md"):
            rows = re.findall(r"^\| (RB\d\d) \| ([A-Z_]+) \| ([A-Z]+), ([A-Z]+) \|", read(path), re.M)
            self.assertEqual([(a, b, (c, d)) for a, b, c, d in rows], list(triage.RUNBOOKS), path)
        self.assertIn("more than %d minutes" % triage.FRESH_MINUTES, read("README.md"))
        self.assertIn("at most %d bytes" % triage.MAX_BYTES, read("README.md"))
        self.assertIn("0 to %d events" % triage.MAX_EVENTS, read("README.md"))
        self.assertIn("at most %d bytes" % (triage.MAX_BYTES + 1), read("SECURITY.md"))
        self.assertIn("%d minutes old still counts" % triage.FRESH_MINUTES, read("docs/triage-policy.md"))

    def test_relative_links_and_the_requirements_map_resolve(self):
        for path in [ROOT / "README.md", ROOT / "SECURITY.md", *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / link).is_file(), (path.name, link))
        defined = set()
        for path in (ROOT / "tests").glob("test_*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            defined |= {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        text = read("docs/requirements-to-tests.md")
        self.assertEqual(set(re.findall(r"`(test_\w+)`", text)), defined)
        self.assertIn("%d test methods" % len(defined), text)

    def test_the_license_and_scanners_have_their_original_bytes(self):
        # A checksum that catches an accidental edit. It is no protection against a deliberate one.
        for path, expected in (("LICENSE", (11358, 2263004340)),
                               ("tests/credential_gate.py", (10734, 3849661914)),
                               ("tests/privacy_scan.py", (30111, 2507239988))):
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), zlib.crc32(data)), expected, path)

    def test_the_scanner_scripts_are_tracked_as_executable(self):
        listed = subprocess.run(["git", "ls-files", "-s", "LICENSE", "tests/credential_gate.py", "tests/privacy_scan.py"],
                                cwd=ROOT, capture_output=True, text=True, timeout=60)
        if listed.returncode or not listed.stdout:
            self.skipTest("this copy is not a Git checkout")
        self.assertEqual([line.split()[0] for line in listed.stdout.splitlines()], ["100644", "100755", "100755"])

    def test_the_workflow_is_read_only_and_pinned(self):
        text = read(".github/workflows/ci.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertNotIn("write", re.sub(r"#.*", "", text))
        uses = re.findall(r"uses: (\S+)", text)
        self.assertEqual(len(uses), 7)
        for action in uses:
            self.assertRegex(action, r"^actions/[a-z-]+@[0-9a-f]{40}$")
        self.assertEqual(text.count("persist-credentials: false"), text.count("actions/checkout@"))
        for line in ('diff -u demo/results/results.json "${{ runner.temp }}/demo-results/results.json"',
                     'diff -u demo/results/summary.md "${{ runner.temp }}/demo-results/summary.md"',
                     "sha256sum results.json summary.md provenance.txt > SHA256SUMS.txt",
                     "python3 tests/credential_gate.py --self-test", "python3 tests/credential_gate.py --unfiltered",
                     'for mode in "" "--unfiltered"; do', "run: python tests/privacy_scan.py --self-test",
                     "on:\n  push:\n  pull_request:\n", 'os: ubuntu-24.04\n            python-version: "3.11"',
                     'os: ubuntu-24.04\n            python-version: "3.13"',
                     'os: windows-2025\n            python-version: "3.12"', "detect-secrets==1.5.0",
                     "printf 'contact: someone%sexample.org\\n' '@' >> README.md", "if: runner.os == 'Linux'",
                     'echo "commit: ${GITHUB_SHA}"', 'echo "run: ${GITHUB_RUN_ID} attempt ${GITHUB_RUN_ATTEMPT}"',
                     'echo "python: $(python3 --version)"', 'echo "runner image: ${ImageOS:-unknown}',
                     "path: ${{ runner.temp }}/demo-results"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
