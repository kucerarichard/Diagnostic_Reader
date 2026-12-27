# tools

Scripts that run beside the compiler. Standard library only, Python 3.9 or later, like `dr`.
None of them calls a model. The regression harness has its own in `regression/tools/`.

| Script | Does |
|---|---|
| `run-card.py` | starts a RUN-CARD.md for a run directory, filled from the build manifests |
| `martino-transcribe.py` | Tool 1 of `15-martino-extraction`: letters to notes |

## run-card.py

```
python tools/run-card.py my-run
```

The run goes by short name, dated folder name, or path, as with `dr --run`. On a
card that exists, it adds a section for each new compile and keeps your notes. `--force`
used to be required for that; it is still accepted and does nothing.

`build-manifest.json` records the condition and nothing about the run. That is deliberate:
it carries no timestamp so that identical inputs produce an identical manifest. What it
therefore cannot carry is the command, the date, the repository state, which model executed
the prompt, and what that model was told beyond the prompt. Suite section 5 asks for all of
those, and without them a run is not reproducible by anyone who was not in the room.

The script fills what it can read from the manifests, including a reconstruction of the
command from the parsed request, and writes the rest as TODO lines. A card with TODO left in
it is an incomplete record.

It reads every compile in the run directory, so re-running it after each compile keeps one
card current for the whole run: a read, a workshop and a labelled variant come back as three
commands under three headings, each with its own hashes.

`python -m dr runs` reports which run cards are still stubs and which have TODO lines left,
so there is no need to remember which runs this was last run against.

The command is rebuilt from the request as the compiler parsed it, not from what was typed,
and the test that matters is whether running it back compiles the same prompt. The suite
round-trips every task for that: compile, reconstruct, re-run, compare the prompt sha256.

### The two commands

Each task gets two command blocks, and they are not the same command.

**Replay** is reconstructed from the manifest. It compiles the same prompt from the
specimens already in the run. Two flags are deliberately absent from it and their absence
is correct: the card flags are gone because they were written into the specimen files the
command reads, and `--split-on` is gone because the pieces it cut are those files.
Repeating either would be wrong, and neither changes the prompt.

**As typed** is the command you actually ran. The compile writes it to `command.txt`
beside its own manifest and this reads it from there, so for any run compiled since that
landed there is nothing to paste. For the Carson run the two commands differ a good deal,
because the typed one did work that the replay command no longer has to do:

```
python -m dr read --run beauty --specimen ../carson_the_beauty.txt --split-on=--- \
    --voices ASSAY --vise --spine ASSAY --author "Anne Carson" --edition "..." \
    --copyright "in copyright" --provenance "..."
```

```
python -m dr read --sidecar --voices ASSAY --vise --spine ASSAY \
    --specimen runs/2026-11-29-beauty/specimen-1.txt --specimen ...-2.txt \
    --specimen ...-3.txt --unit line --out runs/2026-11-29-beauty/read
```

The typed one reads one source file, cuts it into three, and writes the cards. The replay
one reads the three files that came out and names the sidecar explicitly, since `--run`
is how the first command chose the output path and `--sidecar` is what the resolver made
of a bare `read`. Both compile the same prompt from here on; only the first one would
rebuild the run from the source.

The typed one is what you will search for in six months, and the shell history is not
where it will be. A run compiled before `command.txt` existed has an empty block to fill
by hand; an update carries a hand-filled block forward to the new card, so re-running the
script after each compile costs nothing either way. Notes are carried the
same way, in any format and anywhere on the card, and so are the original date and commit.
Only a block of TODO lines nobody touched is rewritten. The previous card is also kept at
`RUN-CARD.prev.md`. That file is gitignored;
`command.txt` is not, because it is part of the record.

The field most worth filling by hand is what the executor was told beyond the prompt. When a
prompt is handed to an agent rather than pasted into a chat, the surrounding instructions are
part of the condition, and they are recorded nowhere else at all.

Worked examples: `runs/2026-11-27-slab/RUN-CARD.md` and
`runs/2026-11-27-couriers/RUN-CARD.md`, both written by hand before this script existed.

## martino-transcribe.py

```
python tools/martino-transcribe.py COLTRANE TENOR --compact
python tools/martino-transcribe.py "Dare frame thy fearful symmetry" --tonic C
python tools/martino-transcribe.py --file path/to/specimen.txt --max-lines 4
```

The letter-scale mapping from `15-martino-extraction`, Tool 1. Maps the twenty-six letters
onto the seven natural notes, cycling, so a word has a pitch sequence. `--tonic` chooses
which natural note is degree 1 and defaults to A, the source's own setting; moving it picks a
mode, moves the wrap, and changes the contour, while the notes stay where they are.

It generates material, not findings. The mapping reads spelling, and English spelling is not
sound, so the output is not how a line sounds. The extraction's Tool 1 states what it can and
cannot show, and the failure mode to watch is treating a landing-note mismatch as a rhyme
finding when it is a spelling finding.
