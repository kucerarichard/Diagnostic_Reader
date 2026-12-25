# Run card: 2026-12-25-plan-b

Filled from the build manifests. Lines marked TODO are the operator's; a card
with TODO left in it is an incomplete record.

## Environment

| | |
|---|---|
| Run ID | `2026-12-25-plan-b` |
| Date | 2026-12-25 |
| Repository | commit `c7a460a` |
| Working tree | DIRTY at compile time |
| Compiler | dr 0.2.0 |

## read

As typed:

```
python -m dr read --run plan-b --triangulate --voices ASSAY PLUMB --vise --specimen ".\muldoon_plan-b.txt"
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr read --triangulate --voices ASSAY PLUMB --vise --spine ASSAY --specimen runs/2026-12-25-plan-b/specimen.txt --unit line --out runs/2026-12-25-plan-b/read
```

| | |
|---|---|
| Request line | `Triangulate ASSAY and PLUMB. VISE verdict, ASSAY spine.` |
| Framework | `.` |
| Files | 7 |
| Characters | 1,759,125 |
| Token estimate | 439,781 |
| Prompt sha256 | `8160e20da37b40ac` |

Load set:

- `0-poetics-boot-hollow-v0_24.md` 0.24 `122517255df57514`
- `0a-portable-poetics-kernel-v0_3_20.md` 0.3.20 `43ebcf1bfde81f29`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`
- `7-device-inventory-extended-v0_5.md` 0.5 `ccb0c2ba2c824cbb`
- `1-rother-voice-module-v0_3_1.md` 0.3.1 `39e47be1b787f0e8`
- `2-harris-voice-module-v0_3_1.md` 0.3.1 `4b16764b0761f1d1`
- `4-gonzo-mode-v0_3_1.md` 0.3.1 `5edf9267357552ec`

Model:  Muse.  
Told here is a completely self-contained reading from Paul Muldoon.

TODO what fired, what stood down, and what the output reports as switched off.

## Specimen

| | |
|---|---|
| Path | `runs\2026-12-25-plan-b\specimen.txt` |
| sha256 | `8b7b6b353272e819` |

TODO anything about the specimen the card cannot carry: how it was
     supplied, what was normalized, and whether the copyright status
     constrains the output.

## Checks run by the operator after the fact

TODO what was verified by hand rather than taken from the executor's report.

## Limitations

TODO fidelity limits, absent files, anything the run could not establish.
