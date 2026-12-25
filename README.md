# Technical support triage lab

Three signals fail on one support ticket: QUEUE, WORKER and CAPACITY. Two runbooks fit that evidence equally well, so picking either would be a guess. A CAPACITY pass arrives six minutes later, and only one runbook still fits. This offline Python lab turns a ticket and its log observations into that kind of handoff: a timeline, ranked runbooks, a hypothesis when exactly one runbook fits, and a recommended next step.

Version 0.1.0. Every ticket, signal and runbook is invented. The tool reads one JSON document and prints one line. It contacts no ticket system, sends no message and changes nothing. A support engineer decides what happens next.

## Quick start

Python 3.11 to 3.13, no packages to install. From the repository root in a POSIX shell or `cmd` (on Windows, use `python` if `python3` is not found):

```
python3 -B triage.py < examples/ambiguous.json
```

Output, exit code 1:

```
{"active":["QUEUE","WORKER","CAPACITY"],"conflict":[],"decision":"REVIEW","hypothesis":null,"matches":[{"id":"RB01","score":2},{"id":"RB02","score":2},{"id":"RB03","score":1}],"missing":["STORE","CLIENT","SESSION"],"reason":"AMBIGUOUS","stale":[],"ticket":"T104","timeline":[{"minute":300,"signal":"QUEUE","state":"FAIL"},{"minute":301,"signal":"WORKER","state":"FAIL"},{"minute":302,"signal":"CAPACITY","state":"FAIL"}]}
```

Exit code 1 is a normal answer. It means the ticket needs a person. `examples/clear.json` gives exit 0.

## Worked case: from two matches to one

In `examples/ambiguous.json`, QUEUE failed at minute 300, WORKER at 301 and CAPACITY at 302. The ticket is read at minute 310.

1. QUEUE and WORKER complete RB01. QUEUE and CAPACITY complete RB02.
2. Two complete matches are a tie. The hypothesis stays null and the decision is REVIEW, reason AMBIGUOUS.

`examples/resolved.json` is the same ticket with one more event: CAPACITY passed at minute 308.

```
{"active":["QUEUE","WORKER"],"conflict":[],"decision":"ESCALATE","hypothesis":"WORKER_STALL","matches":[{"id":"RB01","score":2},{"id":"RB02","score":1},{"id":"RB03","score":1}],"missing":["STORE","CLIENT","SESSION"],"reason":"MATCHED","stale":[],"ticket":"T104","timeline":[{"minute":300,"signal":"QUEUE","state":"FAIL"},{"minute":301,"signal":"WORKER","state":"FAIL"},{"minute":302,"signal":"CAPACITY","state":"FAIL"},{"minute":308,"signal":"CAPACITY","state":"PASS"}]}
```

Only the latest minute of each signal counts, so CAPACITY is healthy now. RB02 drops to a score of 1, and RB01 is the only complete match. The decision becomes ESCALATE, reason MATCHED, with the hypothesis WORKER_STALL. Both CAPACITY events stay in the timeline.

## Runbooks

| Runbook | Hypothesis | Signals |
|---|---|---|
| RB01 | WORKER_STALL | QUEUE, WORKER |
| RB02 | STORAGE_PRESSURE | QUEUE, CAPACITY |
| RB03 | STORE_UNAVAILABLE | STORE, WORKER |
| RB04 | SESSION_FAILURE | CLIENT, SESSION |

The score is the number of listed signals that are failing now. A score of 2 is a complete match, and a score of 1 is a lead. Scores are counts. They say nothing about probability.

## How each signal is judged

| List | When |
|---|---|
| `missing` | there is no event for the signal |
| `stale` | the latest event is more than 30 minutes old, even if that minute holds a contradiction |
| `conflict` | the latest minute holds both FAIL and PASS |
| `active` | the latest event is FAIL |

A signal whose latest event is a recent PASS is healthy and appears in none of these lists. The first line that applies wins.

## Decisions

The first rule that applies wins.

| Decision | Reason | When |
|---|---|---|
| ESCALATE | SITE_IMPACT | the impact is SITE and at least one signal is active |
| REVIEW | CONFLICT | a signal has a recent contradiction |
| REVIEW | AMBIGUOUS | several runbooks match completely |
| ESCALATE | MATCHED | exactly one runbook matches completely |
| COLLECT | PARTIAL | a signal is active |
| COLLECT | INCOMPLETE | a signal is stale or missing |
| MONITOR | ALL_CLEAR | all six signals are healthy |

ESCALATE recommends handing the ticket to a person with more access or knowledge. The tool sends nothing. A hypothesis can stand next to any decision, for example next to a conflict that should be settled first. [docs/triage-policy.md](docs/triage-policy.md) gives the reasons behind these rules.

## Input

One JSON object of at most 16384 bytes, with exactly these fields. All limits are inclusive.

| Field | Value |
|---|---|
| `version` | 1 |
| `ticket` | `T001` to `T999` |
| `impact` | `SINGLE`, `TEAM` or `SITE` |
| `as_of` | the minute at which the ticket is read, 0 to 1000000 |
| `events` | 0 to 64 events, counted before duplicates are removed |
| event `minute` | 0 to `as_of` |
| event `signal` | `QUEUE`, `WORKER`, `STORE`, `CAPACITY`, `CLIENT` or `SESSION` |
| event `state` | `FAIL` or `PASS` |

Events can come in any order. There is no field for free text. A duplicate key, an extra field or one bad event rejects the whole document, and the message never repeats the input.

## Exit codes

| Exit | Output |
|---|---|
| 0 | the report, with the decision MONITOR |
| 1 | the report, with any other decision |
| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |
| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |
| 130 | interrupted by Ctrl-C. Do not rely on any output |

## Architecture

```mermaid
flowchart LR
    input["one ticket as JSON"] --> parse["parse: strict JSON, 16384 bytes"]
    parse --> validate["validate: exact fields and limits"]
    validate --> timeline["timeline: distinct events in order"]
    timeline --> evidence["evidence: latest minute of each signal"]
    evidence --> runbooks["runbooks: rank by active signals"]
    runbooks --> hypothesis["hypothesis: only one complete match"]
    evidence --> decision["decision: first of seven rules"]
    hypothesis --> decision
    decision --> person["report for a support engineer"]
    parse -->|refused| invalid["INVALID, exit 2"]
    validate -->|refused| invalid
```

`parse`, `validate` and `analyze` in `triage.py` are pure functions. They can be imported and tested without a process.

## Demonstration

```
python3 -B demo/run_demo.py
```

Twelve scenarios run through the real command and are compared with literal expected answers. The committed output is in [demo/results/summary.md](demo/results/summary.md), and [docs/demo-guide.md](docs/demo-guide.md) explains how to reproduce it.

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py
```

The suite runs 72 frozen acceptance cases through the command. It also checks all 64 sets of failing signals at each of the three impact levels against a table written by hand. A second implementation of the policy must agree on 3000 random tickets. [docs/requirements-to-tests.md](docs/requirements-to-tests.md) maps each requirement to its tests. Run `python3 tests/privacy_scan.py --self-test` on Linux, because it checks Unix permissions and named pipes. The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py`, then the same with `--unfiltered`.

## Provenance

This is personal work with invented data. The implementation is AI-assisted: an AI model wrote the code, tests and documents from a written specification, and the author directed the work. No real ticket, log, customer text or vendor guidance was used. [docs/review-history.md](docs/review-history.md) records what was checked, and [docs/known-limitations.md](docs/known-limitations.md) lists what the tool cannot tell you.

## License

Apache License 2.0. See `LICENSE`.
