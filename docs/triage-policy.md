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

The hypothesis appears only when exactly one runbook is complete. With two or more, the evidence cannot tell them apart. QUEUE, WORKER and STORE together complete both RB01 and RB03, for example.

## Order of the decision rules

1. An active failure on a SITE ticket is handed over first, because waiting for better evidence costs more people their time. SITE alone is not enough. Without an active failure, the impact field is only a claim about how many people are affected.
2. A recent contradiction comes next. Even a complete match may look different once it is settled, so the hypothesis stays in the report but the decision is REVIEW.
3. Several complete matches need a person to choose.
4. One complete match is ready to hand over.
5. A failure that completes nothing calls for more observations.
6. Without any failure, stale or missing signals still leave a gap.
7. MONITOR needs six recent passes.

Missing and stale signals do not weaken a complete match. They stay in the report, where a person can weigh them.
