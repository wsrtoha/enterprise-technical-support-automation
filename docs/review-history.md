# Review history

## v0.1.0 author checks

The author's AI tooling built this version and ran the checks below. They are author checks. No review by a second AI provider had happened when version 0.1.0 was built, and no Windows run or hosted CI run had taken place.

A mutation spot-check changed `triage.py` in 42 places, one at a time. The suite caught 41. The remaining change replaced one type check with an equivalent expression and altered no result.

A separate read-only audit pass by the same tooling then tried to break the candidate against its specification. It found no fault in `triage.py`. Its findings concern the demonstration runner, the tests and the documents.

| Finding | Change |
|---|---|
| A second Ctrl-C could stop the cleanup of the demonstration runner and leave files behind | The runner now holds Ctrl-C until the cleanup ends. `test_a_second_ctrl_c_during_cleanup_leaves_nothing_behind` |
| The cleanup could delete a file that had replaced one of its own | It now compares file identity first. `test_cleanup_keeps_a_file_that_replaced_its_own` |
| An output path that cannot be checked was reported as an unreadable scenario file | `test_a_path_that_cannot_be_checked_is_an_output_error` |
| A scenario with a non-ASCII title would end in a traceback | Such a file is refused. `test_a_scenario_file_of_the_wrong_shape_exits_2` |
| An edit to the license or the scanners, a missing CI job and missing provenance went unnoticed | `test_the_license_and_scanners_have_their_original_bytes`, and more lines in `test_the_workflow_is_read_only_and_pinned` |
| Output that is not JSON and an ignored Ctrl-C had no test | `test_a_wrong_answer_fails_and_exits_1`, `test_an_ignored_ctrl_c_stays_ignored` |
| The limitations named Ctrl-C at startup only for `triage.py` | L-12 now covers the demonstration runner. |
| The quick start assumed that `python3` exists on Windows | The README names `python` as well. |
