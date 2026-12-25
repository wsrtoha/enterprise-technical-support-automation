"""Offline triage for one invented support ticket.

Usage: python3 -B triage.py [--legacy] < ticket.json

Use --legacy only to replay the v0.1.0 report and decision rules.

One run reads one JSON document from standard input and writes one line of JSON to standard output. parse,
validate and analyze are pure functions: they take values, return new values and touch no file, network, clock or
environment. Only the functions below the "command" line read or write a stream.

Exit: 0 the decision is MONITOR, 1 any other valid decision, 2 bad arguments or an invalid document, 3 a failed
stream, 130 interrupted.
"""
import sys

try:
    import json
    import os
    import re
    import select
except KeyboardInterrupt:
    # Loading these takes most of the time before main() can handle Ctrl-C.
    sys.exit(130)

VERSION = "0.2.0"
MAX_BYTES = 16384
MAX_DEPTH = 6
MAX_EVENTS = 64
MAX_MINUTE = 1000000
FRESH_MINUTES = 30

# Every list in a report follows this order. FAIL comes before PASS in a tied minute.
SIGNALS = ("QUEUE", "WORKER", "STORE", "CAPACITY", "CLIENT", "SESSION")
STATES = ("FAIL", "PASS")
IMPACTS = ("SINGLE", "TEAM", "SITE")

# Invented runbooks: id, hypothesis and the two signals that must both fail for a complete match.
RUNBOOKS = (
    ("RB01", "WORKER_STALL", ("QUEUE", "WORKER")),
    ("RB02", "STORAGE_PRESSURE", ("QUEUE", "CAPACITY")),
    ("RB03", "STORE_UNAVAILABLE", ("STORE", "WORKER")),
    ("RB04", "SESSION_FAILURE", ("CLIENT", "SESSION")),
)
COMPLETE = 2
TICKET = re.compile(r"T(?!000)[0-9]{3}")


class Invalid(ValueError):
    """The document is refused as a whole."""


# ---------------------------------------------------------------- strict JSON

def _check_structure(text):
    """Bound the nesting before the decoder recurses, and refuse any non-ASCII character outside a string."""
    depth, in_string, escaped = 0, False, False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Invalid("nesting")
        elif char in "]}":
            depth -= 1
        elif char > "\x7f":
            raise Invalid("token")


def _object(pairs):
    # Keys arrive decoded, so an escaped spelling of a key counts as the same key.
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Invalid("duplicate key")
    return value


def _refuse(token):
    raise Invalid("number")


def parse(raw):
    """Decode one strict JSON document from bytes. Raise Invalid for anything else."""
    if len(raw) > MAX_BYTES:
        raise Invalid("size")
    try:
        text = raw.decode("utf-8")
        _check_structure(text)
        return json.loads(text, object_pairs_hook=_object, parse_float=_refuse, parse_constant=_refuse)
    except Invalid:
        raise
    except ValueError:
        raise Invalid("json") from None


# ---------------------------------------------------------------- schema

def _fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise Invalid("fields")


def _whole(value, low, high):
    # bool is a subclass of int, so the exact type is compared.
    if type(value) is not int or not low <= value <= high:
        raise Invalid("integer")


def _choice(value, allowed):
    if type(value) is not str or value not in allowed:
        raise Invalid("choice")


def validate(document):
    """Raise Invalid unless the decoded document matches the schema exactly."""
    _fields(document, ("version", "ticket", "impact", "as_of", "events"))
    _whole(document["version"], 1, 1)
    if type(document["ticket"]) is not str or not TICKET.fullmatch(document["ticket"]):
        raise Invalid("ticket")
    _choice(document["impact"], IMPACTS)
    _whole(document["as_of"], 0, MAX_MINUTE)
    if type(document["events"]) is not list or len(document["events"]) > MAX_EVENTS:
        raise Invalid("events")
    for event in document["events"]:
        _fields(event, ("minute", "signal", "state"))
        _whole(event["minute"], 0, document["as_of"])
        _choice(event["signal"], SIGNALS)
        _choice(event["state"], STATES)


# ---------------------------------------------------------------- analysis

def build_timeline(events):
    """Return the distinct events in order as (minute, signal, state). Old and contradictory events stay."""
    distinct = {(event["minute"], event["signal"], event["state"]) for event in events}
    return sorted(distinct, key=lambda e: (e[0], SIGNALS.index(e[1]), STATES.index(e[2])))


def classify(signal, timeline, as_of):
    """Judge one signal by its latest minute only. Age is checked first, so an old tie is stale."""
    minutes = [minute for minute, name, _ in timeline if name == signal]
    if not minutes:
        return "missing"
    latest = max(minutes)
    if as_of - latest > FRESH_MINUTES:
        return "stale"
    states = {state for minute, name, state in timeline if name == signal and minute == latest}
    if len(states) > 1:
        return "conflict"
    return "active" if "FAIL" in states else "healthy"


