# runs/manual-tier1

Four regression cases compiled at Tier 1 and cut down to their wrappers, in November 2026,
for the manual procedure in `regression/tools/README.md`. None of them was ever run. They
are the last artifact of the attempt the suite was abandoned over, and they are kept beside
`regression/run-record-2026-11-23-R1.md` for the same reason it is.

| | Case | Wrapper | Attachments |
|---|---|---|---|
| `R1/` | Bootstrap and designation integrity | 9,528 | 5 |
| `R2/` | Dependency handling | 9,601 | 5 |
| `R4/` | Voice separation | 9,291 | 5 |
| `R9/` | Canon scan | 8,791 | 4 |

Each holds a `build-manifest.json` and a `reader-wrapper.md`. The `reader-prompt.md` each
was cut from is gitignored, like every prompt under `runs/`, and regenerates from the
manifest.

## They are pinned to a bundle that has moved

Every one of these four names `0-poetics-boot-hollow-v0_19.md` in its LOAD SET. The boot is
at 0.21. There is no file on disk under the old name and `make-tier1-snapshot.py` will not
produce one, so a wrapper here cannot be run as written: the attachments it asks for do not
exist, and attaching the current ones gives a condition that matches no manifest. That is
the failure `regression/tools/README.md` warns about under its own procedure, arrived at
from the other direction.

They are readable as a record of what the condition was and not runnable as a condition.
To run one of these cases today, follow the procedure in `regression/tools/README.md`,
which compiles against a fresh snapshot and cuts a fresh wrapper. The result will be a
different condition from the one stored here, correctly so, and the manifests here are what
to diff it against if the difference matters.

Nothing in the repository reads this directory. Deleting it loses the four conditions and
nothing else.
