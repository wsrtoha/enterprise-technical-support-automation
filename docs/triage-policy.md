# Triage policy and assumptions

The signals, the runbooks and the 30-minute limit are invented for this lab. They come from no vendor, standard or real support desk.

| Runbook | Hypothesis | Signals |
|---|---|---|
| RB01 | WORKER_STALL | QUEUE, WORKER |
| RB02 | STORAGE_PRESSURE | QUEUE, CAPACITY |
| RB03 | STORE_UNAVAILABLE | STORE, WORKER |
| RB04 | SESSION_FAILURE | CLIENT, SESSION |

## Assumptions

- Signal names are labels. The tool knows nothing about them except the pairs in this table.
- Each event is reported correctly, with the right minute.
- One ticket describes one incident. Two unrelated faults on the same ticket look like one set of evidence.
- The person who prepares the document decides what counts as a FAIL or a PASS.

## Evidence before opinion

The report keeps four things apart: what was observed, how good that evidence is, which runbooks it fits, and what to do next. A reader can disagree with the decision and still use the timeline.

Exact duplicates are removed, because a repeated log line is not new evidence. Everything else stays in the timeline, including old events and contradictions.

## Why only the latest minute counts

An earlier failure followed by a pass is history. Counting it again would keep a cleared runbook alive. The same applies to an old contradiction: once a newer event exists, that event answers the question.

Two different states in the latest minute cannot be ordered, so the signal goes to `conflict`. It then counts neither as a failure nor as a pass.

## Why age is checked first

An observation that is 30 minutes old still counts, and one that is 31 minutes old does not. If the latest minute is too old, a contradiction in it no longer matters. The next step is the same either way: observe the signal again.

## Complete matches and leads

A runbook with both signals active is a complete match. With one active signal it is only a lead, and it appears in the ranking so that a person can see what to check next. Runbooks with the same score are sorted by id. That order carries no preference.

## Open alternatives

For each pair, look at the latest minute for each signal. A fresh, uncontradicted PASS on either signal closes that pair. Otherwise, keep a lead if at least one signal has a FAIL at its latest minute. That FAIL may be stale or tied with a PASS. It justifies a recheck, but only a fresh, uncontradicted FAIL scores a point.

For each incomplete lead, `not_ruled_out` has one row per signal needing a check. Rows follow runbook ID order, then the signal order in the input table. The reason is MISSING, STALE or CONFLICT. A complete match appears in `matches` and needs no such row. A pair with no observed failure at either latest minute is outside the list.

Consider two pairs that both match. When both failures in one pair expire together, its score drops to zero. Both signals still need a recheck. This prevents age alone from creating a hypothesis, even when a runbook disappears from the ranking.

## Order of the decision rules

1. A SITE ticket with an active failure needs an immediate handoff, even when the cause is unknown.
2. Review any fresh contradiction first on other tickets.
3. Several complete matches require review.
4. One complete match with an open alternative requires review. Check the listed signals.
5. One complete match with no open alternative is ready for handoff.
6. A failure that completes nothing calls for more observations.
7. Without any active failure, stale or missing signals still leave a gap.
8. MONITOR needs six recent passes.

The hypothesis and the handoff answer different questions. A hypothesis requires exactly one complete match and no open alternative. SITE urgency never supplies missing evidence. A conflict outside the remaining leads can still require review.

## Compatibility

Version 0.2.0 changes the default report and decision rules. The ticket schema remains at version 1. Only `--legacy` replays the old rules. It omits `not_ruled_out` and can name a hypothesis when records expire. Use it only to reproduce historical output.
