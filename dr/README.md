# dr: Diagnostic Reader prompt compiler

`dr` turns an operator request into the set of framework files a model needs, in the boot's load order, with the request written as the plain-language form the kernel recognizes. It replaces the chat-shell practice of uploading framework files by hand and typing "workshop this specimen" into the context. The regression harness in `regression/` is one consumer of the same loader.

Standard library only. Python 3.9 or later. Run it from the repository root as `python -m dr`. Specimens are text; the compiler takes no images.

```
$ python -m dr read --specimen tyger.txt --title "The Tyger" --author "William Blake" --date 1794 --out run-tyger
Wrote 2 files to run-tyger
  prompt.md: 880,839 chars; sha256 b515bd39c3f0a8b4
  build-manifest.json
Request line: Full sidecar. ASSAY verdict.
~220,209 tokens at 4 chars/token; 5 framework files; Full Monty State absent
```

`prompt.md` is the one thing you paste into a chat model.

## Why a compiler

The full framework is 5.4 MB, about 1.3 million tokens, which no model context holds. The README's minimal sets by task are what make a run possible, and until now they lived only in prose:

```
$ python -m dr explain read --quick
...
Total: 167 KB across 3 files; ~41,705 tokens at 4 chars/token

$ python -m dr explain workshop --dial-trial
...
Total: 1.58 MB across 8 files; ~396,182 tokens at 4 chars/token
```

The resolver computes those sets from `framework-registry.json`, closes them over hard dependencies (DATUM pulls `11`, the battery pulls `7`), checks version floors against the files on disk, and records why every file is present.

## Commands

### read, workshop, scan, extract

Compile a prompt into `--out` (default `compiled-run/`). The output is `prompt.md`, or `prompt-partNofM.md` with `--part-size`, plus `build-manifest.json`.

The prompt holds, in order:

1. A header: generator version, task, voices, Full Monty State, and a notice that the compiler performed the load step and the model should treat the files that follow as loaded and switch off any procedure whose file is absent.
2. The load set as a table: step, file, version, sha256.
3. Withheld and excluded files, when any.
4. Every framework file, fenced and labeled with its load step, name, and designation.
5. The specimen card and the specimen text, fenced, with the specimen's sha256.
6. The account (DATUM) or supplied corpus (scan), when given.
7. The load set again, as a short table with any withheld files named, so the model's loading report is written next to the inventory rather than from memory of a table 300k tokens back.
8. The operator request line.

That is the order a chat operator produces by uploading files and then typing the request. The request line is rendered in the plain-language form the README documents, so the model meets the same trigger:

```
========================================================================================
OPERATOR REQUEST
========================================================================================

Triangulate ASSAY and PLUMB. PLUMB closes.
```

A plan with errors or over budget writes nothing and exits 1. A bad request or a missing or non-text specimen exits 2.

### Runs

`--out` writes a compile wherever it is pointed, which leaves you to invent a layout, create
the directory, put the specimen somewhere, and repeat both paths on every command. `--run
NAME` supplies the layout instead.

```
$ printf 'the poem
' | python -m dr read --run couriers --specimen - --author "Sylvia Plath"
Wrote 2 files to runs/2026-11-29-couriers/read
Run: runs/2026-11-29-couriers  (new)
  specimen: specimen.txt
  compiles: read
  started RUN-CARD.md; fill it with tools/run-card.py
```

The directory, the canonical specimen and a run-card stub are made for you:

```
runs/2026-11-29-couriers/
  specimen.txt          carded from the flags, hashed by every compile in this run
  RUN-CARD.md
  read/                 prompt.md, build-manifest.json, command.txt
```

`command.txt` is the command you typed, written by the compile itself. Every compile
writes one, run directory or not, because the manifest cannot: it records the request as
the resolver parsed it and carries no timestamp, so that identical inputs produce an
identical manifest. The command that read a source file, split it into three and wrote the
cards is not recoverable from that, and a shell history dies with its terminal. One line
per compile, so `cat runs/*/*/command.txt` is the history of everything ever compiled
here.

The specimen is written once and reused, so later commands need no `--specimen`:

```
python -m dr workshop --run couriers
python -m dr read --run couriers --vise --spine ASSAY --label vise
```

That gives `workshop/` and `read-vise/` beside `read/`, one run directory holding every
compile of the one specimen. `--label` is what puts a second compile of the same task beside
the first rather than on top of it.

