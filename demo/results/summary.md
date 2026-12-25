# Demonstration results

Each scenario ran the real command once. PASS means the answer matched the expected one.

## Six recent passes

Scenario `clear`: exit 0, PASS.

Every signal passed within the last 30 minutes, so there is nothing to hand over.

Ticket T101, impact SINGLE, minute 100.
Decision: MONITOR, reason ALL_CLEAR.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 95 | PASS | healthy |
| WORKER | 95 | PASS | healthy |
| STORE | 96 | PASS | healthy |
| CAPACITY | 97 | PASS | healthy |
| CLIENT | 98 | PASS | healthy |
| SESSION | 98 | PASS | healthy |

## One failed signal

Scenario `partial`: exit 1, PASS.

QUEUE failed at minute 95. Two runbooks list QUEUE, and each still lacks its second signal.

Ticket T102, impact SINGLE, minute 100.
Decision: COLLECT, reason PARTIAL.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 95 | FAIL | active |
| WORKER | - | - | missing |
| STORE | - | - | missing |
| CAPACITY | - | - | missing |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

| Runbook | Score | Matched signals |
|---|---|---|
| RB01 | 1 | QUEUE |
| RB02 | 1 | QUEUE |

## One complete match

Scenario `matched`: exit 1, PASS.

CLIENT failed at minute 210 and SESSION at 212. Together they complete RB04, and no other runbook lists either signal.

Ticket T103, impact TEAM, minute 220.
Decision: ESCALATE, reason MATCHED.
Hypothesis: SESSION_FAILURE.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 215 | PASS | healthy |
| WORKER | 215 | PASS | healthy |
| STORE | - | - | missing |
| CAPACITY | - | - | missing |
| CLIENT | 210 | FAIL | active |
| SESSION | 212 | FAIL | active |

| Runbook | Score | Matched signals |
|---|---|---|
| RB04 | 2 | CLIENT, SESSION |

## Two complete matches

Scenario `tied`: exit 1, PASS.

QUEUE and WORKER complete RB01. QUEUE and CAPACITY complete RB02. The evidence fits both, so the report names no hypothesis.

Ticket T104, impact TEAM, minute 310.
Decision: REVIEW, reason AMBIGUOUS.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 300 | FAIL | active |
| WORKER | 301 | FAIL | active |
| STORE | - | - | missing |
| CAPACITY | 302 | FAIL | active |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

| Runbook | Score | Matched signals |
|---|---|---|
| RB01 | 2 | QUEUE, WORKER |
| RB02 | 2 | QUEUE, CAPACITY |
| RB03 | 1 | WORKER |

## The same ticket after a newer pass

Scenario `tie-resolved`: exit 1, PASS.

CAPACITY passed at minute 308, after its failure at 302. Only the latest minute counts, so RB02 drops to one signal and RB01 is the only complete match.

Ticket T104, impact TEAM, minute 310.
Decision: ESCALATE, reason MATCHED.
Hypothesis: WORKER_STALL.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 300 | FAIL | active |
| WORKER | 301 | FAIL | active |
| STORE | - | - | missing |
| CAPACITY | 308 | PASS | healthy |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

| Runbook | Score | Matched signals |
|---|---|---|
| RB01 | 2 | QUEUE, WORKER |
| RB02 | 1 | QUEUE |
| RB03 | 1 | WORKER |

## A site-wide report with one failure

Scenario `site`: exit 1, PASS.

STORE failed at minute 55. One signal completes no runbook, but a failure on a SITE ticket is handed over at once.

Ticket T105, impact SITE, minute 60.
Decision: ESCALATE, reason SITE_IMPACT.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | - | - | missing |
| WORKER | - | - | missing |
| STORE | 55 | FAIL | active |
| CAPACITY | - | - | missing |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

| Runbook | Score | Matched signals |
|---|---|---|
| RB03 | 1 | STORE |

## A site-wide report with no observations

Scenario `site-without-evidence`: exit 1, PASS.

The impact field says SITE, but no signal was observed. That alone does not show an outage.

Ticket T106, impact SITE, minute 60.
Decision: COLLECT, reason INCOMPLETE.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | - | - | missing |
| WORKER | - | - | missing |
| STORE | - | - | missing |
| CAPACITY | - | - | missing |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

## One failure on each side of the age limit

Scenario `stale`: exit 1, PASS.

At minute 400, WORKER is exactly 30 minutes old and still counts. QUEUE is 31 minutes old and does not, so RB01 has one signal.

Ticket T107, impact TEAM, minute 400.
Decision: COLLECT, reason PARTIAL.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 369 | FAIL | stale |
| WORKER | 370 | FAIL | active |
| STORE | - | - | missing |
| CAPACITY | - | - | missing |
| CLIENT | - | - | missing |
| SESSION | - | - | missing |

| Runbook | Score | Matched signals |
|---|---|---|
| RB01 | 1 | WORKER |
| RB03 | 1 | WORKER |

## A contradiction next to a complete match

Scenario `conflict`: exit 1, PASS.

SESSION both failed and passed at minute 500. RB01 is complete and keeps its hypothesis, but a person should settle the contradiction first.

Ticket T108, impact TEAM, minute 500.
Decision: REVIEW, reason CONFLICT.
Hypothesis: WORKER_STALL.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 495 | FAIL | active |
| WORKER | 496 | FAIL | active |
| STORE | - | - | missing |
| CAPACITY | - | - | missing |
| CLIENT | - | - | missing |
| SESSION | 500 | FAIL and PASS | conflict |

| Runbook | Score | Matched signals |
|---|---|---|
| RB01 | 2 | QUEUE, WORKER |
| RB02 | 1 | QUEUE |
| RB03 | 1 | WORKER |

## A failure that has cleared

Scenario `recovery`: exit 0, PASS.

QUEUE and WORKER failed at minute 600 and passed at 620. The timeline keeps the failures, and the decision uses the passes.

Ticket T109, impact TEAM, minute 625.
Decision: MONITOR, reason ALL_CLEAR.
Hypothesis: none.

| Signal | Latest minute | State | Judged |
|---|---|---|---|
| QUEUE | 620 | PASS | healthy |
| WORKER | 620 | PASS | healthy |
| STORE | 610 | PASS | healthy |
| CAPACITY | 610 | PASS | healthy |
| CLIENT | 610 | PASS | healthy |
| SESSION | 610 | PASS | healthy |

## One impossible time rejects the ticket

Scenario `future-event`: exit 2, PASS.

The second event is dated one minute after the ticket. No part of the input is used.

Output: `{"error": "INVALID"}`

## Text that is not complete JSON

Scenario `malformed`: exit 2, PASS.

The document stops in the middle.

Output: `{"error": "INVALID"}`

## Totals

Scenarios: 12 PASS, 0 FAIL.

## Limits

- Every ticket, signal and runbook is invented.
- A hypothesis is a lead for a support engineer. It is not a diagnosis.
- ESCALATE is a recommendation. Nothing was sent.
