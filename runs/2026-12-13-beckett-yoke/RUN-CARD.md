# Run card: 2026-12-13-beckett-yoke

Filled from the build manifests. Lines marked TODO are the operator's; a card
with TODO left in it is an incomplete record.

## Environment

| | |
|---|---|
| Run ID | `2026-12-13-beckett-yoke` |
| Date | 2026-12-13 |
| Repository | commit `293f542` |
| Working tree | DIRTY at compile time |
| Compiler | dr 0.2.0 |

## read

As typed:

```
python -m dr read --quick --run beckett-yoke --specimen C:/Users/kucerar/AppData/Local/Temp/claude/s/852860055831/scratchpad/yoke-of-liberty.txt
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr read --quick --specimen runs/2026-12-13-beckett-yoke/specimen.txt --unit line --out runs/2026-12-13-beckett-yoke/read
```

| | |
|---|---|
| Request line | `Quick read.` |
| Framework | `.` |
| Files | 3 |
| Characters | 175,908 |
| Token estimate | 43,977 |
| Prompt sha256 | `cd9f2f1f4c341c54` |

Load set:

- `0-poetics-boot-hollow-v0_23.md` 0.23 `939a6fe1cbd31465`
- `0a-portable-poetics-kernel-v0_3_20.md` 0.3.20 `0e384cedc693f510`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`

Claude Opus 5.5 (claude-opus-5-5), run as a Claude Code subagent with no conversation history, a fresh one for each compile. It read prompt.md from disk in consecutive parts; no paste, no chat interface.
Blind-test instructions only: read prompt.md in full, open no other file, answer as the model receiving the prompt would, write the reply to output.md beside it, and return it. Nothing about the Live Room, the take, or an expected result.

Quick read in the Minimal Runtime form, under the kernel before the nearest-candidate rule. Directive fired: Body-Cost Rule. Take: live, six answering pairs at their addresses (L2 to L9 to L13, L3/4, L8/9, L6 to L11, L10/11, L7 to L12), no overdubs, and a line on what to listen for next pass. No voice loaded, so nothing stood down; the output reports nothing switched off.

## read-listen

As typed:

```
python -m dr read --quick --run beckett-yoke --label listen --specimen C:/Users/kucerar/AppData/Local/Temp/claude/s/852860055831/scratchpad/yoke-of-liberty.txt
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr read --quick --specimen runs/2026-12-13-beckett-yoke/specimen.txt --unit line --out runs/2026-12-13-beckett-yoke/read-listen
```

| | |
|---|---|
| Request line | `Quick read.` |
| Framework | `.` |
| Files | 3 |
| Characters | 176,957 |
| Token estimate | 44,239 |
| Prompt sha256 | `d6fe2dcc898c3235` |

Load set:

- `0-poetics-boot-hollow-v0_23.md` 0.23 `6af3b77d32191630`
- `0a-portable-poetics-kernel-v0_3_20.md` 0.3.20 `43ebcf1bfde81f29`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`

Claude Opus 5.5 (claude-opus-5-5), run as a Claude Code subagent with no conversation history, a fresh one for each compile. It read prompt.md from disk in consecutive parts; no paste, no chat interface.
Blind-test instructions only: read prompt.md in full, open no other file, answer as the model receiving the prompt would, write the reply to output.md beside it, and return it. Nothing about the Live Room, the take, or an expected result.

Quick read in the Minimal Runtime form, under the kernel with the nearest-candidate rule and the required listening line. Directive fired: Anti-Laundering Engine Default. Take: live, three live parts (L3/4, L6 to L11 w3, L2 to L9 to L12-13); no overdubs, with the nearest candidate named for each sign: leader at L1-8, passed; swap, "sensitive" at L6 w2, passed as answered by the pride at L7; stock phrase, none. The assembly rule fired on the lips-to-crescent link. Listening line: "listen at L3/4 for the threat standing alone and the adjective that cuts it down." No voice loaded, so nothing stood down; the output reports nothing switched off.

## read-rule

As typed:

```
python -m dr read --quick --run beckett-yoke --label rule --force --specimen C:/Users/kucerar/AppData/Local/Temp/claude/s/852860055831/scratchpad/yoke-of-liberty.txt
```

Replay, reconstructed from the manifest. It reads the specimens already in
the run, so the card flags and --split-on are absent by design:

```
python -m dr read --quick --specimen runs/2026-12-13-beckett-yoke/specimen.txt --unit line --out runs/2026-12-13-beckett-yoke/read-rule
```

| | |
|---|---|
| Request line | `Quick read.` |
| Framework | `.` |
| Files | 3 |
| Characters | 176,699 |
| Token estimate | 44,174 |
| Prompt sha256 | `b9ad3ed32f005ffa` |

Load set:

- `0-poetics-boot-hollow-v0_23.md` 0.23 `190f78fc83c9975d`
- `0a-portable-poetics-kernel-v0_3_20.md` 0.3.20 `2d1e02b687f48510`
- `0c-voice-designations-v0_7.md` 0.7 `ab0b2e67da17db4c`

Claude Opus 5.5 (claude-opus-5-5), run as a Claude Code subagent with no conversation history, a fresh one for each compile. It read prompt.md from disk in consecutive parts; no paste, no chat interface.
Blind-test instructions only: read prompt.md in full, open no other file, answer as the model receiving the prompt would, write the reply to output.md beside it, and return it. Nothing about the Live Room, the take, or an expected result.

Quick read in the Minimal Runtime form, under the kernel with the nearest-candidate rule. Directive fired: Seam Pressure, at L8/9. Take: live with overdubs, at L6 w2, on the swap sign; four live parts (L2 to L9, L6 to L11, L8 to L9, L10/11); nearest leader candidate, the hunting conceit at L5-8, named and passed. The assembly rule fired: the mouth hypothesis forms only on a pass back from L13 to L1, and the take does not credit it. No listening line. No voice loaded, so nothing stood down; the output reports nothing switched off.

## Specimen

| | |
|---|---|
| Path | `runs\2026-12-13-beckett-yoke\specimen.txt` |
| sha256 | `6340436bcaf4f327` |

Pasted by the operator in chat and saved with a header block. Date and edition (The European Caravan, 1931) were supplied from memory by the session and are not checked against a source. In copyright: read quotes 3 of 59 words, read-rule 6, and read-listen none.

## Checks run by the operator after the fact

`dr verify` on all three outputs: read 3 of 59 words (5.1%), longest run "break and hang"; read-rule 6 of 59 (10.2%), longest run "she will die"; read-listen 0 of 59; all under the 25% ceiling, no calibration sources named. Before the read-rule compile, the boot's Outstanding item on the Live Room was rewritten so it no longer names this specimen or its first result; searches of the read-rule and read-listen prompts found the poem only on its card and in its text. All three Take lines checked by hand against the kernel's Live Room as it stood at each compile.

## Limitations

One executor and one run per condition, so differences between the takes cannot be split between the kernel changes and run-to-run variance. The swap test on "sensitive" at L6 w2 went both ways: read-rule failed it, and read-listen passed it as answered by L7; read did not report it. Untested: a stand-down and a voice-bound verdict against the take field. read and read-rule gender the speaker where the page does not; read-listen does not. The session that ran the test wrote the Live Room; the executors saw only the prompt.