`--run` takes a slug (`couriers`), a dated folder name (`2026-11-29-couriers`), or the path
to the folder. A dated name means that folder only, which is how to reach the older of two
runs with one slug. A path outside `--runs-dir` is refused.

A run is found by its slug, not its date, so a command issued days later lands in the same
directory. `--runs-dir` moves the root from `runs`. `python -m dr runs` lists what is under
that root and where each one stopped, which is the command for a return after a long gap.

Three refusals, because a run directory is a record. A compile that already exists is not
overwritten; a canonical specimen is not replaced with different text, since every compile in
the run is pinned to its sha256; and a run named with no specimen to start it is refused.
`--force` overrides the first two. Every refusal happens before anything is written, so a
rejected command leaves no half-made directory behind.

The specimen is carded on the way in. Card flags given with `--run` are written into
`specimen.txt` as a header block, so the saved specimen describes itself and the next command
needs no flags.

The flags are merged with whatever card the specimen already carries, and the specimen's own
keys win. With `--split-on` that is what lets a suite share an author: each piece keeps the
title lifted from the file, and the shared fields fill in around it.

```
Title: I
Author: Anne Carson
Edition: Autobiography of Red, Knopf 1998
Kind: poem
Provenance: front matter dedication, three parts, excerpted
Copyright: in copyright

first part
```

There is no card field for a work that contains the pieces. `edition` is where the book goes
and `provenance` is where you say what the excerpt is.

A card value sits on one line. A title of any length is fine; a title wrapped onto a second
line ends the card, and the rest of the block then reads as part of the poem. That used to
happen silently and now refuses with an error naming the cause.

### Getting the prompt into a model

`prompt.md` is one self-contained file. Upload it. Most chat shells take a file of this
size, and a reading of three specimens under two voices at full bundle is 1.24 MB.

The file is the whole condition: the framework in load order, the specimen cards, the
specimens, the LOAD SET repeated, the request line. Nothing has to be attached beside it
and nothing is assembled in the window.

Two ways down if a shell refuses the size, or takes no uploads and wants text in a box:

`--framework tier1-snapshot` recompiles without the corpora, at the fidelity cost the
Snapshots section states. The same reading comes to 313 KB.

Or keep the full bundle and split the file:

```
python regression/tools/cut-wrapper.py runs/2026-11-29-beauty/read/prompt.md
```

That leaves an 11,153-character wrapper to paste and names six framework files to attach
separately. It is the same condition arriving in two pieces instead of one, and it is worth
the extra step only when one piece will not go.

### After a compile

```
python tools/run-card.py beauty
```

`--run` leaves a stub `RUN-CARD.md` when it makes the directory. This fills it from the
manifests and from the `command.txt` each compile left behind, and it is where the whole
condition ends up on one page.

There is nothing to paste. Right after a compile the card is still the stub, and the typed
command is sitting in `runs/<run>/<task>/command.txt`; running this is what moves it onto
the card. The only fields left by hand are the ones no file knows: which model ran the
prompt, what it was told beyond the prompt, and what you made of the result.

`python -m dr runs` says which cards are still stubs and which have TODO lines left, so
the cards that want attention do not have to be remembered.

The command is stored nowhere else. `build-manifest.json` records the request as the
resolver parsed it, which is not what you typed, and shell history lives somewhere else and
dies with the terminal.

So the card holds two commands per task. The **replay** command is reconstructed, and the
test suite round-trips every task to keep it compiling the recorded prompt. It reads the
specimens already in the run, so a command that split a source file and wrote the cards
comes back shorter than it went in: `--split-on` and the card flags are absent because
their work is already on disk. The **as typed** block is yours to paste into, and it is
the one you will go looking for, because it is the one that rebuilds the run from the
source. An update carries a filled block forward, and keeps the whole previous card at
`RUN-CARD.prev.md`. Notes are carried too, in any format and anywhere on the card, along with
the original date and commit; only a block of TODO lines nobody touched is rewritten.

It reads every compile in the run, so a directory holding a read, a workshop and a labelled
variant comes back with three commands, each under its own heading with its own token
estimate, file count, prompt sha256 and load set:

```
python -m dr read --sidecar --voices ASSAY --specimen .../specimen.txt --out .../read
python -m dr read --sidecar --voices ASSAY --vise --spine ASSAY --specimen .../specimen.txt --out .../read-vise
python -m dr workshop --voices TARE --specimen .../specimen.txt --out .../workshop
```

