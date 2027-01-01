# Run card: 2026-12-25-plan-b

Filled from the build manifests. Each TODO line asks you something. Write over it in your
own words, in any format; `none` is an answer. Rebuilding the card keeps what you wrote.
`dr runs` counts the lines that still start with TODO.

## Environment

| | |
|---|---|
| Run ID | `2026-12-25-plan-b` |
| Date | 2026-12-25 |
| Repository | commit `c7a460a` |
| Working tree | DIRTY at compile time |
| Compiler | dr 0.2.0 |
| Card rebuilt | 2027-01-01, commit `d16ead1` |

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

## workshop-rewrites

As typed:

```
python -m dr workshop --run plan-b --voices TARE --label rewrites --dial-trial --rewrites
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr workshop --voices TARE --rewrites --dial-trial --specimen runs/2026-12-25-plan-b/specimen.txt --unit line --out runs/2026-12-25-plan-b/workshop-rewrites
```

| | |
|---|---|
| Request line | `workshop this specimen`<br>`confinement rewrites`<br>`dial trial` |
| Framework | `.` |
| Files | 8 |
| Characters | 1,606,340 |
| Token estimate | 401,585 |
| Prompt sha256 | `068d4a8b3a062c1f` |

Load set:

- `0-poetics-boot-hollow-v0_24.md` 0.24 `122517255df57514`
- `0a-portable-poetics-kernel-v0_3_20.md` 0.3.20 `43ebcf1bfde81f29`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`
- `7-device-inventory-extended-v0_5.md` 0.5 `ccb0c2ba2c824cbb`
- `12-confinement-inventory-v0_17.md` 0.17 `e73f4e830a312dff`
- `13-speaker-dials-v0_3.md` 0.3 `5e0180e43cb25db1`
- `3-kowit-voice-module-v0_3_1.md` 0.3.1 `4aaed5c08b8ef5f0`
- `3a-workshop-v0_7_4.md` 0.7.4 `c025be209c000561`

Model: Muse Chat
Told: Muldoon kind of leaves me cold,  not sure why some  of it is ok,  but there's so much of it I wonder if I should shovel through any more of it.   Let's workshop with rewrites and the tare voice the muldoon plan-b here in this self-contained prompt file.
TODO Fired: what fired, what stood down, what was switched off. After `--all`, the reply ends with it.

## Specimen

| | |
|---|---|
| Path | `runs\2026-12-25-plan-b\specimen.txt` |
| sha256 | `8b7b6b353272e819` |

TODO Source: where the text came from, and anything you changed or confirmed in it.

## Checks run by the operator after the fact

TODO Checks: what you checked yourself, such as the `dr verify` figures or a line number.

## Limitations

TODO Limits: anything the run couldn't settle.