def rank_runbooks(active):
    """Return (id, score) for every runbook with an active signal, best score first and then by id."""
    scores = [(name, sum(signal in active for signal in needed)) for name, _, needed in RUNBOOKS]
    return sorted((row for row in scores if row[1]), key=lambda row: (-row[1], row[0]))


def open_checks(timeline, evidence):
    """List unresolved signals for plausible but incomplete runbooks, in runbook and signal order."""
    # Keep the last failure as a reason to check again even when both signals age out.
    # A newer pass supersedes the failure. A tie at the latest minute leaves it open.
    latest = {signal: minute for minute, signal, _ in timeline}
    leads = {signal for minute, signal, state in timeline if minute == latest[signal] and state == "FAIL"}
    unknown = {signal: kind.upper() for kind in ("missing", "stale", "conflict") for signal in evidence[kind]}
    checks = []
    for book, _, pair in RUNBOOKS:
        if leads.isdisjoint(pair) or any(signal in evidence["healthy"] for signal in pair):
            continue
        for signal in sorted(pair, key=SIGNALS.index):
            if signal in unknown:
                checks.append({"runbook": book, "check": signal, "reason": unknown[signal]})
    return checks


def decide(impact, evidence, complete, checks):
    """Return the decision and reason of the first rule that applies."""
    if impact == "SITE" and evidence["active"]:
        return "ESCALATE", "SITE_IMPACT"
    if evidence["conflict"]:
        return "REVIEW", "CONFLICT"
    if len(complete) > 1:
        return "REVIEW", "AMBIGUOUS"
    if complete and checks:
        return "REVIEW", "OPEN_ALTERNATIVES"
    if complete:
        return "ESCALATE", "MATCHED"
    if evidence["active"]:
        return "COLLECT", "PARTIAL"
    if evidence["stale"] or evidence["missing"]:
        return "COLLECT", "INCOMPLETE"
    return "MONITOR", "ALL_CLEAR"


def analyze(document, *, legacy=False):
    """Return the report for a validated document. The document is not changed."""
    timeline = build_timeline(document["events"])
    evidence = {"active": [], "healthy": [], "stale": [], "conflict": [], "missing": []}
    for signal in SIGNALS:
        evidence[classify(signal, timeline, document["as_of"])].append(signal)
    matches = rank_runbooks(evidence["active"])
    complete = [name for name, score in matches if score == COMPLETE]
    checks = [] if legacy else open_checks(timeline, evidence)
    decision, reason = decide(document["impact"], evidence, complete, checks)
    names = {name: hypothesis for name, hypothesis, _ in RUNBOOKS}
    report = {
        "ticket": document["ticket"],
        "timeline": [{"minute": minute, "signal": signal, "state": state} for minute, signal, state in timeline],
        "active": evidence["active"],
        "stale": evidence["stale"],
        "conflict": evidence["conflict"],
        "missing": evidence["missing"],
        "matches": [{"id": name, "score": score} for name, score in matches],
        "hypothesis": names[complete[0]] if len(complete) == 1 and not checks else None,
        "decision": decision,
        "reason": reason,
    }
    if not legacy:
        report["not_ruled_out"] = checks
    return report


def render(value):
    """One line of ASCII JSON with sorted keys and no spaces."""
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def triage(raw, *, legacy=False):
    """Return (exit code, output bytes) for the bytes of one document."""
    try:
        document = parse(raw)
        validate(document)
    except Invalid:
        return 2, render({"error": "INVALID"})
    report = analyze(document, legacy=legacy)
    return int(report["decision"] != "MONITOR"), render(report)


# ---------------------------------------------------------------- command

def read_document():
    """Read to end of file, or stop at the first byte over the limit without waiting for the rest."""
    data = b""
    while len(data) <= MAX_BYTES:
        try:
            chunk = os.read(0, MAX_BYTES + 1 - len(data))
        except BlockingIOError:
            select.select([0], [], [])
            continue
        if not chunk:
            break
        data += chunk
    return data


def write_all(data):
    """Write every byte to standard output, waiting when a non-blocking stream is full."""
    while data:
        try:
            sent = os.write(1, data)
        except BlockingIOError:
            select.select([], [1], [])
            continue
        if sent <= 0:
            raise OSError("no progress")
        data = data[sent:]


def main(args):
    try:
        try:
            if args and args != ["--legacy"]:
                code, output = 2, render({"error": "USAGE"})
            else:
                code, output = triage(read_document(), legacy=bool(args))
        except OSError:
            code, output = 3, render({"error": "IO_ERROR"})
        try:
            write_all(output)
        except OSError:
            # Standard output itself failed. A second message could only land after a partial first one.
            return 3
        return code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