Re-run it after each compile and one card stays current for the whole run. It
reads manifests only, so saving a reading beside the prompt does not change what it reports.
What it cannot know is which model you pasted into and what you told it, which are the TODO
lines it leaves.

### Suites

A file is one specimen unless you say otherwise, so a file holding six poems compiles as one
specimen with one card and one `Length` counting all of it. For a sequence that is one work,
that is right. For six separate poems it is a misreading written into the card.

`--split-on` cuts one pasted file into several specimens, each written to its own file in the
run directory and hashed there. It needs `--run`, since that is where the pieces go.

```
python -m dr read --run thesuite --specimen suite.txt --split-on --split-titles
```

```
Run: runs/2026-11-29-thesuite  (new)
  specimens: specimen-1.txt, specimen-2.txt, specimen-3.txt
```

They reach the prompt as separate carded specimens, each with its own sha256:

```
SPECIMEN 1 OF 3: Dawn Song (sha256 027eb9c5ba7f9f08)
SPECIMEN 2 OF 3: Night Song (sha256 9fbbdfec8d6d7815)
SPECIMEN 3 OF 3: Noon (sha256 e188fbad2ca854e8)
```

Bare, or `--split-on blank`, splits on a run of two or more blank lines. A single blank line
is a stanza break and never splits. Any other value is a separator line, matched on the
stripped line and consumed:

```
python -m dr read --run thesuite --specimen suite.txt --split-on=---
python -m dr read --run thesuite --specimen suite.txt --split-on "* * *"
```

A separator beginning with a dash needs the equals form. Without it the argument parser reads
`---` as a flag and refuses the command.

`--split-titles` takes each piece's first line as its title when a blank line follows it, and
writes it as a header block. Both conditions hold: first line, and a blank line after it. It
is opt-in because a poem can open on a short line that is not a title, and guessing silently
would put a line of the poem on the card. A piece that already carries a header block is left
alone.

Splitting reports how many pieces came out with a title, naming any that did not and what
their card will say instead:

```
  specimens: specimen-1.txt, specimen-2.txt, specimen-3.txt
  cards: 2 of 3 pieces carry a title
         specimen-2.txt carries none, so its card will read "specimen-2"
         --split-titles lifts each piece's first line as its title when a blank line follows it
```

A piece with no title falls back to its filename, so the model is told the poem is called
`specimen-2`, and every quote address and verdict in the reading carries that. Naming the
file is the point of the line.

A lifted title is counted apart, because it is a guess at which line was the title:

```
  cards: 3 of 3 pieces carry a title (3 lifted from first lines)
```

On a file whose pieces open on an epigraph rather than a title, `3 lifted` is the prompt to
go and look: the rule takes the first line, so it will have lifted the epigraph. A piece
carrying its own header block is counted as titled and is never a lift.

Later commands in the run reuse every piece, so `python -m dr workshop --run thesuite` reads
all three without naming any of them.

One prompt holding several specimens is a different condition from several runs of one
specimen each. Everything is visible at once, so the voices read the poems against each
other. For independent readings, use a run per poem.

### Specimens

`--specimen FILE` is required for every task except `scan canon`. It takes a UTF-8 text file, or `-` for stdin, and repeats for more than one specimen. A file may open with a header block that fills the card:

```
Title: Kitchen, 6 a.m.
Author: the user
Provenance: the user's own draft
Copyright: the user's

The kettle clicks before the light does.
...
```

Keys are `title`, `author`, `date`, `edition`, `kind`, `unit`, `provenance`, `copyright`, `found by`. A blank line ends the block; a file without one is all text. The flags `--title`, `--author`, `--date`, `--edition`, `--provenance`, `--copyright`, `--found-by` override the block for a single specimen; with several specimens, use the blocks.

`Copyright` takes one of four values, and only `in copyright` turns on the quarter ceiling in `verify`:

| Value | For | Ceiling |
|---|---|---|
| `in copyright` | someone else's work, still protected | 25% of the words, and no two consecutive lines |
| `public domain` | work out of copyright | none |
| `the user's` | your own draft | none |
| `unknown` | status not established; also what an empty field means | none |

A notice pasted from a book, such as `Copyright © 2010 by A. Poet`, reads as `in copyright`. For wording they can't place, `inspect` and `verify` print `NOT RECOGNIZED` and list the four values.

Windows line endings are converted on the way in, so a specimen saved from Notepad and the same text saved with bare newlines give the same `specimen.txt` and the same sha256.

