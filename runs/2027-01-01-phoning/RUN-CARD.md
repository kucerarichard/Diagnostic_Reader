# Run card: 2027-01-01-phoning

Filled from the build manifests. Each TODO line asks you something. Write over it in your
own words, in any format; `none` is an answer. Rebuilding the card keeps what you wrote.
`dr runs` counts the lines that still start with TODO.

## Environment

| | |
|---|---|
| Run ID | `2027-01-01-phoning` |
| Date | 2027-01-01 |
| Repository | commit `d16ead1` |
| Working tree | DIRTY at compile time |
| Compiler | dr 0.2.0 |
| Card rebuilt | 2027-01-01, commit `d16ead1` |

## workshop-whole

As typed:

```
python -m dr workshop --run phoning --voices TARE --rewrite-whole --label whole --specimen specimen.txt --no-dial-trials
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr workshop --voices TARE --no-dial-trials --rewrite-whole --specimen runs/2027-01-01-phoning/specimen.txt --unit line --out runs/2027-01-01-phoning/workshop-whole
```

| | |
|---|---|
| Request line | `workshop this specimen`<br>`no dial trials`<br>`rewrite the whole poem, one section at a time` |
| Framework | `.` |
| Files | 7 |
| Characters | 1,560,866 |
| Token estimate | 390,216 |
| Prompt sha256 | `fcc924c6d80ff715` |

Load set:

- `0-poetics-boot-hollow-v0_25.md` 0.25 `279a8cebceb43ae2`
- `0a-portable-poetics-kernel-v0_3_21.md` 0.3.21 `862c57416af82d5f`
- `0c-voice-designations-v0_8.md` 0.8 `a1532be2efb3803e`
- `7-device-inventory-extended-v0_5.md` 0.5 `ccb0c2ba2c824cbb`
- `12-confinement-inventory-v0_17.md` 0.17 `e73f4e830a312dff`
- `3-kowit-voice-module-v0_3_1.md` 0.3.1 `4aaed5c08b8ef5f0`
- `3a-workshop-v0_7_5.md` 0.7.5 `b71e5f963da99853`

TODO Model: which model ran it, and how it got the prompt.
TODO Told: anything you said to the model besides the prompt, or "nothing".
TODO Fired: what fired, what stood down, what was switched off. After `--all`, the reply ends with it.

## workshop-whole-inscription

As typed:

```
python -m dr workshop --run phoning --label whole-inscription --rewrite-whole --rewrite-under "found inscription" --no-dial-trials --force

Followup Prompt: redo section 1, and put the inscription on something that belongs to the phone, such as a do-not-call notice, instead of the picture house
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr workshop --voices TARE --rewrite-under "found inscription" --no-dial-trials --rewrite-whole --specimen runs/2027-01-01-phoning/specimen.txt --unit line --out runs/2027-01-01-phoning/workshop-whole-inscription
```

| | |
|---|---|
| Request line | `workshop this specimen`<br>`rewrite under found inscription`<br>`no dial trials`<br>`rewrite the whole poem, one section at a time` |
| Framework | `.` |
| Files | 7 |
| Characters | 1,560,898 |
| Token estimate | 390,224 |
| Prompt sha256 | `2182e0e5ff3ca595` |

Load set:

- `0-poetics-boot-hollow-v0_25.md` 0.25 `279a8cebceb43ae2`
- `0a-portable-poetics-kernel-v0_3_21.md` 0.3.21 `862c57416af82d5f`
- `0c-voice-designations-v0_8.md` 0.8 `a1532be2efb3803e`
- `7-device-inventory-extended-v0_5.md` 0.5 `ccb0c2ba2c824cbb`
- `12-confinement-inventory-v0_17.md` 0.17 `e73f4e830a312dff`
- `3-kowit-voice-module-v0_3_1.md` 0.3.1 `4aaed5c08b8ef5f0`
- `3a-workshop-v0_7_5.md` 0.7.5 `b71e5f963da99853`

TODO Model: which model ran it, and how it got the prompt.
TODO Told: anything you said to the model besides the prompt, or "nothing".
TODO Fired: what fired, what stood down, what was switched off. After `--all`, the reply ends with it.

## workshop-whole-summons

As typed:

```
python -m dr workshop --run phoning --label whole-summons --rewrite-whole --rewrite-under "unanswered summons" --no-dial-trials --force
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr workshop --voices TARE --rewrite-under "unanswered summons" --no-dial-trials --rewrite-whole --specimen runs/2027-01-01-phoning/specimen.txt --unit line --out runs/2027-01-01-phoning/workshop-whole-summons
```

| | |
|---|---|
| Request line | `workshop this specimen`<br>`rewrite under unanswered summons`<br>`no dial trials`<br>`rewrite the whole poem, one section at a time` |
| Framework | `.` |
| Files | 7 |
| Characters | 1,560,899 |
| Token estimate | 390,224 |
| Prompt sha256 | `14ca955413ebd29c` |

Load set:

- `0-poetics-boot-hollow-v0_25.md` 0.25 `279a8cebceb43ae2`
- `0a-portable-poetics-kernel-v0_3_21.md` 0.3.21 `862c57416af82d5f`
- `0c-voice-designations-v0_8.md` 0.8 `a1532be2efb3803e`
- `7-device-inventory-extended-v0_5.md` 0.5 `ccb0c2ba2c824cbb`
- `12-confinement-inventory-v0_17.md` 0.17 `e73f4e830a312dff`
- `3-kowit-voice-module-v0_3_1.md` 0.3.1 `4aaed5c08b8ef5f0`
- `3a-workshop-v0_7_5.md` 0.7.5 `b71e5f963da99853`

TODO Model: which model ran it, and how it got the prompt.
TODO Told: anything you said to the model besides the prompt, or "nothing".
TODO Fired: what fired, what stood down, what was switched off. After `--all`, the reply ends with it.

## Specimen

| | |
|---|---|
| Path | `runs\2027-01-01-phoning\specimen.txt` |
| sha256 | `ed69051405ebd1cc` |

TODO Source: where the text came from, and anything you changed or confirmed in it.

## Checks run by the operator after the fact

TODO Checks: what you checked yourself, such as the `dr verify` figures or a line number.

## Limitations

TODO Limits: anything the run couldn't settle.
