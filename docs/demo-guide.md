# Demonstration guide

## Run it

From the repository root:

```
python3 -B demo/run_demo.py
python3 -B demo/run_demo.py --output demo-results
```

The second form also writes `results.json` and `summary.md` into a new directory. That path must not exist, contain `..` or pass through a symbolic link. Compare the files with the committed copies:

```
diff -u demo/results/results.json demo-results/results.json
diff -u demo/results/summary.md demo-results/summary.md
```

## Scenarios

| Scenario | What it shows | Exit |
|---|---|---|
| clear | six recent passes | 0 |
| partial | one failure and two leads | 1 |
| matched | one complete match | 1 |
| tied | two complete matches and no hypothesis | 1 |
| tie-resolved | CAPACITY passes, but STORE still needs a check | 1 |
| store-checked | a STORE pass closes the last alternative | 1 |
| age-30 | a CAPACITY failure still counts at 30 minutes | 1 |
| age-31 | the same failure expires without confirming a cause | 1 |
| site | one failure on a SITE ticket | 1 |
| site-without-evidence | a SITE ticket with no events, which does not escalate | 1 |
| stale | failures 30 and 31 minutes old | 1 |
| conflict | a contradiction next to a complete match | 1 |
| recovery | failures that have cleared but stay in the timeline | 0 |
| future-event | an event dated after the ticket | 2 |
| malformed | text that stops in the middle | 2 |

Inputs, explanations and expected answers are literal values in `demo/scenarios.json`. The runner never works out an expected answer.

## Read the result

PASS means that the exit code, the output bytes and the empty standard error all matched. Exit 1 or 2 from a scenario can therefore be a PASS. The runner itself exits 0 when every scenario passes and 1 when any fails.

For each report, the first table shows the latest minute of every signal and how it was judged. The next tables, when present, list matching runbooks and the checks needed to resolve open alternatives.

If a write fails, or you press Ctrl-C while it writes, the runner removes the files it created. It leaves the directory in place when something else has written there. When several runs use the same new directory, the first to create it wins and the others exit 2.