The card follows the workshop's Supplied Specimen Card for `workshop` and the sidecar's Provenance field otherwise. Defaults: a poem with no author is the user's own draft under the user's copyright; found text with no author is a third party's, status unknown. `Length` is counted in the declared unit (lines, bars, sentences, speeches, paragraphs, fragments).

`--account FILE` on a DATUM read embeds the poet's account as a separate section held at P2. `--corpus FILE` on `scan supplied` embeds each corpus file.

### explain

Shows the load plan for a request and writes nothing.

```
$ python -m dr explain read --triangulate --voices ASSAY PLUMB --verdict PLUMB
Request:       triangulate; voices ASSAY, PLUMB; verdict PLUMB
Request line:  Triangulate ASSAY and PLUMB. PLUMB closes.
Snapshot:      /path/to/Diagnostic_Reader

step file                                             version      size  why
0    0-poetics-boot-hollow-v0_18.md                   0.18        19 KB  entry point
1    0a-portable-poetics-kernel-v0_3_19.md            0.3.19     126 KB  task Triangulated reading
2    0c-voice-designations-v0_7.md                    0.7         22 KB  task Triangulated reading
4    7-device-inventory-extended-v0_4.md              0.4         85 KB  task Triangulated reading
5    1-rother-voice-module-v0_3_1.md                  0.3.1      635 KB  voice ASSAY
5    2-harris-voice-module-v0_3_1.md                  0.3.1      532 KB  voice PLUMB

Full Monty State: absent
Total: 1.42 MB across 6 files; ~354,855 tokens at 4 chars/token
Plan OK.
```

The `step` column is the boot's load order. `why` is the chain that put the file in the plan, so a file nobody asked for still explains itself:

```
4    11-provenance-grading-extension-v0_1.md          0.1          8 KB  required by 5-hersh-voice-module
```

`explain` takes every flag the compile commands take, and every compile command takes `--explain`. Exit code 0 is a plan that compiles; 1 is a plan with errors or over budget; 2 is a bad request.

### read

```
python -m dr explain read [--quick | --sidecar | --triangulate | --datum | --poetics-scan-only]
    [--all] [--voices ASSAY PLUMB ... | all] [--verdict VOICE] [--counter-voice VOICE]
    [--vise] [--spine VOICE] [--hermetic] [--battery] [--account [FILE]]
    [--kind KIND] [--unit UNIT] ...
```

`--sidecar` is the default and loads ASSAY when no voice is named. `--triangulate` needs two or more voices and refuses to guess them, since the choice decides the load size; `--voices all` loads the five and renders `Triangulate this.`, so a voice with nothing to say can stand down. `--all` is `--triangulate --voices all --extensions all`, and naming voices or extensions beside it narrows that part. It is refused with `--quick`, `--datum`, and `--poetics-scan-only`. `--datum` loads `0a 0c 11 5` and takes `--account FILE`. A `--kind` other than `poem` loads `8-frye-extraction` by default, per the kernel's Found Text Compatibility, and sets the unit from the kind unless `--unit` says otherwise.

### workshop

```
python -m dr explain workshop [--all] [--kind KIND] [--provenance TEXT] [--copyright TEXT]
    [--rewrites | --no-rewrites] [--rewrite-under CONFINEMENT] [--ars-poetica]
    [--dial-trial [DIAL] | --no-dial-trials] [--rewrite-at DIAL:SETTING] [--rewrite-whole]
    [--contrast-at DEVICE] [--feedback-bridge] ...
```

Loads `0a 0c 3-kowit 3a 12 7`. `--dial-trial`, `--rewrite-at`, or a dial setting inside `--rewrite-under` (`"fixed vantage + diction altitude: low"`) adds `13`. `--all` is `--rewrites --dial-trial`. `--rewrite-whole` extends one trial over the whole poem, a section at a time; it takes at most one trial flag and needs `3a` 0.7.5. Each workshop command renders on its own line in the request, the way the README lists them:

```
Request line:  workshop this specimen
               rewrite under axis: upward
               + ars poetica
               dial trial: idiom density
```

### scan

```
python -m dr explain scan canon|supplied [--category A] --devices DEVICE [DEVICE ...] [--or] [--corpus FILE]
```

The source flag is positional and required. The apparatus never substitutes one source for the other, so neither does the compiler. Devices are conjunctive unless `--or`.

### Shared flags

