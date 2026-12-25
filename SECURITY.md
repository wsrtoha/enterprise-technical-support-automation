# Security

## What a run can do

One run of `triage.py` reads at most 16385 bytes from standard input and writes one line to standard output. It opens no other file for data, starts no process and uses no network. The rules ignore the clock and the environment. Tests check this with a Python audit hook and a review of the source.

`demo/run_demo.py` starts `triage.py` as a child process. With `--output` it also creates one new directory with two files.

## Untrusted input

- Input is treated as hostile text. Size and nesting are bounded before the JSON decoder runs.
- Any malformed byte, duplicate key, wrong type or value out of range rejects the whole document.
- Error messages are fixed strings. Input never reaches an error message.
- A valid report repeats only the ticket id, minutes, signal names and states. Each comes from a fixed form, range or list, so a report cannot carry customer text.

The Python interpreter and the checkout are trusted. A changed `triage.py` or a hostile interpreter is out of scope.

## What a report must not be used for

Do not connect the output to an automatic action. ESCALATE is a recommendation to a person. It gives no permission to restart, change or close anything.

## Reporting a problem

Open an issue in this repository. Use invented tickets like those in `examples/`. Please leave out real tickets, names, addresses, host names and logs.
