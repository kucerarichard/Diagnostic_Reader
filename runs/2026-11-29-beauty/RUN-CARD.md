# Run card: 2026-11-29-beauty

Filled from the build manifests. Lines marked TODO are the operator's; a card with
TODO left in it is an incomplete record.

## Environment

| | |
|---|---|
| Run ID | `2026-11-29-beauty` |
| Date | 2026-11-29 |
| Repository | commit `ed7d0de` |
| Working tree | DIRTY at compile time |
| Compiler | dr 0.2.0 |

## read

As typed:

```
python -m dr read --run beauty --specimen ../carson_the_beauty.txt --split-on=--- --voices ASSAY --vise --spine ASSAY --author "Anne Carson" --edition "The Beauty Of The Husband. A fictional essay in 29 tangos" --copyright "in copyright" --provenance "front matter dedication in three parts, excerpted; in the source each part's Keats epigraph stands above its title, and the titles are hoisted into the card here so the epigraphs fall below them"
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr read --sidecar --voices ASSAY --vise --spine ASSAY --specimen runs/2026-11-29-beauty/specimen-1.txt --specimen runs/2026-11-29-beauty/specimen-2.txt --specimen runs/2026-11-29-beauty/specimen-3.txt --unit line --out runs/2026-11-29-beauty/read
```

| | |
|---|---|
| Request line | `Full sidecar. ASSAY verdict. VISE verdict, ASSAY spine.` |
| Framework | `.` |
| Files | 6 |
| Characters | 1,233,599 |
| Token estimate | 308,399 |
| Prompt sha256 | `8cab03d81548ae35` |

Load set:

- `0-poetics-boot-hollow-v0_21.md` 0.21 `9db3c56e6e3f2272`
- `0a-portable-poetics-kernel-v0_3_19.md` 0.3.19 `2f408d84625414dd`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`
- `7-device-inventory-extended-v0_4.md` 0.4 `4dde79df1df0c4b3`
- `1-rother-voice-module-v0_3_1.md` 0.3.1 `39e47be1b787f0e8`
- `4-gonzo-mode-v0_3_1.md` 0.3.1 `5edf9267357552ec`

TODO which model executed this prompt, and how it was delivered.
TODO what the model was told beyond the prompt. This is part of the condition
     and is recorded nowhere else.

TODO what fired, what stood down, and what the output reports as switched off.

## Specimen

| | |
|---|---|
| Path | `runs\2026-11-29-beauty\specimen-1.txt` |
| sha256 | `f388faedbcc8ddb7` |

TODO anything about the specimen the card cannot carry: how it was
     supplied, what was normalized, and whether the copyright status
     constrains the output.

## Checks run by the operator after the fact

TODO what was verified by hand rather than taken from the executor's report.

## Limitations

TODO fidelity limits, absent files, anything the run could not establish.