| Flag | Effect |
|---|---|
| `--specimen FILE` | specimen text file; repeatable; `-` for stdin |
| `--title`, `--author`, `--date`, `--edition`, `--provenance`, `--copyright`, `--found-by` | card fields; override a header block |
| `--blind`, `--blind all` | withhold the author, provenance, date, and edition from the prompt's card; `all` withholds the title too. The saved specimen and the manifest keep them. Refused with `scan`, `--datum`, and `--account`; needs `0a` 0.3.21 |
| `--extensions EXT ...` | features or stems: `frye`, `casanova`, `monadology`, `attridge-staten`, `compartmentalization`, `battery`, or `9`, `14`, `7a`. `all` is the registry's `all_extensions` list: the ones that fire on warrant during a reading |
| `--plugins PLUGIN ...` | full monty plugins by handle (`"Snow Crust"`) or stem. Private and opt-in; Full Monty State is `absent` until one is named |
| `--slot-registry` | load `0b` |
| `--include`, `--exclude STEM ...` | force a module in or out; exclusions are recorded |
| `--withhold STEM ...` | fault injection: remove a module and record it as withheld. The R10 tests are this flag |
| `--no-boot` | omit `0-poetics-boot-hollow` |
| `--max-tokens N` | fail when the estimate exceeds N; nothing is written |
| `--chars-per-token F` | estimate divisor, default 4 |
| `--part-size CHARS` | split the prompt into parts under this size, at file boundaries, for upload limits |
| `--out DIR` | output directory, default `compiled-run` |
| `--ask TEXT` | free text appended to the request line, for anything the grammar lacks. The model acts on it, and it loads no files |
| `--explain` | print the plan instead of compiling |
| `--json` | machine-readable output |
| `--framework PATH` | snapshot directory or ZIP; default `$DR_FRAMEWORK`, else the repo root |

Stems accept shorthand: `7`, `7a`, `0c`, `3-kowit`.

### regress

```
python -m dr regress --cases R1 R10-A [--out DIR] [--max-tokens N] [--explain] [--regression-dir DIR]
```

Compiles regression cases into `reader-prompt.md` and `build-manifest.json`. Each case's `manifest.json` carries a `request` block in the same fields as the command line, so the load set is resolved, never listed; `withhold` is the fault-injection hook and `expect` pins what must and must not be in the plan. The specimen's sha256 is checked against its pin. See `regression/README.md` for the case format and the conditions.

```
$ python -m dr regress --cases R10-D --out run-R10-D
Wrote 2 files to run-R10-D for R10-D
  reader-prompt.md: 896,101 chars; sha256 976d10cead37c967
  build-manifest.json
  R10-D: 6 files, ~223,905 tokens; Triangulate ASSAY and PLUMB.; withheld 2-harris-voice-module
```

`--explain` prints each case's plan and writes nothing. `regression/generate_prompts.py` forwards to this command.

One role is compiled. Suite v0.7 removed the independent evaluator and the LLM adjudicator, so the operator reads the artifact against the case manifest and the suite's criteria. The compiler no longer reads `regression-suite` or `prompt-regime`: those are reference for a person, and a case now compiles from its manifest, its target prompt, and its specimen alone. `regression/tools/` holds the scripts for a hand-run, where the framework is attached as files and only the 3 percent wrapper is pasted, and its README gives the procedure and the by-eye checks.

### inspect

What the compiler will see in a specimen file, before anything is written. No model, no
compile, nothing created.

```
python -m dr inspect carson.txt --split-on=--- --author "Anne Carson" --copyright "in copyright"
```

```
  piece 1  -> specimen-1.txt   26 lines, 143 words
    Title       I. I DEDICATE THIS BOOK TO KEATS ...
    Author      Anne Carson
    Copyright   in copyright

  cards: 3 of 3 pieces carry a title
```

It answers the questions that are otherwise only answered by compiling and reading the
result: how many pieces the separator produces, what each card will say once the flags are
merged, which pieces will reach the model with a filename where a title should be, and
which cards will be refused. Exit code 1 if any card will be refused.

### verify

What a finished reading did with the specimen it was given. Arithmetic only; it judges no
reading.

```
python -m dr verify runs/2026-11-29-beauty/read/output.md --run runs/2026-11-29-beauty
```

```
  reassembly
    specimen.txt         14 of   83 words (16.9%)  longest run 4
                       longest: 'do not accept it'
    ceiling for in-copyright work is 25%; under

  calibration sources named
    Rother       line 18
    a load set or a loading report may name a module file; a reading may not.
```

