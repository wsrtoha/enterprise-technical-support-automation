"""Shared helpers: the module under test, small document builders and a runner for the real command."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRIAGE = ROOT / "triage.py"
SIGNALS = ("QUEUE", "WORKER", "STORE", "CAPACITY", "CLIENT", "SESSION")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


triage = load("triage_under_test", TRIAGE)
INVALID = b'{"error":"INVALID"}\n'
USAGE = b'{"error":"USAGE"}\n'
IO_ERROR = b'{"error":"IO_ERROR"}\n'


def event(signal, state, minute=100):
    return {"minute": minute, "signal": signal, "state": state}


def ticket(*events, **changes):
    """A valid ticket at minute 100. With no events given, all six signals pass."""
    value = {"version": 1, "ticket": "T001", "impact": "TEAM", "as_of": 100,
             "events": list(events) or [event(signal, "PASS") for signal in SIGNALS]}
    value.update(changes)
    return value


def encode(value):
    return json.dumps(value).encode("utf-8")


def report(*events, **changes):
    """The report for a ticket that must be valid."""
    value = ticket(*events, **changes)
    triage.validate(value)
    return triage.analyze(value)


def run_cli(data=b"", args=(), **options):
    proc = subprocess.run([sys.executable, "-B", str(TRIAGE), *args], input=data, capture_output=True, timeout=60,
                          **options)
    return proc.returncode, proc.stdout, proc.stderr
