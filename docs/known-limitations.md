# Known limitations

These limits apply to version 0.2.0.

| ID | Limitation |
|---|---|
| L-1 | All data is synthetic. The tool has not been compared with real tickets or real incidents. |
| L-2 | A hypothesis names a complete pair after the available leads have been checked. It is not a confirmed cause. An entirely unobserved fault can still exist. |
| L-3 | The four runbooks and six signals are fixed. An incident outside them can show up as leads, as a misleading match or not at all. |
| L-4 | MONITOR means that six signals passed recently. It does not mean that the service is healthy. |
| L-5 | The tool trusts each event as given. It cannot see a wrong minute or a wrong state. |
| L-6 | Minutes are whole numbers on one shared clock. Two events in the same minute have no order. |
| L-7 | One freshness limit applies to every signal. |
| L-8 | When a signal fails and recovers several times, only its latest minute counts. The pattern is visible in the timeline but not evaluated. |
| L-9 | If standard output fails partway, the reader may hold an incomplete line. The same can happen after Ctrl-C during the write. Exit 3 or 130 is the only reliable sign. |
| L-10 | Python can fail before `triage.py` starts, for example when standard input is a directory. Python then prints its own message and exit code. Ctrl-C behaves the same way while Python starts, while it compiles and loads `triage.py`, or while it shuts down. |
| L-11 | The program waits as long as the sender keeps the stream open. It has no timeout. |
| L-12 | A killed demonstration run can leave partial output behind. Ctrl-C after the last file is written leaves the complete output. While Python starts or shuts down, Ctrl-C can end the runner with Python's own message and exit code. |