The first half is the kernel's Reassembly Test counted: how much of the poem came back,
the longest contiguous run, any whole line, any two consecutive lines. Matching is on whole
words, so `on the mat` is not found inside `on the matter`, and runs under three words are
ignored because two words of ordinary English appear in any prose about a poem.

The ceiling binds only where the specimen's card says the work is in copyright, which is
what the kernel says. A public-domain or unknown-status specimen gets the figures and no
verdict; reporting one against a ceiling that does not apply teaches a reader to ignore the
check.

The second half lists every line where a calibration source is named. It does not decide
whether a hit is a leak: a load set and a loading report name module files legitimately and
a verdict does not, and the designation policy's zones are not marked in the text. It gives
line numbers so the operator can look.

Exit code 1 only when a binding ceiling is exceeded, or two consecutive lines of an
in-copyright specimen come back. Those are the two things the kernel's ceiling restricts.
A single whole line is Source Exposure Level 2, which the ladder permits, so whole lines
are listed as information and do not fail the run.

### runs

Every run on disk and where each one was left off.

```
python -m dr runs
python -m dr runs --pending
python -m dr runs --runs-dir archive
python -m dr runs --json
```

```
runs/

  2026-11-29-beauty    3 specimens   read               7 TODO lines on the card
  2026-11-27-slab      1 specimen    reading, workshop  done
  2026-11-27-couriers  1 specimen    reading, workshop  done

  compiles with no specimen or card saved beside them, so not runs:
    manual-tier1           4 compiles
    2026-11-23-R1-sonnet   1 compile

  1 of 3 runs with something left to do
```

The stages are the ones the disk can show: a compile with no `output.md` beside it is
waiting for its reply, a run card that is still the stub `--run` wrote is waiting to be
filled, and a filled card with TODO lines left is waiting on the operator. The order is
the order of the loop, and the first unfinished stage is what gets named.

It cannot say whether `verify` was run, because nothing records that, so it does not
guess. A run reported `done` has its replies saved and its card free of TODO lines, which
is not the same as a run you have finished reading.

The second list is directories under `runs/` holding compiles with no specimen and no
card, which is what `--out` produces. The docs call that a one-off that does not need a
run, so nothing is prescribed for it. `runs/manual-tier1` is there for a different
reason, and that directory's README says what it is.

### lint

Checks `framework-registry.json` against the boot's Module Registry and Plugin Registry, the files on disk, each file's version line against its file name, and every version floor, then loads every regression case through the resolver. On the current bundle it reproduces the README's Registry Gaps section, plus two notes on R10-A's deliberate fault:

```
$ python -m dr lint
INFO  disk: 0d-apparatus-provenance is in framework-registry.json but not on disk
WARN  boot: 7a-nom-function-battery is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: 9-casanova-extraction is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: 10-monadology-foundations is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: compartmentalization-engine is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: boot's plugin registry gives Small Branch as full-monty-santos-small-branch-example; the file on disk is full-monty-santos-small-branch-v0.2.md (known Registry Gap)
WARN  boot: plugin Gilson (full-monty-gilson-coscienza-plugin) is on disk but not in the boot's Plugin Registry

INFO  regression: R10-A: 0c-voice-designations is withheld but 1-rother-voice-module, 2-harris-voice-module depend on it; ...
INFO  regression: R10-A: 0c-voice-designations is absent with voice modules loaded; ...

29 framework files; 0 errors, 6 warnings, 3 notes
```

Exit code 1 on any error. A header version that disagrees with the file name is an error, because kernel 0.3.12 once shipped under a 0.3.12 file name with a 0.3.11 version line.

### list

```
python -m dr list modules | tasks | voices | modes | plugins | features | kinds | tests
python -m dr list devices [--category A] [--find apostrophe]
python -m dr list categories
python -m dr list confinements [--axis inward] [--handle "Snow Crust"] [--class primitive] [--imposed-by TEXT]
python -m dr list dials
python -m dr list directives
```

`devices`, `categories`, `confinements`, `dials`, and `directives` parse the catalog files on disk, so they report the snapshot you point at. `tests` reads `regression/tests/*/manifest.json`.

```
$ python -m dr list categories
category  name                                  devices
A         Deictic and Scalar Devices            24
B         Sonic and Prosodic Devices            30
C         Syntactic and Sentence Devices        30
D         Figural and Rhetorical Devices        33
E         Structural and Compositional Devices  33
F         Visual and Typographic Devices        20
G         Pragmatic and Ethical Devices         22
```

## Tests

```
python -m unittest discover -s tests
```

