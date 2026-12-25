# Requirements to tests

100 test methods, run with `python3 -B -W always::ResourceWarning -m unittest discover -s tests`. A test compares this list with the test files, so a renamed or missing test fails the suite.

| Requirement | Tests |
|---|---|
| Frozen acceptance cases | `test_the_oracle_is_the_frozen_file`, `test_every_case_matches_exit_stdout_and_stderr`, `test_a_wrong_exit_output_or_error_text_is_rejected` |
| Default and legacy contracts | `test_default_reports_on_all_frozen_inputs`, `test_legacy_mode_requires_the_exact_flag` |
| Competing evidence | `test_expiring_a_competitor_does_not_break_a_tie`, `test_store_observation_resolves_or_restores_the_tie`, `test_site_urgency_is_independent_of_the_hypothesis`, `test_both_signals_of_a_competitor_can_expire_together`, `test_time_alone_cannot_create_a_hypothesis` |
| Input size and arguments | `test_16384_bytes_are_accepted_and_16385_are_not`, `test_overflow_is_refused_while_the_sender_keeps_the_stream_open`, `test_no_read_asks_past_byte_16385`, `test_a_late_byte_after_a_full_document_is_still_refused`, `test_arguments_are_refused_before_standard_input_is_read`, `test_arguments_are_refused_while_the_input_pipe_stays_open` |
| Strict JSON | `test_malformed_documents`, `test_numbers_must_be_plain_integers`, `test_non_ascii_text_is_refused_outside_strings_before_decoding`, `test_a_long_number_is_refused_whatever_the_interpreter_digit_limit`, `test_duplicate_keys_at_every_level`, `test_an_escaped_key_duplicates_its_plain_form_at_every_level`, `test_an_escaped_spelling_of_a_value_is_the_same_value`, `test_minus_zero_is_the_integer_zero`, `test_nesting_is_bounded_at_six_containers`, `test_input_never_reaches_the_output` |
| Stream failures and Ctrl-C | `test_short_reads_are_joined`, `test_a_failed_read_is_an_io_error`, `test_a_write_only_standard_input_is_an_io_error`, `test_closed_descriptors`, `test_a_closed_reader_exits_3_without_a_traceback`, `test_a_full_device_exits_3`, `test_short_writes_continue_and_a_stalled_write_fails`, `test_a_failure_after_partial_output_adds_nothing`, `test_non_blocking_streams_wait`, `test_interrupt_during_a_read_exits_130_with_no_output`, `test_ctrl_c_while_modules_load_exits_130` |
| No side effects | `test_a_run_opens_no_file_starts_nothing_and_leaves_nothing`, `test_the_audit_hook_reports_planted_effects`, `test_the_source_imports_only_five_modules_and_reads_no_clock_or_environment` |
| Schema | `test_every_impact_signal_and_state_is_accepted`, `test_other_words_are_refused`, `test_ticket_ids`, `test_times_at_and_past_their_limits`, `test_the_version_is_the_integer_one`, `test_64_events_are_counted_before_duplicates_are_removed`, `test_containers_have_the_right_type`, `test_missing_extra_and_misspelled_fields_at_every_level`, `test_one_bad_event_rejects_the_whole_ticket` |
| Timeline and evidence | `test_30_minutes_is_fresh_and_31_is_stale`, `test_an_old_contradiction_is_stale_and_not_a_conflict`, `test_only_the_latest_minute_counts`, `test_a_new_event_after_a_gap_makes_a_signal_fresh_again`, `test_the_timeline_keeps_every_distinct_event_in_order`, `test_repeating_an_event_changes_nothing` |
| Runbook ranking and hypothesis | `test_all_64_active_subsets_for_each_impact`, `test_every_mix_of_five_conditions_for_each_impact`, `test_random_tickets_match_the_second_implementation`, `test_a_contradicted_signal_does_not_complete_a_runbook`, `test_one_pass_cannot_settle_an_unchecked_store` |
| Decision order | `test_a_site_failure_comes_before_a_conflict_and_a_tie`, `test_site_impact_without_an_active_failure_does_not_escalate`, `test_a_conflict_comes_before_open_alternatives`, `test_a_stale_queue_leaves_a_competing_runbook_open`, `test_only_monitor_exits_0` |
| Report form and fixed order | `test_the_report_has_exactly_the_specified_fields`, `test_event_and_key_order_do_not_matter_and_the_input_is_unchanged`, `test_output_is_one_sorted_compact_ascii_line` |
| Demonstrations | `test_two_runs_equal_each_other_and_the_committed_files`, `test_the_scenarios_cover_every_decision_and_reason`, `test_the_summary_shows_times_and_matched_signals`, `test_a_wrong_answer_fails_and_exits_1`, `test_a_scenario_file_of_the_wrong_shape_exits_2`, `test_an_answer_of_any_shape_can_be_summarized`, `test_a_timeout_or_a_process_that_cannot_start_is_a_failed_scenario` |
| Demonstration output | `test_an_existing_path_is_refused_and_unchanged`, `test_a_directory_that_appears_during_the_run_is_not_touched`, `test_parent_components_and_links_are_refused`, `test_competing_runs_leave_one_complete_result`, `test_a_file_that_appears_in_the_new_directory_is_kept`, `test_a_partly_written_file_is_removed`, `test_ctrl_c_while_creating_the_directory_or_a_file_leaves_nothing_behind`, `test_a_second_ctrl_c_during_cleanup_leaves_nothing_behind`, `test_an_ignored_ctrl_c_stays_ignored`, `test_cleanup_keeps_a_file_that_replaced_its_own`, `test_a_path_that_cannot_be_checked_is_an_output_error`, `test_a_failure_or_interrupt_removes_only_owned_files`, `test_cleanup_keeps_a_file_it_did_not_create`, `test_exit_codes_for_usage_bad_scenarios_write_failure_and_interrupt`, `test_a_full_device_exits_2_and_creates_no_directory`, `test_a_missing_standard_output_exits_2` |
| Documents and workflow | `test_the_readme_diagram_is_the_component_file`, `test_the_quick_start_output_and_the_exit_codes_named_beside_it`, `test_the_worked_case_adds_exactly_one_newer_pass`, `test_the_version_is_the_same_everywhere`, `test_the_documented_runbooks_and_limits_match_the_code`, `test_relative_links_and_the_requirements_map_resolve`, `test_the_license_and_scanners_have_their_original_bytes`, `test_the_scanner_scripts_are_tracked_as_executable`, `test_the_workflow_is_read_only_and_pinned` |

## Platform skips

Both Ubuntu jobs run every test. Windows skips four, because the feature they need is missing there:

- `test_interrupt_during_a_read_exits_130_with_no_output` sends SIGINT to a child process.
- `test_closed_descriptors` closes a descriptor between fork and exec.
- `test_a_full_device_exits_3` and `test_a_full_device_exits_2_and_creates_no_directory` write to `/dev/full`.

`test_parent_components_and_links_are_refused` skips its link checks when the account may not create symbolic links. `test_the_scanner_scripts_are_tracked_as_executable` is skipped outside a Git checkout.

## Continuous integration

The workflow runs the suite on Ubuntu with Python 3.11 and 3.13 and on Windows with Python 3.12. Other steps run the privacy and credential scans with planted controls and compare the demonstration output with the committed files. A pass on one machine is evidence for that machine only.