208 tests, standard library only, under five seconds. They read the framework files in the repository root, so counts and load sets pinned in them move when the bundle does; that is the point.

| Group | Pins |
|---|---|
| Registry, snapshot | floor semantics, stem shorthand, version headers, ZIP with a top folder, duplicate releases |
| Resolver | each task's set, closure, found text, dials, load order, withhold, plugins, collisions, budget, floors |
| Request lines | every documented form renders as the README shows it |
| Catalogs | 192 devices by category, 194 confinements (57 composites, 137 primitives, axis split 13/17/12/15), 9 dials, 21 directives |
| Compile | section order, fence escaping, card defaults, account and corpus sections, splitting, text-only, over budget writes nothing, identical hashes |
| Regress | every case loads, fault-injection shapes, R9 as text, the sha pin, the `expect` gate, role prompt contents, embedded outputs |
| Golden | `tests/golden.json`: the load set and request line for each task and each regression case |
| Drift | the framework README's Files tables and minimal-sets table agree with the disk and the registry; every documented `python -m dr` command parses; the registry's own schema; every source parses as Python 3.9 |
| Robustness | help renders for every subcommand, non-ASCII specimens round-trip, backtick runs of any length fence correctly, the `generate_prompts.py` shim forwards, explain and compile agree |

`tests/golden.json` is the one file a deliberate change updates. After editing `framework-registry.json`, a case manifest, or a request form, run `python tests/update_golden.py`, read the diff, and commit it with the change. A golden failure with no such edit behind it means a task or case loads something different from what it loaded before, and that is what the test is for.

`dr lint` carries the README drift check too, as `readme` findings, so the check runs where the operator runs lint and not only in the suite.

It also parses every `python -m dr` command shown in the documentation, as `docs` findings. Two READMEs describe this package, the operator's guide and this reference, and prose in them cannot be diffed. A command can: it either parses against the real grammar or it does not, so a flag removed from the parser cannot go on living in a code block. Sixty-six commands across six files are checked, continuations joined. A usage synopsis is skipped, recognised by an optional-argument bracket, a choice brace, or an alternation bar, and so is anything with `--help`. The inline annotations these docs align to the right of a command are stripped at the first run of two or more spaces found outside quotes, so a quoted argument keeps its single spaces. A documented command the parser refuses is an error and exits 1.

## framework-registry.json

The dependency table. The boot stays the human-readable inventory; this file is its machine mirror, and `lint` keeps the two from drifting. Edit it when a module, voice, task, or dependency changes.

| Key | Holds |
|---|---|
| `modules` | one entry per stem: `type`, `load_step` (the boot's eight steps), `requires` (hard dependencies), `floors` (version floors on other stems), `designation`, `loadable`, plugin `handle` and `collides_with` |
| `voices` | designation to module, with the fires and holds-silent conditions from the README |
| `modes` | VISE and JIG |
| `features` | requestable capabilities (`battery`, `dial-trials`, `found-text`) to the modules they need |
| `tasks` | the README's minimal sets by task, with default voices |
| `kinds`, `units`, `kind_default_unit` | the kernel's found-text declarations |
| `non_runtime_files`, `non_runtime_dirs` | what the snapshot loader skips |
| `calibration_authors` | author name to the voices and modes that stand down for that author's specimen; `--author` is checked against it and a match warns |

A floor compares by the digits it states: `0.3` is satisfied by `0.3.19`, per the kernel's File Reference Rule.

## build-manifest.json

Written beside the prompt. It records the generator version, the request as parsed, the request line, the snapshot path (and its sha256 when a ZIP), every framework file with step, version, size, sha256, and the reasons it was loaded, the withheld and excluded lists, Full Monty State and plugins, each specimen with its sha256 and card fields, the character count and token estimate, and the sha256 of each prompt part. No timestamps: identical inputs produce identical output and identical hashes.

## Budget

The voice modules are the bulk of any plan, and almost none of that bulk is instructions. `1-rother-voice-module` is 635 KB, of which the analytical header is 35 KB and the rest is a corpus of the critic's published prose. The style mode is 343 KB against a 24 KB header. A compact mode that stripped revision notes was measured at 0.7 percent of the bundle and was not built, because the revision notes are not where the weight is.

Two levers. The first is which voices you load: `explain` prices each one, and `--max-tokens` refuses a plan that will not fit. The second is whether you load their corpora at all, which is the next section.

## Snapshots and corpus tiers

`--framework` points at a bundle other than the repository. The use for it is a bundle with the voice corpora cut out.

Each voice module declares its own loading tiers. From `1-rother-voice-module`:

> Tier 1: this header. Use for ordinary Rother-mode deployment.
>
> Tier 3: full corpus. Load when a Rother-mode verdict needs maximum fidelity or when a specimen falls outside the Tier 2 range.

The workshop says it flatly: the tiering is a cost rule, and the full corpus is not to be loaded when the header carries the task. `dr` has no tier flag. It loads whole files, so every compile is Tier 3 whether or not the task wants it.

`regression/tools/make-tier1-snapshot.py` builds the Tier 1 bundle. It copies the framework into `tier1-snapshot/`, which `.gitignore` drops, and cuts each voice module and the two source-bearing modes at their own corpus markers, putting a section headed `CORPUS: NOT LOADED (TIER 1)` in place of what it removed so the absence reads as a declared tier rather than a loading fault.

```
python regression/tools/make-tier1-snapshot.py
python -m dr read --specimen poem.txt --voices ASSAY --vise --spine ASSAY --framework tier1-snapshot
```

Where the saving comes from, on that request:

```
  file                                    Tier 3    Tier 1     saved
  0-poetics-boot-hollow                     21KB      21KB       0KB
  0a-portable-poetics-kernel               126KB     126KB       0KB
  0c-voice-designations                     22KB      22KB       0KB
  7-device-inventory-extended               85KB      85KB       0KB
  1-rother-voice-module                    635KB      35KB     600KB
  4-gonzo-mode                             343KB      24KB     319KB
                                          1232KB     313KB     919KB

  ~315,000 tokens -> ~80,000
```

The boot, the kernel, the designation layer and the device inventory do not move, because none of them carries a corpus. Every byte of the saving is two files.

What it costs. The corpus is the calibration, and the module says so. At Tier 1 a voice has its moves described and never demonstrated: it knows the gate wants genealogical placement and a periodic sentence with subordinate torque, and it has not seen one. Whether that changes a verdict is untested and is an open item in `15-martino-extraction`. Both readings run at Tier 1 so far reported the limitation themselves, unprompted, which is at least the apparatus noticing its own condition.

When to reach for it. A Tier 3 reading of one poem under two voices runs around 300,000 tokens, which a current model holds without difficulty, so the snapshot buys nothing there and costs fidelity. It earns its place when the prompt has to fit a smaller context, when you want several variants of one condition cheaply, or when a task leans on procedure rather than voice. For a reading where the voice is the point, load the corpus.

Rebuild the snapshot after any change to the bundle. It is a copy, and a stale copy compiles happily against the wrong version.

`--framework` also takes a ZIP. A ZIP may hold the files under one top-level folder; the loader finds the folder that holds the kernel. Files are resolved by unversioned stem; when two releases of one stem are present the higher version wins and `lint` reports the pair. Each file's version comes from its header line (`Version:`, `Module version:`, `## Revision Note (vX)`), with the file name as fallback.

## Layout

```
dr/
  framework-registry.json   the dependency table
  registry.py               loads the table; version comparison
  snapshot.py               directory or ZIP; stem resolution; version headers
  request.py                the Request model; request-line rendering; author collisions
  resolve.py                Request -> LoadPlan
  compile.py                LoadPlan + specimens -> prompt parts and build manifest
  regress.py                regression cases -> reader prompts
  catalog.py                parsers for 7, 12, 13, the kernel's directives, and regression manifests
  lint.py                   consistency checks
  checks.py                 inspect a specimen before a compile; verify a reading after one
  rundir.py                 the run-directory convention; the command record; the survey behind dr runs
  cli.py                    argument grammar and output
tests/                      the compiler's unit tests (not the regression cases, which are regression/tests/R*/)
  test_dr.py                python -m unittest discover -s tests
  golden.json               pinned load sets and request lines
  update_golden.py          regenerates golden.json after a deliberate change
  README.md                 what the suite covers and when to update the golden file
```

## History

Phase 1: registry, snapshot, resolver, catalog parsers, `explain`, `lint`, `list`. Phase 2: `compile`, text specimens with header blocks, accounts and corpora, splitting, the build manifest. Phase 3: `regress` on top of the same loader, v2 case manifests with `request` and `expect`, R9 as a text canon scan. The original `regression/generate_prompts.py` embedded all 29 files in every case (about 5.4 MB per prompt); the sidecar cases now load five files and the triangulations six.
