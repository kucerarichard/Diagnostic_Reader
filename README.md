![Diagnostic Reader](./avatar/banner.png)

# Diagnostic Reader

Operator's guide to the Diagnostic Reader, a poetics apparatus that runs on a language model loaded with the files in this bundle. Its standard mode is the diagnostic reading. You give it a text, a poem or any found text with its kind declared, and the kernel reads it: critic voices take the zones they claim, voices with nothing to say stand down, and the device inventory names devices when it's loaded. Every reading reports its take, the Live Room's account of which parts of the text played together and where, so you know what to listen for when you read it again. On a found text the Poetics Scan runs first and grades what stands up. A style mode, a scan mode, and the JIG workshop extend the reading. The confinement catalog and the speaker dials serve the workshop.

The apparatus is loaded by a compiler. `dr`, the package in `dr/`, takes a request and a specimen file, resolves the request into the framework files the task needs, in the boot's load order, and writes one prompt holding the files, the specimen card, and the request in the plain-language form the kernel recognizes. You paste that prompt into a model. The chat-shell practice of uploading files by hand and typing a request into the context still works, and this file states the rules either way; the compiler is the one that checks them.

```
$ python -m dr workshop --specimen draft.txt --dial-trial --out run-draft
Wrote 2 files to run-draft
  prompt.md: 1,565,867 chars; sha256 33453f7cfb96a7b8
  build-manifest.json
Request line: workshop this specimen ...
~391,466 tokens at 4 chars/token; 8 framework files; Full Monty State absent
```

This file covers the parts, the load order and the compiler that performs it, how to request each mode, the output policy, the regression suite, and the open work. `dr/README.md` is the command reference.

This README is apparatus-internal. It names calibration sources, which output never does. Don't paste its tables into a reading.

## Scope

| Mode | Returns | Command | Request line it renders |
|---|---|---|---|
| Reading, the standard mode | A minimal runtime or a full sidecar, with voiced zones, triangulated commentary, and the take | `dr read --quick` / `dr read` / `dr read --triangulate --voices ASSAY PLUMB` | `Quick read.` / `Full sidecar.` / `Triangulate ASSAY and PLUMB.` |
| VISE style mode | A closing verdict in propulsive cadence, riding a voice | `dr read --voices PLUMB --vise` | `VISE verdict, PLUMB spine.` |
| Scan Mode | A specimen carrying a named device, then a sidecar on it | `dr scan canon --category A --devices apostrophe` | `Scan canon A for apostrophe` |
| JIG workshop | A thirteen-section craft treatment of a draft, with Confinement Bay, optional rewrite trials, optional dial trials, and the Feedback Bridge | `dr workshop` | `workshop this specimen` |
| Poetics Scan | A grade of what stands up in a text, overt, covert, latent, or null, with an address for each | `dr read --poetics-scan-only` / `dr read --kind label` | `Poetics scan.` / `Read as found. Kind: label. Unit: line.` |

Every command takes `--specimen FILE` (text only) and `--explain`, which prints the load set and its size and writes nothing. `dr list` reads the catalogs: `dr list devices --category A`, `dr list confinements --axis inward`, `dr list dials`, `dr list directives`, `dr list voices`.

Catalog work, adding confinements to `12-confinement-inventory`, is the standing maintenance job. The catalog holds 194 entries from 57 specimens.

Limits. The apparatus has no retrieval: it reads the specimen you supply, as `--specimen` to the compiler or on the page in a chat. Scan Mode's canon source is the one place it names a poem from the model's own knowledge, and there it rates how well the model can reconstruct the poem and never reproduces it whole. The apparatus doesn't read intention. It quotes in-copyright text only at the lowest exposure level that preserves a mechanism. Generated output never names or identifies a calibration source.

## Getting Started

Run everything from the repository root with `python -m dr`. Python 3.9 or later; on Windows, `py -3` stands in for `python` when it isn't on the path. The three commands that prove an install:

```
python -m unittest discover -s tests          208 tests, OK (the compiler's own tests; the regression cases are regression/tests/)
python -m dr lint                             0 errors; the six warnings are the Registry Gaps below
python -m dr list tests                       fourteen regression cases
```

### Starter commands

Copy one, change the file and run names, and leave the other options for later. Each command writes a `prompt.md` to upload to a model. `poem.txt` is the poem with a card at the top, as shown under Specimens.

```
python -m dr read --run swan --specimen poem.txt --quick           45K tokens: seven fields, ending on what to listen for and a short verdict
python -m dr read --run swan --specimen poem.txt                   225K: the full reading, with ASSAY on the verdict
python -m dr read --run swan --specimen poem.txt --all             676K: every voice and reading extension; the poem decides which fire
python -m dr read --run swan --specimen poem.txt --all --vise      761K: the same, with a VISE verdict
python -m dr workshop --run mine --specimen draft.txt --all        405K: your own draft, with both kinds of trial
```

For another reading of the same poem, keep the run name, drop `--specimen`, and add a label. These go beside the first one:

```
python -m dr read --run swan --label all --all
python -m dr read --run swan --label pair --triangulate --voices ASSAY PLUMB
python -m dr read --run swan --label ask --quick --ask "Where do the parts answer each other?"
```

`all` works in four places:

| Option | Loads |
|---|---|
| `--voices all` | ASSAY, PLUMB, TARE, RETICLE, DATUM |
| `--extensions all` | `battery`, `frye`, `casanova`, `attridge-staten`, `martino`, `compartmentalization` |
| `read --all` | both of the above, as a triangulated reading |
| `workshop --all` | `--rewrites --dial-trial`; the model picks the confinements and the dial |

Naming voices calls on them: `--triangulate --voices ASSAY PLUMB` renders `Triangulate ASSAY and PLUMB.`, and both speak. `--triangulate --voices all` renders `Triangulate this.`, which asks for commentary only from a voice with something distinct to say, so a voice can stand down. A full reading with `--voices all` also asks the model to finish with a list of what fired, what stood down, and what was switched off. The run card has a line for that list.

VISE, the private plugins, and `monadology`, which fires nothing, stay off until you name them. To narrow `--all`, name the part you want narrowed, as in `--all --voices ASSAY PLUMB`.

`--all` is too large for many models. Two ways to shrink it:

```
python -m dr read --run swan --label all-no-datum --all --exclude 5-hersh-voice-module     560K: drops DATUM, which needs a poet's account to work on
python -m dr read --run swan --label all-small --all --framework tier1-snapshot            163K: drops the voices' source corpora, at some cost in fidelity
```

The second needs the snapshot built first, with `python regression/tools/make-tier1-snapshot.py`.

### The loop

A reading is six steps, four of them commands and two of them yours. Nothing in it runs on a schedule and nothing accumulates if you stop.

```
python -m dr inspect poem.txt                                what the compiler will see
python -m dr read --run swan --specimen poem.txt             compile a prompt
                                                             upload it; save the reply as output.md
python -m dr verify runs/.../read/output.md --run runs/...   what the reading did with the poem
python tools/run-card.py swan                                gather it all onto one card
```

Nothing in that sequence asks you to copy a command down. The compile writes what you typed to `command.txt` beside its manifest, quoting rebuilt so it pastes back, and the run card picks it up from there. Re-run the last command after any compile and the card stays current, with your notes kept; it covers every compile in the run, so three variants come back as three commands, each with its own hashes.

The two that are yours are the paste and the reading of what comes back. Neither is automated here and neither will be: the first needs a model you choose, and the second is the thing the apparatus exists to let you do.

Everything else can be skipped, with the cost named. `inspect` only matters when a file might not be shaped the way you think. `verify` only matters when the specimen is in copyright or you want the numbers. Skipping the run card costs the gathering and nothing else: the command is in `command.txt` and the condition is in the manifest either way, but no one page holds the whole run. A reading compiled, pasted and read is a complete use of this apparatus, and the other two commands are there when you want them.

Run a second reading of the same poem under different voices with `--label`, or never. Run one of the fourteen regression cases, or none. Nothing is waiting.

### The run card

`python tools/run-card.py swan` fills in the hashes, files, and commands. It leaves six questions, each on a line starting with TODO. There is no required format. Type over the line, and write `none` where there's nothing to say. Made-up answers, to show the size of thing that's wanted:

```text
Model: Muse. I uploaded prompt.md in a chat.
Told: that this is a self-contained reading.
Fired: PLUMB and TARE. Stood down: ASSAY, RETICLE, DATUM. Switched off: the workshop files.
Source: typed from the book. I checked the line breaks.
Checks: dr verify, 10.0%, under the ceiling. Line 9 is quoted correctly.
Limits: none.
```

The model's own closing list answers the third one after `--all`; otherwise look in the reply's loading report. `dr runs` counts the lines still starting with TODO, so leave the word on any you haven't finished.

Run the script again whenever you add a compile. It keeps what you wrote, wherever on the card you wrote it, and keeps the original date and commit. The new compile gets its own section with its own questions.

### Repeat readings

One poem can hold several readings in one run. Where a reply goes depends on whether the prompt changed.

For another reply to the same prompt, save it beside the first as `output2.md`, then `output3.md`. For a different prompt, compile with a new `--label`, which makes a new subdirectory:

```
runs/2026-11-29-swan/
  specimen.txt
  RUN-CARD.md           one card for the whole run
  read/                 prompt.md, output.md, output2.md      one prompt, two replies
  read-all/             prompt.md, output.md                  from --label all --all
  read-pair/            prompt.md, output.md                  from --label pair --triangulate --voices ASSAY PLUMB
```

`--run` takes the short name, the folder name, or the path, in `verify` as well as in a compile. `tools/run-card.py` takes the same three:

```
python -m dr read --run swan --label all --all
python -m dr read --run 2026-11-29-swan --label all --all
python -m dr read --run runs/2026-11-29-swan --label all --all
```

If two runs share a short name, it finds the newest; use the folder name to reach the older one.

A compile into a subdirectory that already holds a prompt is refused:

| Command | Result |
|---|---|
| `read --run swan --label all --all` | new `read-all/` |
| the same command again | refused; `read-all/` holds a prompt |
| the same command with `--force` | replaces `prompt.md`, `build-manifest.json`, and `command.txt` in `read-all/` |

`--force` leaves the old `output.md` where it is, beside a prompt that didn't produce it. Use a new label unless you mean to throw the old compile away.

`verify` takes whichever reply you name. `python -m dr runs` looks only for `output.md`, so keep one reply in each subdirectory under that name.

```
python -m dr verify runs/2026-11-29-swan/read/output2.md --run runs/2026-11-29-swan
```

After a new compile, update the card. The new compile gets a section and your notes stay.

```
$ python tools/run-card.py swan
previous card kept at runs/2026-11-29-swan/RUN-CARD.prev.md
added a section for: read-all
kept what you wrote under: read
```

### Coming back

Stopping is the normal case, and the cost of stopping is forgetting where you were. `python -m dr runs` reads the disk and says, for each run, what the next thing to do is:

```
python -m dr runs
python -m dr runs --pending
```

```
runs/

  2026-11-29-beauty    3 specimens   read               7 TODO lines on the card
  2026-11-27-slab      1 specimen    reading, workshop  done
  2026-11-27-couriers  1 specimen    reading, workshop  done

  1 of 3 runs with something left to do
```

The stages it names are the loop's own, in order: a compile with no `output.md` beside it is waiting for its reply, a run card still in the state `--run` left it is waiting to be filled, and a filled card with TODO lines on it is waiting on you. The first unfinished one is what it reports, with the subdirectory, so the answer is a next step rather than a status word.

It reports what is on disk and nothing else. Nothing records that `verify` was run, so a run marked `done` means its replies are saved and its card is clean, which is not the same as a run you have finished reading. `--pending` drops the finished ones; `--json` carries the lot. `dr/README.md` has the full output, including how a directory of `--out` compiles is listed apart from the runs.

### Looking around

Every `list` runs in the compiler and consults no model. The catalogs are parsed from the files on disk, so what you see is what the bundle holds.

```
python -m dr list voices                      the five designations, what each fires on, what silences it
python -m dr list modules                     every file with its load step, version, and dependencies
python -m dr list tasks                       the minimal sets by task
python -m dr list categories                  the seven device Categories and their counts
python -m dr list devices --category A        one Category
python -m dr list devices --find pronoun      substring on the device name
python -m dr list confinements --axis inward --class primitive
python -m dr list confinements --handle "Apple-Picking"
python -m dr list dials                       sd-01 to sd-09 with status, checks, couplings
python -m dr list directives                  the twenty-one calibration directives and their prompts
python -m dr list plugins                     handles, stems, collisions
```

`explain` resolves a request and prices it without writing anything. Put it in front of any compile command, or add `--explain` to one:

```
python -m dr explain read --quick
python -m dr explain read --triangulate --voices ASSAY PLUMB --verdict PLUMB
python -m dr explain workshop --dial-trial --rewrites
python -m dr explain read --voices DATUM                    watch 11 arrive as "required by 5-hersh-voice-module"
python -m dr explain read --kind "news report"              watch 8 arrive for found text
python -m dr explain read --quick --ask "Live Room only."   the kernel carries the Live Room; nothing else loads
python -m dr explain read --triangulate --voices ASSAY PLUMB --max-tokens 300000     over budget: exit 1, nothing written
python -m dr read --help                                    the full flag set
```

### Specimens

A specimen is a UTF-8 text file. Images are not accepted. The card fields can ride in the file as a header block, `Key: value` lines ended by one blank line, after which everything is text:

```
Title: After Apple-Picking
Author: Robert Frost
Date: 1914
Edition: North of Boston
Provenance: published in North of Boston, 1914
Copyright: public domain

My long two-pointed ladder's sticking through a tree
...
```

Every field is optional. The last column says which prompts show the field to the model; `read` there also covers `extract` and `scan`.

| Field | Value | When it's missing | Shown in |
|---|---|---|---|
| `Title` | free text | the file name | both |
| `Author` | a name, or `the user` for your own work | a workshop takes a poem as yours and a found text's author as unknown; `read` leaves the line off | both |
| `Date` | free text, such as `1914` | left off | `read` |
| `Edition` | the book or source, such as `North of Boston` | left off | `read` |
| `Provenance` | free text; the usual forms are `the user's own draft`, `posted for critique at X`, `published in Y`, `public domain`, and `found` | `the user's own draft` for a poem of yours, `unknown` for someone else's, `found` for any other kind | `workshop` |
| `Copyright` | one of the four values in the next table, or a pasted notice | `the user's` when the provenance is your own draft, otherwise `unknown`; `read` leaves the line off | both |
| `Kind` | `poem`, `lyric`, `play excerpt`, `screenplay`, `fiction prose`, `news report`, `cut-up`, `label`, `correspondence`, `other` | `poem`, or the `--kind` flag | both |
| `Unit` | `line`, `bar`, `sentence`, `speech`, `paragraph`, `fragment` | `line`, or the usual unit for `--kind` | both |
| `Found by` | who found or cut the text, or the procedure that did; for any kind but poem | `the user` | `workshop` |

`Provenance` says where the text came from, and `Copyright` limits how much of it the model may quote. A workshop asks once about someone else's poem when the provenance is unknown, so fill it in for a published one.

`Kind` in the file only labels the card. For a text that isn't a poem, also pass `--kind`, which loads `8` and asks for a found-text reading.

A file with no header block is all text, and the flags `--title`, `--author`, `--date`, `--edition`, `--provenance`, `--copyright`, `--found-by` supply the card instead or override it. Once a run has its specimen, those flags are ignored, so change the card in the run's `specimen.txt`. With more than one `--specimen`, each file carries its own block. `--specimen -` reads stdin.

`Copyright` takes one of four values, and only `in copyright` turns on the quarter ceiling in `verify`:

| Value | For | Ceiling |
|---|---|---|
| `in copyright` | someone else's work, still protected | 25% of the words, and no two consecutive lines |
| `public domain` | work out of copyright | none |
| `the user's` | your own draft | none |
| `unknown` | status not established; also what an empty field means | none |

A notice pasted from a book, such as `Copyright © 2010 by A. Poet`, reads as `in copyright`. For wording they can't place, `inspect` and `verify` print `NOT RECOGNIZED` and list the four values.

```
python -m dr read --run apple-picking --specimen poems/apple-picking.txt      makes the run directory and saves the specimen in it
python -m dr read --specimen poems/apple-picking.txt                          sidecar, ASSAY, card from the header block
python -m dr read --specimen draft.txt --title "Untitled" --author "the user"  card from flags
python -m dr read --specimen report.txt --kind "news report"                  found text; unit defaults to paragraph; 8 loads
python -m dr workshop --specimen draft.txt --provenance "the user's own draft" --copyright "the user's"
python -m dr read --quick --specimen poem.txt --ask "Live Room only: the take, with live parts and overdubs at their addresses."
python -m dr read --quick --specimen poem.txt --ask "Where do the parts answer each other? Tell me what to listen for on the next pass."
python -m dr read --datum --specimen poem.txt --account note.txt              DATUM: the account is a second file, held at P2
python -m dr scan supplied --category B --devices caesura --corpus poems.txt  the corpus is one or more files
python -m dr scan canon --category A --devices apostrophe                     no specimen; the model names one
```

The compiler keeps the specimen's bytes as given and records their sha256 in the prompt and the manifest, so a reading can always be matched to the exact text it read.

### Blind Readings

`--blind` keeps the poet's name out of the prompt, so the model reads the page without the reputation. Fill in the card as usual. `specimen.txt` keeps all of it, and only the card in `prompt.md` changes. It works with `read`, `workshop`, and `extract`.

| Option | The prompt says "withheld" for | The prompt still shows |
|---|---|---|
| `--blind` | author, provenance, date, edition, and a named finder | title, copyright status, kind, unit, length |
| `--blind all` | the same, and the title | copyright status, kind, unit, length |

A pasted © notice becomes `in copyright`, which drops the name. So does `the user's`, because it says who wrote the poem; expect your own draft to be quoted more sparingly.

Run one poem three ways in the same run to see what the name was adding, and what the title was:

```
python -m dr workshop --run swan --label open --rewrites
python -m dr workshop --run swan --label blind --rewrites --blind
python -m dr workshop --run swan --label blind-all --rewrites --blind all
```

A model may still know the poem, from its title or from a line. The prompt tells it to go on reading from the page, to leave the name out, and to end its reply with one line:

```text
Recognition: certain, from the title
```

The other values are `none` and `suspected`. A reply that says `certain` came from a reader who knew whose poem it was, so don't count it as blind. The line is the model's own report, and nothing checks it. In two test reads of "Plan B", one with the title and one without, a Claude model recognized the poem both times and left the poet's name out both times. Hiding the title won't make a well-known poem blind.

The compiler masks the card and leaves the poem alone. It warns when the author's name, the edition, or a withheld title turns up in the text or in `--ask`, and when a framework file in the prompt names the author or the title. Upload `prompt.md` by itself, since `build-manifest.json` and the run card keep the real names.

`--blind` is refused with `scan`, `--datum`, and `--account`. A poem by one of the authors a voice is calibrated on gets a warning, because the voice can't stand down for a name it isn't shown.

### Free-Text Requests

`--ask` adds your own words to the end of the request. The model reads them and acts on them, so don't use it for notes to yourself. Those go on the run card, which the model never sees.

Use an option where there is one. An option uses the words the framework files look for and loads the files the request needs; `--ask` loads nothing. Keep `--ask` for what no option covers:

```
# an option covers this: leave the dials alone
python -m dr workshop --run swan --label whole-nodials --rewrite-whole --no-dial-trials

# no option covers this: don't let the speaker's way of talking drift
python -m dr workshop --run swan --label whole-steady --rewrite-whole --no-dial-trials --ask "Keep the speaker's diction, tempo and certainty as they are in the original, except where the confinement changes them."
```

The "except" is there because some confinements have to change the wording to work.

Some ordinary words are commands or have a set meaning in the framework files:

| In `--ask` | The model may take it as |
|---|---|
| `confinement rewrites` | a request for two separate trials, which conflicts with `--rewrite-whole` |
| `dial trial` | a request for a dial trial, without the dial file that `--dial-trial` loads |
| `voice` | ASSAY, PLUMB, or another commentator; write "the speaker" for the voice in the poem |

To compare two runs, give both the same `--ask` and the same extra options, so that the one thing you changed is the only difference.

### Output

Each compile writes three files. `prompt.md` is the one thing you give to a model. `build-manifest.json` records the request, every framework file with its hash, the specimen with its hash, and the token estimate; nothing in it carries a timestamp, so the same inputs produce the same bytes on any machine. `command.txt` is the one line you typed, which is exactly what a timestamp-free manifest cannot hold, written so it pastes back into the shell you used.

`--run NAME` is the short way to work. It makes the directory, saves the specimen inside it, and gives each compile its own subdirectory, so nothing has to be created or named by hand and no path is repeated:

```
python -m dr read --run apple-picking --specimen poems/apple-picking.txt
python -m dr workshop --run apple-picking
python -m dr read --run apple-picking --vise --spine ASSAY --label vise
```

```
runs/2026-11-29-apple-picking/
  specimen.txt          carded from the flags, hashed by every compile here
  RUN-CARD.md           started for you
  read/                 prompt.md, build-manifest.json, command.txt
  workshop/
  read-vise/
```

The specimen is written once and reused, so only the first command needs `--specimen`. A run is found by its name rather than its date, so a command issued next week lands in the same directory. The dated folder name and the path work too. `--label` puts a second compile of the same task beside the first instead of over it.

Paste a small specimen straight in rather than making a file for it:

```
python -m dr read --run couriers --specimen - --author "Sylvia Plath" --copyright "in copyright"
```

Card flags are written into the saved specimen as a header block, so it describes itself and later commands need none of them. They are merged with any card the specimen already carries, and its own keys win, so a suite split into parts keeps each part's title and shares the author, edition, provenance and copyright. A card value sits on one line: a title wrapped onto a second line ends the card and is refused.

For a file holding several poems, `--split-on` cuts it into one carded specimen per poem. Bare, it splits on a run of two or more blank lines; a single blank line is a stanza break and never splits. `--split-titles` lifts each piece's first line as its title. `dr/README.md` has the separator forms and the reasons both are opt-in.

Three things are refused, because a run directory is a record: overwriting a compile that exists, replacing a specimen other compiles are pinned to, and naming a run with no specimen to start it. `--force` covers the first two, and a refusal leaves nothing behind.

Without `--run`, a compile is a one-off. It goes to `compiled-run/`, nothing saves the specimen beside it, and the next one-off overwrites it. `--label` names a folder inside a run, so it is refused without `--run`. `--out DIR` sends a one-off somewhere else.

Give `prompt.md` to the model, by upload where the shell takes one, and save the reply beside it as `output.md`. That is the name the existing runs use and the one the `verify` examples assume; a read produces a reading and a workshop a treatment, so the file is named for its place rather than its contents. The directory is then a complete record of what was asked, what was loaded, what was read, and what came back. `tools/run-card.py` gathers it onto the run card afterwards, taking the conditions from the manifests and the commands from the `command.txt` files, so nothing has to be copied down by hand. The two things no file knows are which model ran the prompt and what it was told beyond the prompt, and those matter most when a prompt goes to an agent rather than a chat.

A regression case works the same way, with `--out` and its own prompt:

```
python -m dr regress --cases R1 --out runs/2026-11-24-R1
```

then `reader-output.md` saved beside the prompt, and the operator's reading of it against the case manifest and the suite's criteria. `regression/README.md` has the procedure and a guide to the fourteen cases, and `regression/tools/README.md` has the cheaper form of it, where the framework is attached as files and only the wrapper is pasted.

Under version control, keep the outputs, the manifests and the commands, and drop the prompts: a prompt regenerates from the manifest's request and hashes, and fourteen of them come to 47 MB. The `.gitignore` ignores the compiler's default output directories (`compiled-run/`, `compiled-regression/`), any `run-*/` scratch directory, and prompt files inside `runs/`, while leaving the rest of `runs/` to be committed.

If the interface caps a single paste below the prompt's size, `--part-size 400000` splits at file boundaries into `prompt-partNofM.md`, each opening with a line saying so.

## Files

Versions are the ones in this bundle. For every file the boot registers, its Module Registry agrees with the version below. Registry Gaps lists the files it doesn't register correctly.

Core and policy:

| Stem | Version | Role | Load when |
|---|---|---|---|
| `0-poetics-boot-hollow` | 0.25 | Boot: load order, module registry, plugin registry, Outstanding and Closed lists | Always |
| `0a-portable-poetics-kernel` | 0.3.21 | Kernel: register, reading procedures, checkpoints, directives, designation and source policy, output formats, bay contracts, found text, Poetics Scan, Live Room | Always, first |
| `0c-voice-designations` | 0.8 | Designation set, leak tiers, calibration-collision rule for voices, modes, and calibrated extensions, take versus specimen | Always, with any voice, mode, or `13` |
| `0b-voice-slot-registry` | 0.8 | Slot matrix, voice test, candidate log, reopen conditions | Only when slot status is in question |
| `0d-apparatus-provenance` | 0.3 | History and rationale. Loaded by nothing. Not in this bundle | Never; read for background |
| `voice-volitional-map` | 0.2 | The five voices' aims, completion tests, and failures in one table | Never; read for background |

Voices and modes:

| Stem | Version | Role | Load when |
|---|---|---|---|
| `1-rother-voice-module` | 0.3.1 | ASSAY voice; holds the default verdict slot | Reception and canon questions; any reading with no more specific voice |
| `2-harris-voice-module` | 0.3.1 | PLUMB voice | Labor, prison, soldier, body-in-system specimens |
| `3-kowit-voice-module` | 0.3.1 | TARE voice; JIG rides it | Plain speech, body cost, gating; any workshop |
| `3-perloff-voice-module` | 0.3.1 | RETICLE voice | Procedural or avant-garde specimens |
| `5-hersh-voice-module` | 0.1 | DATUM voice | A specimen's account of itself against a record; needs `11` |
| `4-gonzo-mode` | 0.3.1 | VISE style mode; rides any voice | On request |
| `3a-workshop` | 0.7.5 | JIG workshop mode, with found-text treatment and named contrast trials | Workshop requests |

Extensions and notes:

| Stem | Version | Role | Load when |
|---|---|---|---|
| `7-device-inventory-extended` | 0.5 | 192 devices in Categories A to G, the Hermetic re-sort (H), training corpus (I), specimen clusters (J), and Scan Mode (K). Replaces the kernel's lite inventory while loaded | Any reading that needs device-level naming; Scan Mode; workshop; device names for `13` |
| `7a-nom-function-battery` | 0.2 | Five function-level tests built from the inventory's Nôm and English-simulation entries. Runs on every specimen while loaded | Double-surface or script-friction questions; needs `7` |
| `8-frye-extraction` | 0.6 | Radical of presentation, paired fallacy guards, and melos and opsis channel separation. No voice zone | Rendering and reception questions; by default for any specimen whose kind is not poem |
| `9-casanova-extraction` | 0.7 | Seven tools and one directive on a work's position in international literary space, gated by a crossing test. No voice zone | A positional claim that changes what the page shows |
| `10-monadology-foundations` | 0.2 | Leibniz foundations for three house disciplines. Fires nothing | When those foundations are in question |
| `11-provenance-grading-extension` | 0.1 | P0 to P5 claim ladder | DATUM; auditing catalog stakes |
| `compartmentalization-engine` | 0.1 | An engine type and a constrained opt-in lens | A poem built around a wound it walls off rather than resolves |
| `12-confinement-inventory` | 0.17 | Confinement catalog | Confinement Bay; catalog work |
| `13-speaker-dials` | 0.3 | Speaker dial catalog: nine dials, four checks, trial forms, eleven experiments | Workshop dial trials; needs kernel 0.3.16 and `3a` |
| `15-martino-extraction` | 0.1 | Seven operations from a musician's rebuilt system; fires on warrant | On request |
| `14-attridge-staten-extraction` | 0.2 | Fourteen reading operations from a dialogue between two critics, with a refusal ledger. No voice zone | Any reading that wants its tools; fires on warrant |
| `session-record-2026-10-08.md` | none | Record of the October 2026 session: the found-text widening, extraction 14 and its ruling, and the Hồ Xuân Hương recurrence | Never loaded; read for history |

The stems use the kernel's File Reference Rule: references name the unversioned stem, file names carry the version, and you resolve each stem against what's on disk.

Seven full monty plugins carry source-bearing calibration. Six cover single poems; the seventh covers a critic's book.

| File | Handle | Calibration |
|---|---|---|
| `full-monty-snowcrust-example` | Snow Crust | Floor-origin hypothesis and accidental ars poetica |
| `full-monty-santos-small-branch-v0.2` | Small Branch | Sayability, seam pressure, and appropriation risk |
| `full-monty-wyatt-whoso-list-plugin` | Whoso List | Steganographic surface and load-bearing foreignness |
| `full-monty-kowit-hell-plugin` | Kowit Hell | Complaint loop and comic clarity |
| `full-monty-jeffers-hellenistics-plugin` | Hellenistics | Anti-laundering engine default and transparent ugliness |
| `full-monty-kowit-poetry-reading-plugin` | Poetry Reading | Captive attention and access asymmetry |
| `full-monty-gilson-coscienza-plugin` | none | Source-bearing Coscienza calibration from Gilson's *Dante the Philosopher*, with added directives. `7a` and the Compartmentalization Engine use its Critic's Projection Error directive when it's loaded |

Plugins are private and opt-in. The compiler loads none unless `--plugins` names them, by handle or stem (`--plugins "Snow Crust" Gilson`), and Full Monty State is `absent` until one is named. The apparatus runs without them, and a loaded plugin enriches calibration under the active zones without taking them over. The two Kowit plugins are calibration collisions: TARE stands down for both specimens, and the compiler warns when one is loaded into a workshop or alongside TARE.

Not in this bundle: `0-poetics-boot`, the original private core, which loads as a legacy full monty plugin when you supply it. The edit scripts, boot companions, and corpus-repair scripts from the catalog sessions aren't here either. Every edit they carried is already in the files above.

### Registry Gaps

The boot calls itself the apparatus's only complete inventory. At v0.18 it disagrees with this bundle in three places, and `dr lint` reports each one against the files on disk:

```
$ python -m dr lint
INFO  disk: 0d-apparatus-provenance is in framework-registry.json but not on disk
WARN  boot: 7a-nom-function-battery is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: 9-casanova-extraction is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: 10-monadology-foundations is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: compartmentalization-engine is on disk and loadable but the boot's Module Registry does not list it (known Registry Gap)
WARN  boot: boot's plugin registry gives Small Branch as full-monty-santos-small-branch-example; the file on disk is full-monty-santos-small-branch-v0.2.md (known Registry Gap)
WARN  boot: plugin Gilson (full-monty-gilson-coscienza-plugin) is on disk but not in the boot's Plugin Registry
```

The boot lists `9`, `10`, and the Compartmentalization Engine module as referenced and not held; all three are here. It doesn't register `7a`, `voice-volitional-map`, or the Gilson plugin, and no apparatus file references `7a`. Its plugin registry names Small Branch by a stem that isn't on disk. `dr/framework-registry.json` carries the on-disk truth and aliases the Small Branch stem, so the compiler loads from the disk, per the File Reference Rule. The gap is item 16 under Outstanding, and lint is the check that it hasn't widened.

## Loading

The compiler performs the load step. `dr explain` shows what a request resolves to and why, before anything is written:

```
$ python -m dr explain workshop --specimen draft.txt --dial-trial
Request:       workshop; voices TARE
Request line:  workshop this specimen
               dial trial
Snapshot:      /path/to/Diagnostic_Reader
Specimens:     draft.txt

step file                                             version      size  why
0    0-poetics-boot-hollow-v0_25.md                   0.25        25 KB  entry point
1    0a-portable-poetics-kernel-v0_3_21.md            0.3.21     132 KB  task Workshop
2    0c-voice-designations-v0_8.md                    0.8         22 KB  task Workshop
4    7-device-inventory-extended-v0_5.md              0.5         84 KB  task Workshop
4    12-confinement-inventory-v0_17.md                0.17       452 KB  task Workshop
4    13-speaker-dials-v0_3.md                         0.3         53 KB  dial trial or dial overlay requested
5    3-kowit-voice-module-v0_3_1.md                   0.3.1      189 KB  task Workshop; voice TARE
6    3a-workshop-v0_7_5.md                            0.7.5      662 KB  task Workshop; JIG workshop

Full Monty State: absent
Total: 1.62 MB across 8 files; ~404,907 tokens at 4 chars/token
Plan OK.
```

The `step` column is the boot's load order below. The `why` column is the chain that put the file in the plan: the task's minimal set, a named voice or mode, a flag, or a hard dependency of another file (`--voices DATUM` brings `11` in as `required by 5-hersh-voice-module`). The compiler checks every version floor against the files on disk and refuses a plan that breaks one. `--max-tokens N` refuses a plan over budget. The rest of this section states the rules the compiler encodes, from `dr/framework-registry.json`; they hold when files are loaded by hand, and the compiler is what checks them.

The compiled prompt opens with a notice that the load step was performed, the load set as a table with each file's sha256, any withheld files, then the framework files in order, the specimen card, the load set repeated with withheld files named, and the request line. The repeat exists because the boot's Module Registry and the kernel's cross-references both look like inventories and list files the condition may not hold; the loading report is written against the repeated table, with every file marked used or unused and anything the apparatus names outside it marked absent. Withholding a file is a declared operation: `--withhold 11` removes it from the plan and lists it in the prompt under WITHHELD FILES, so the apparatus switches the dependent procedure off instead of rebuilding it. The regression suite's R10 cases are this flag.

The boot's load order:

1. Load `0a-portable-poetics-kernel`.
2. Load `0c-voice-designations`.
3. Load `0b-voice-slot-registry` if slot status matters.
4. Load the extensions the task needs: `7` for device names, `11` for DATUM, `12` for Confinement Bay, `13` for dial trials, `8` for any specimen whose kind is not poem.
5. Load the voice modules.
6. Load modes last, since VISE and JIG both ride a voice.
7. Load plugins only when source-bearing calibration is needed.
8. Set Full Monty State. The default is absent.

The order is tolerant in a chat; a file that arrives later applies from the next turn. The compiler emits the files in this order every time.

**Warning:** load `0c-voice-designations` before any voice module. Without it, every voice labels its output with its calibration source's name, and the apparatus is out of policy from the first verdict. Every voice module lists `0c` as a hard dependency in the registry, so the compiler brings it in; `--withhold 0c` removes it and warns.

Hard dependencies: `5` needs `11`. `7a` needs `7`. Confinement Bay needs `12`. Dial trials need `13`, which needs kernel 0.3.16 and names its devices from `7` at 0.2 or later. Found-text treatment in the workshop needs kernel 0.3.17, and the workshop's card at 0.7.1 needs kernel 0.3.19. The registry holds these as `requires` and `floors`; `dr lint` checks them against the disk.

Minimal sets by task, with the command that loads each:

| Task | Load | Command |
|---|---|---|
| Quick reading | `0a`, `0c` | `dr read --quick` |
| Full reading | `0a`, `0c`, `7`, and the voice modules the specimen calls for | `dr read --voices PLUMB` (ASSAY when none is named) |
| Triangulated reading | `0a`, `0c`, `7`, and at least two voice modules | `dr read --triangulate --voices ASSAY PLUMB` |
| Record-against-account reading | `0a`, `0c`, `11`, `5` | `dr read --datum --account note.txt` |
| VISE verdict | The reading set plus `4` | `dr read --voices PLUMB --vise` |
| Scan Mode | `0a`, `0c`, `7` | `dr scan canon --devices apostrophe` |
| Workshop | `0a`, `0c`, `3-kowit`, `3a`, `12`, and `7` for device names | `dr workshop` |
| Workshop with dial trials | The workshop set plus `13` | `dr workshop --dial-trial` |
| Found-text reading | `0a`, `0c`, `7`, `8`, and the voice modules the specimen calls for | `dr read --kind "news report"` |
| Found-text workshop | The workshop set plus `8` | `dr workshop --kind "news report"` |
| Catalog extraction | `0a`, `0c`, `11`, `12`, and `3a` for the Bay's field contract | `dr extract` |

The boot is in every set as the entry point; `--no-boot` drops it. The voice modules carry the size: `1` is 635 KB and `2` is 532 KB, almost all of it source corpus, which is the calibration and stays. A quick read is about 42k tokens, a one-voice sidecar about 220k, a two-voice triangulation about 355k.

A missing file switches off what depends on it, and the apparatus says so rather than rebuilding the file's contents from memory. Without `7` a reading uses the kernel's lite device bins. Without a voice module, that voice appears as a compressed note in the default register or stays absent.

## Readings

The reading is the apparatus's standard mode. The kernel defines it, the voice modules take its voiced zones, and the device inventory sets its device resolution. VISE and Scan Mode end in a reading, and the workshop borrows the reading's gate.

### Requesting a Reading

Put the poem in a text file with its poet, date, and edition, and compile:

```
$ python -m dr read --quick --specimen apple-picking.txt --title "After Apple-Picking" --author "Robert Frost" --date 1914 --edition "North of Boston"
```

The card fields can live in the file instead, as a header block of `Key: value` lines ended by a blank line; the keys are title, author, date, edition, kind, unit, provenance, copyright, and found by. Flags override the block. In a chat, the same request is the poem on the page with its provenance and the request line:

```text
Quick read. Robert Frost, "After Apple-Picking," North of Boston (1914).

[poem text]
```

Reading requests are plain language. The kernel and the voice modules define the conditions a request meets, not fixed command strings, so the forms below are examples rather than a grammar. The compiler renders each flag as one of them, and `--ask "..."` appends anything the flags don't cover:

| Flag | Request line |
|---|---|
| `--quick` | `Quick read.` |
| (default) | `Full sidecar.` |
| `--triangulate --voices ASSAY PLUMB` | `Triangulate ASSAY and PLUMB.` |
| `--triangulate --voices all` | `Triangulate this. After the verdict, list what fired, what stood down, and what was switched off.` |
| `--verdict PLUMB` | `PLUMB closes.` |
| `--voices ASSAY` | `ASSAY verdict.` |
| `--counter-voice TARE` | `Add TARE as counter-voice.` |
| `--datum --account note.txt` | `DATUM verdict on the poem and its note.` |
| `--hermetic` | `Run the Hermetic chamber reading.` |
| `--battery` | `Full battery report.` |
| `--kind label` | `Read as found. Kind: label. Unit: line.` |
| `--poetics-scan-only` | `Poetics scan.` |

What each form asks for:

```text
Quick read.                                      minimal runtime
Full sidecar.                                    full diagnostic; voices take the zones they claim
Triangulate this.                                sidecar with commentary from every voice that has something distinct to say
Triangulate PLUMB and DATUM. PLUMB closes.       named voices; named verdict voice
ASSAY verdict.                                   one voice on the closing verdict
Add TARE as counter-voice.                       a second voice in a zone another voice holds
DATUM verdict on the poem and its note.          omission audit of the poet's account against the page
Run the Hermetic chamber reading.                Section H lens, where the poem's structure warrants it
Full battery report.                             all five Nôm battery grades, non-triggers included
Read as found. Kind: label. Unit: line.          a found text as specimen; the Poetics Scan runs first
Poetics scan.                                    the scan alone, with its grade and addresses, then stop
```

Operator input isn't governed by the designation policy, so `Rother verdict` and `ASSAY verdict` reach the same voice. Output carries the designation either way. A reading names its specimen in full; the policy masks who supplies the register, never who wrote the poem.

### Minimal Runtime

The kernel's short form, for when you need speed:

```markdown
Pressure point: [line or seam]
Current engine: [one sentence]
Coscienza risk: [over-read or under-read]
Live hypotheses: [dominant plus up to two]
Directive fired: [one portable directive]
Take: [live parts and overdubs at their addresses; with no overdubs, the nearest candidate and the test it passed; then what to listen for on the next pass; or stood down with the reason]
Verdict: [plain paragraph]
```

Filled in for the request above, abridged and written for this README:

```markdown
Pressure point: the close, where the speaker can't say whether his coming sleep is the woodchuck's or "just some human sleep."
Current engine: exhaustion turns the finished harvest into a dream the speaker can't classify.
Coscienza risk: over-read. The death reading is available, and the poem holds it level with ordinary sleep rather than choosing it.
Live hypotheses: dominant, the sleep stays unclassified; qualified-live, the harvest stands for a finished life's work.
Directive fired: Weak Signal. The one witness who could answer is gone, and the close turns on that absence.
Take: live. The opening's ladder comes back in the instep that "keeps the pressure of a ladder-round," and the ice pane the speaker let "fall and break" returns in the harvest's rule, "lift down, and not let fall." The short lines land where sleep takes over: "But I was well / Upon my way to sleep before it fell." No overdubs. The nearest is "ten thousand thousand fruit," which passes the stock-phrase test: the count answers the cellar's "load on load" and goes straight to "touch." On the next pass, listen for the ladder that stays in the body after the climbing stops.
Verdict: The poem won't settle what kind of sleep is coming. A reading that names it death supplies the answer the poem withholds.
```

The same poem is the catalog's Apple-Picking specimen; see Confinement Inventory for the entries extracted from it.

### Sidecar

`dr read` without `--quick` compiles the sidecar; in a chat, ask for it. Its fields, from the kernel:

```text
## [Specimen Title]
### Provenance                date, source, author, making context, source status
### Architecture              the structural shape in mechanism terms
### Fracture Surface          strain, rupture, seam, overfit, underfit, contradiction, turn
### Coscienza                 forward axis and reverse axis
### Core Dimensions           stance, frame, vector, depth, lattice, pressure
### Device Inventory          only devices that fire, with period fit
### Mixed Log                 dominant, qualified-live, and closed hypotheses with reasons
### Genopersistation          L0, L1, L2, L3
### Rendering Note            only when the rendering is degraded or heavy
### Pressure Points           what removal would cost the poem most
### Phase Tensions            Failed System, Intentional Glitch, Transparent Argument, or open
### Portable Directives       each directive that fires
### Triangulated Commentary   voices with something distinct to say, each in its own person
### Final Classification      type, operating mode, infrastructure, pressure point, resonant line, take, diagnostic lesson
### Verdict                   plain prose, or the bound voice
```

Field labels stay in the default register even in a voiced sidecar; a voice writes the prose inside its zone, never the label. Empty bins stay empty, and a dimension or layer with nothing in it can be omitted when omission is clearer than a filled list.

The kernel's Rendering Conditions include a self-interference clause. The sidecar is itself a rendering that taxes the reader, and when a plain reading would serve the poem better, the apparatus says so and gives the plain reading.

### Kernel Procedures

Every reading runs under the kernel's operating rules. Among them: treat the poem as conscious until evidence shows otherwise; name the mechanism before the mood; attach every framework term to evidence; keep no more than three live hypotheses at output; cut every apparatus term that decorates.

Coscienza checks awareness on two axes. The forward axis bars crediting the poem with awareness it doesn't show. The reverse axis bars protecting the poem from awareness it does show. Its prompt:

> Where am I assuming the poet did not know what they were doing? What evidence supports that assumption?

Engine vs. Residue asks whether removing a feature collapses the poem's argument. Politically charged, violent, classed, gendered, or coercive material defaults to engine and moves to residue only after a counterfactual reading proves the poem survives without it.

The six core dimensions each carry a prompt:

| Dimension | Prompt |
|---|---|
| Stance | Who is speaking, and from what posture? |
| Frame | What setup licenses the content? |
| Vector | Which way is the poem trying to pull the reader, and is the pull declared or hidden? |
| Depth | How many things is the poem doing at once, and how do they coordinate? |
| Lattice | What holds the poem up, and where is it under stress? |
| Pressure | Where would removal collapse the poem? Every reading names at least one pressure point. |

Genopersistation names the layers by which a poem persists:

| Layer | Covers | Operations that run there |
|---|---|---|
| L0 artifact surface | The page: words, syntax, sound, lineation, image, punctuation | Rendering Conditions, for load the page's presentation adds |
| L1 compositional making | Making conditions that bear weight | Conditions Reading; Muse-Machinery Reading for long careers |
| L2 institutional support | Publishers, anthologies, prizes, schools, platforms | Conditions Reading |
| L3 reception management | Critical traditions, syllabi, reputational repair | Selective Salvage; Algorithmic Reconstitution when model output is part of the reading |

The Mixed Log keeps hypotheses live until evidence closes them:

```text
Hyp A: [claim]
Evidence: [support]
Status: dominant / qualified-live / closed
Reason: [closure reason, if closed]
```

A hypothesis closes when the text contradicts it, a documented authorial statement contradicts it, or a rival explains the same features without remainder. Interpretive humility doesn't close a hypothesis. At output, one is dominant and at most two are qualified-live.

Phase Tensions classify the poem's strain as Failed System, Intentional Glitch, or Transparent Argument, named only after the Mixed Log has been tested.

The Portable Calibration Directives state a hard specimen's diagnostic force as a prompt. The kernel holds nineteen: Floor-Origin Hypothesis, Accidental Ars Poetica, Steganographic Surface, Weak Signal, Load-Bearing Foreignness, Sayability Test, Appropriation Risk, Seam Pressure, Anti-Laundering Engine Default, Register Is Not Referent, Transparent Ugliness, Complaint Loop, Body-Cost Rule, Cult-Gating Diagnostic, Plain Speech as Anti-Laundering, Defamiliarization Engine, Function Before Parts, Parasitic Effort, and Access Honesty. Two supplemental directives follow them: Captive Attention Mechanism and Access-Asymmetry Mode.

Six constrained opt-in devices fire only on their stated warrant: English-Nom Hybrid Signals, Crip Space-Time Deformation, Acausal Apparatus, Hermetic or Alchemical Chamber Reading, Compartmentalization Engine Reading, and Embodied Attention Quality. Acausal Apparatus fires only on an explicit request and requires the apparatus to declare its philosophical commitment first.

### Checkpoint Gate

Every reading passes ten checks before it ships:

| Checkpoint | Question |
|---|---|
| 1 Engine vs. Residue | Would removing the most charged feature collapse the poem's argument? Is any claimed confusion one of sound or of sense? |
| 2 Period Fit | Was this device, frame, or vocabulary available at the moment of composition? Later frames are marked retrospective. |
| 3 Coscienza | Is the apparatus over-crediting or under-crediting awareness? |
| 4 Hypothesis Closure | Have live hypotheses been resolved under the closure rule? |
| 5 Source Exposure | Does the reading quote only what it needs? |
| 6 Decoration vs. Diagnosis | Does each named term reveal a mechanism the reader would otherwise miss? Did the effect each named device carries register in reading order, before the scan named it? |
| 7 Voice and Extension Calibration | Does voiced output obey its module, speak in voice rather than report, and carry a designation? |
| 8 Default Register | Does the unvoiced prose obey the default register? |
| 9 Weak Signal and Absence | What is faint here that does heavy work, and what is missing that this kind of poem would carry? |
| 10 Rendering | Is any difficulty judgment contaminated by the rendering? |

The kernel's output gate closes the run:

> Did the reading name the mechanism, pressure point, evidence, live uncertainty, and source exposure choice in plain terms?

### Live Room

The Live Room is for reading. It tells you where a poem's parts answer each other, so that on the next pass you hear them, and where a part was laid on and goes flat. It is the kernel's judgment after the reading, from 0.3.20, and it asks whether the parts played together in one take, the way a band plays in one room, or were laid down one at a time against a finished track:

> Did the parts play together in one take, and where do they answer each other?

The parts are everything that sounds in the poem: the speaker, the images, the syntax, the line, the sound, the form, the occasion, and the influences it carries. A live part answers what another part just did, in reading order, and is credited with two addresses and the reaction between them. An overdub fits the poem and nothing answers it. It shows one of three signs: swap, where the part could be exchanged for another of its kind and no other line would change; stock phrase, where a set phrase stands where speech would be; and leader, where one influence sits up front and the others fill slots it set for them. A take that finds no overdubs still names the nearest candidate, at its address, and the test it passed, so "no overdubs" carries evidence the way a live part does. The nearest candidate is only the closest call and doesn't have to fail. Every take but a stand-down ends with a listening line, what to listen for on the next whole pass, at its address: the live part that carries the take, or, when nothing played, the overdub to hear going flat.

A quick read reports it on a `Take:` line, and a sidecar in Final Classification's `take` field:

```text
Take: live; no overdubs, nearest at L6, passes the swap test because L11 answers it; listen for L2 to L9
Take: live with overdubs, at L4-9 and L14; listen for L15-17
Take: overdubbed; hear L3 go flat
Take: stood down, cut-up
```

The evidence is what registered on a whole pass in reading order. A later pass read whole counts, the way a record played again is heard whole. A pass that goes back to fit the pieces together is assembly, and a part that comes alive only then was mixed by the reader. A voice that makes a part matter by bringing in biography or reception is credited in Triangulated Commentary and leaves the take alone. Engine and take are separate questions: a part can be engine and still be overdubbed.

The judgment doesn't score polish or effort, and roughness, dashes, and direct address can be overdubbed too. It stands down for a cut-up, a collage, a cento, a found text read as found, and a rendering that broke the take; on a lyric it flags itself as made without the carrier. When the take is live, the verdict says so and gives the reasons. A verdict bound to a voice may argue with the take field and does not change it.

It runs in every reading, quick or full, and needs no flag. To point a reading at it, or to ask for it alone:

```
python -m dr read --quick --specimen poem.txt                               the take is a line in the quick read
python -m dr read --specimen poem.txt                                       and a field in the sidecar
python -m dr read --quick --specimen poem.txt --ask "Where do the parts answer each other? Tell me what to listen for on the next pass."
python -m dr read --quick --specimen poem.txt --ask "Live Room only: the take, with live parts and overdubs at their addresses."
python -m dr read --triangulate --voices ASSAY TARE --specimen poem.txt --ask "Fill the take before the commentary."
python -m dr workshop --specimen draft.txt --ask "Name the live parts and the overdubs. Is the retake the route?"
```

In a chat:

```text
Quick read. Where do the parts answer each other? Tell me what to listen for on the next pass.
Quick read. Live Room only: the take, with live parts and overdubs at their addresses.
Full sidecar. Fill the take before the commentary.
workshop this specimen
Name the live parts and the overdubs. Is the retake the route?
```

A draft gets the same reading in the workshop, which carries the take into the Workshop Verdict and the retake route; see Workshop. `proposals/2026-12-13-live-room.md` holds the sources and a worked case on Kowit's "Hell", which comes out live with overdubs at the place-name catalog and at "In a word".

### Found Text

The specimen need not be a poem. A play excerpt, a screenplay page, fiction or newspaper prose, a cut-up, a label, or a stretch of correspondence enters on the same terms, and the apparatus runs the same operations on it; where a kernel procedure says poem, read specimen. The kernel's Found Text Compatibility asks the specimen card for two declarations the procedures need. Kind names what the text presents itself as and sets the baseline for the absence scan, so a report is measured against reports. Unit names what an address counts and sets the address forms:

```text
Sp 4         speech 4, in a play or script
SD 2         stage direction 2, counted separately
P3           paragraph 3; P3 s2 is its second sentence
Hd / Dl / By headline, dateline, byline
Frag 7       fragment 7, in a cut-up or found assembly
```

Request a reading of found text with its kind. `--unit` defaults from the kind (paragraph for a news report, speech for a play excerpt, bar for a lyric):

```
$ python -m dr read --specimen report.txt --kind "news report" --edition "[source, date, edition]"
```

which renders:

```text
Read as found. Kind: news report. Unit: paragraph. [source, date, edition]

[text]
```

Before the voices read it, the Poetics Scan grades what stands up, with an address for every grade:

| Grade | Meaning | Evidence |
|---|---|---|
| Overt | Devices fire on the page with period fit | Device inventory |
| Covert | A pattern exceeds what the kind requires, and removing it leaves the kind's purpose intact | Weak Signal, then Engine vs. Residue run against the kind |
| Latent | No device fires; a position with a knowledge limit, or a setting doing cover, exists with no surface using it | Confinement extraction, dial page test |
| Null | Nothing stands up. The scan reports it and stops | A completed result |

`poetics scan` runs the pass alone. A grade without an address is Poetics Projection, and the forward axis of Coscienza is the guard. A found text has two composition moments, the source's and the finder's; Period Fit names which one a device belongs to, and Coscienza reads the page's awareness at both without attributing either. Register Is Not Referent fires by default on report kinds. Load `8` for found text: radical of presentation is the first field a play and a label differ on, and a found text read as a poem has changed radical by construction.

A found text's provenance is `found`, which admits both the standard reading and the workshop; you choose the route. A found-text reading is also distinct from a voice's non-poem take, which addresses a subject with no text on the page; `0c` states the test.

### Voices

Five voice modules can take zones in a reading. A voice declares its zones, governs only those, and speaks in its own person inside them. The default register governs everything else.

| Designation | The word | Calibration source | Unit | Fires when | Holds silent when |
|---|---|---|---|---|---|
| ASSAY | a test of a metal's purity; here, whether a work is worth its ranking | Rother | a ranking | A work is valued above or below what its inheritance earns | No misfiling to correct |
| PLUMB | to find a depth with a weighted line; here, how deep the cost goes | Harris | a witness | A system hides its cost and there's ground to stand on | No ground, or the subject sits above the body |
| TARE | the container's weight, which a scale subtracts by resetting to zero; here, the dressing comes off to find the poem's true weight | Kowit | a relationship | Cost is laundered or a reader is gated | A difficult poem earns its difficulty |
| RETICLE | the grid of lines in an eyepiece; here, a measuring grid laid over the page | Perloff | a genealogy | A procedure is present and misnamed as noise | The force is narrative, bodily, or vernacular |
| DATUM | the fixed point measurements are taken from; here, the record an account is measured against | Hersh | a record | An official account and a record both exist | Either is missing, or interpretation was asked for |

The names describe what each voice does and have no connection to the critics. If a voice's source changed, its name would stay.

Every voice can hold the closing verdict and a triangulated commentary paragraph, and every voice except DATUM can translate the device inventory into its register. Each also holds special zones: ASSAY an institutional-rhetoric auxiliary; PLUMB a body-in-system witness section; TARE the cult-gating, body-cost, and moral-substrate diagnostics; RETICLE lineage placement and a re-readability test; DATUM the omission audit.

Which voice takes the verdict:

- ASSAY holds the default verdict slot. With no more specific voice loaded, it closes.
- A voice whose specimen conditions hold is more specific and takes the verdict.
- The specific cases: PLUMB for labor and institutional harm, TARE for plain speech and bodily cost, RETICLE for formal procedure, DATUM for an account measured against a record.
- ASSAY stands down where the live question is what an account omits, even though the slot would otherwise fall to it.
- One voice per zone. A voice stays inactive when another holds the zone, unless you ask for it as counter-voice (`--counter-voice TARE`).
- A voice whose calibration source wrote the specimen stands down, recorded as a jurisdiction note with no stated cause.

In triangulation, the commentary opens with one line of common ground in the default register, what every deployed voice agrees is given on the page, with an address; a triangulation in which nothing is agreed says so, and that is a finding. Then each voice with something distinct to say speaks in its own person under its designation, and the disagreement stands unsmoothed against the common ground. A loaded voice with nothing to say holds silent or leaves a compressed note. The shape, with the voiced prose left out:

```text
### Triangulated Commentary

Common ground: [what every voice agrees is on the page, with an address]

PLUMB
[first person: what the system cost, at ground level]

DATUM
[first person: what the poem's note leaves out, each claim graded]

PLUMB and DATUM disagree on the guarantor. The verdict rests on the record.

RETICLE has little distinct purchase here. The poem's force is narrative, bodily, or vernacular rather than formal-procedural.
```

The pairings are built to disagree, and the modules state what each disagreement tests:

| Pair | What the disagreement tests |
|---|---|
| PLUMB and DATUM | Presence at the scene against the record as guarantor. State which one carries the verdict. |
| ASSAY and DATUM | Reassigning a work's position against recording what its account omits. Write adjacent sections; neither annexes the other. |
| TARE and RETICLE | Plain speech against defamiliarization as the anti-laundering move. Each suspects the other's virtue of being a gate or a platitude. |
| RETICLE and DATUM | The procedure read off the page against the poet's account of it. |
| ASSAY and TARE | Whether plainness has become a virtue signal, or sophistication a gate. |
| PLUMB and RETICLE | Where a formal claim touches a body, against what procedure makes the body legible as writing. |
| PLUMB and TARE | Reporting a system through bodies, against testing the depth of life the poem springs from. |

A bound zone is written in the voice, never about it. Checkpoint 7 fails reported speech:

```text
Fails:   TARE would say the turn comes when the poem shows the cup in the sink.
Passes:  The turn happens when the poem stops telling us what grief is and shows us the cup in the sink.
```

The passing line is the TARE module's own device-translation example. Device translations differ by register: TARE renders devices as craft action, PLUMB in plain working terms, and RETICLE keeps the formal names, which are native to its register.

Voiced blocks carry one designation label and count as Active Synthesis, never a statement by the real critic:

```text
ASSAY verdict:
PLUMB verdict:
TARE verdict:
RETICLE verdict:
DATUM verdict:
```

The ASSAY, TARE, and RETICLE modules still instruct labels built from their sources' names. `0c-voice-designations` supersedes that one instruction at runtime, which is why it loads before any voice.

DATUM reads a poem through the poet's own account of it: an author's note, an interview, a jacket claim, a headnote. Its procedure records the account at P2, attributed on the record, and reads the poem at P0, on the page. It then names where the account diverges, grades the divergence, and enters a thing the account should mention and doesn't as P5. It closes by naming what the omission protects. The verdict records the gap and stops. A poem with no account of itself gets no DATUM verdict. `dr read --datum --specimen poem.txt --account note.txt` supplies both texts; the account is embedded as its own section, held at P2, after the specimen. The regression suite's R11 is this reading, The Raven against Poe's "The Philosophy of Composition."

Extractions have no voice zone. When `8`, `9`, or `13` meets a voice on the same specimen, the voice speaks and the extraction enters as a note in the default register. A reading where that happens states the imbalance.

### Devices in a Reading

Without `7`, the Device Inventory field draws on the kernel's lite bins: Frame, Voice, Tense and Mood, Lattice, Reference, Closure, and Ethical devices. Loading `7` replaces the lite bins for every reading; the two never run in parallel.

| Category | Devices | Count |
|---|---|---|
| A | Deictic and scalar | 24 |
| B | Sonic and prosodic | 30 |
| C | Syntactic and sentence | 30 |
| D | Figural and rhetorical | 33, of which 4 are Nôm or English-simulation |
| E | Structural and compositional | 33 |
| F | Visual and typographic | 20, of which 5 are Nôm, simulation, or wildcard |
| G | Pragmatic and ethical | 22 |

v0.3 added three devices for found text: stage direction and dateline in E, attribution formula in G. Period fit applies to every named device, and bins stay empty when nothing fires; forced fill fails Checkpoint 6. From kernel 0.3.18 a device is credited only where the effect it names registered in reading order before the scan named it; the scan finds, the question credits. The Nôm and English-simulation entries stay behind the English-Nom Hybrid Signals opt-in. Section H, the Hermetic or Alchemical Chamber Reading, re-sorts the devices into vessels, seals, valves, and transmuters. It fires on the specimen's structural warrant, and a request runs it only where that warrant exists. Its prompt:

> Identify the chamber. What V devices define it? What S devices close it? What Va devices regulate its breathing? What T devices are running inside it? What is the chamber producing as output that it did not contain at input?

A chamber that is sealed but produces nothing new is the failure the lens exists to catch.

### Reading Extensions

These attach to an ordinary reading without adding a mode. Each announces itself only when it changes the output. The compiler loads them with `--extensions`, all at once with `--extensions all` or by feature name or identifier: `frye` or `8`, `casanova` or `9`, `monadology` or `10`, `attridge-staten` or `14`, `compartmentalization`, and `battery` or `7a`, which brings `7` with it. `8` needs no flag on a found text; any `--kind` but `poem` loads it.

`8-frye-extraction` adds a radical-of-presentation field: acted, recited, sung or overheard, or written. It adds a changed-radical note when reception delivered the poem through a different channel:

```text
Frye Extraction: [tool name] applied.
```

`9-casanova-extraction` adds a position note only when it can name the textual feature the position explains. A position note with no feature attached is cut.

`14-attridge-staten-extraction` carries fourteen reading operations from a book-length dialogue between two critics: a consequence sweep that demotes a hypothesis on loose fit, an activated-association test, a physical-first reading order, a scene-of-utterance reconstruction with a null case, figure reversal with a locking criterion, a convention discount, a shorn-of-context test with three knowledge tiers, a ban on translating a poem into the doctrine behind it, a presupposition sweep, a coasting map, a connective map, a blockage-or-release test for obscurity, an inverse-stringency rule for resistant texts, and a translation test for structural elements. Each fires on warrant and writes into a field the kernel already has:

```text
Reading Discipline: [tool name] applied.
```

The extraction's source also occasioned two kernel seams at 0.3.18, the reading-order question at Checkpoint 6 and the common-ground line in triangulation, which run whether or not the extraction is loaded. Every tool in the file is a brake, and from its 0.2 the file says so: the kernel's crediting machinery governs wherever a tool meets it, and no tool may refuse a finding that has an address.

`7a-nom-function-battery` runs five tests silently on every specimen and reports fires at point grade or above inside the sidecar. Its grades are systemic fire, point fire, faint, and non-trigger. `--battery`, which renders `Full battery report.`, reports all five with page evidence:

```text
Nôm Function Battery v0.2: active. Five function-level trigger tests running per specimen; grades reported at point fire or above. Test 3 margin scan runs when live.
```

The Compartmentalization Engine fires when a poem walls off a wound rather than resolving it. In a sidecar it adds a wall-structure note under Architecture. Its minimal runtime:

```text
Wound: [the injury, and the decay through it]
Walls: [which hold, which fall, in what direction]
Barrier zone: [the post-wound seal, and its fracture plane]
Hollow / re-wounding: [present or absent]
Mode: [Failed System / Intentional Glitch / Transparent Argument]
Reads or performs: [does the sealing reward attention]
```

A loaded full monty plugin enriches calibration under the active zones and announces itself when it changes the output:

```text
Full Monty State: present. Using [plugin name] for [specific enrichment].
```

### High-Risk Specimens

For source material that shouldn't be reproduced, the kernel supplies a redacted specimen card:

```markdown
### [Handle]

Source status: [public domain / copyrighted / unknown]
Content flag: [brief description]
Diagnostic function: [one sentence]

Specimen summary:
[Brief factual summary without high-risk surface reproduction.]

Located quote:
[Address, then the quote at Level 1, 2, or 3. Or Level 0, address only.]

Mechanism retained:
[The operation preserved by the card.]

Redaction note:
The core text withholds [material type]. The retained mechanism is [mechanism].
```

### Precedence

When instructions conflict, the kernel resolves them in this order:

1. Source fidelity.
2. Safety and copyright limits.
3. Your explicit command for the current task.
4. An active voice module inside its declared zone.
5. An active workshop mode inside its declared zone.
6. An active device extension inside its declared section.
7. An active full monty plugin, for base apparatus and calibration.
8. The kernel.
9. General assistant style, which has no authority inside a loaded module.

## Style Mode

VISE changes the cadence of a closing verdict and supplies none of its judgment. It rides a voice and names that voice, its spine, in the label. It fires on `VISE`, on the retired name Gonzo Mode, or on a request for a glitched-prose, overdrive, or drag verdict. `--vise` loads `4` and names the verdict voice as the spine; `--spine` names another:

```
$ python -m dr read --specimen poem.txt --voices PLUMB --vise
```

```text
VISE verdict, PLUMB spine.
```

The verdict is one sentence by default, with no internal periods. Semicolons and colons carry the pivots, parentheses carry nested asides, and the predicate piles up named specifics until closure arrives by exhaustion. Dashes are permitted inside the verdict as a local exception to the default register. The module's skeleton, a pattern rather than a template:

```text
VISE verdict, [spine] spine:

The poem, having promised [surface promise] and having driven that promise through [specific catalog], finally reveals that [diagnostic turn]; [additional clauses accumulate the pressure], until the reader is left with [pressure point], which is not relief but the bill coming due.

Due.
```

At most two voices ride one VISE verdict, and three never do; write adjacent verdicts instead. VISE doesn't fire by default. It stays off for a serious standard sidecar, a small or delicate poem, thin facts, or volatile material where voltage would turn witness into spectacle.

## Scan Mode

Scan Mode lives in Section K of `7-device-inventory-extended`. You name a source, a Category, and one or more devices. The apparatus finds a specimen carrying them, verifies each device in the text, and runs a sidecar at extended-inventory resolution:

```
$ python -m dr scan canon --category A --devices apostrophe
$ python -m dr scan canon --category A --devices apostrophe "pronoun shift"
$ python -m dr scan supplied --category B --devices caesura --corpus poems.txt
```

which render `Scan canon A for apostrophe`, `Scan canon A for apostrophe and pronoun shift`, and `Scan supplied B for caesura`. The list commands run in the compiler without a model:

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

$ python -m dr list devices --category D
$ python -m dr list devices --find apostrophe
```

`canon` names a canonical poem from the model's own knowledge, with author, title, and a standard reference so you can reach the text, and needs no specimen file. The output rates reconstruction strength as strong, weak, or asymmetric, and flags consensus smoothing when the sidecar is averaging existing readings. `supplied` scans a corpus you pass with `--corpus`, one or more files. Multiple devices are conjunctive by default; `--or` loosens it. The source is a required positional argument, and neither the apparatus nor the compiler substitutes one source for the other.

An empty scan is a result. If nothing in the named source carries the devices with reasonable confidence, the apparatus reports the empty scan and stops. It doesn't relax the criteria or fabricate a candidate; re-tuning is your call.

A supplied scan reads the whole corpus before it picks a piece, and when more than one piece carries the devices, the catch names the others so you can re-tune to them. Specimen integrity, deanonymization refusal, and the bias flag apply to what you supply, the last as selection bias in your choice of corpus. Section K reads `Scan feedback`, the trigger from before the kernel removed retrieval, as `Scan supplied`.

## Workshop

JIG is a side mode that grew out of the TARE voice module. Its calibration source is Kowit's workshop book, the same source behind TARE, and it rides TARE's register; without the TARE module it runs in a fallback register distilled from the same book. The kernel files it as a user-triggered mode: it treats a poem as a draft and doesn't replace the sidecar unless you ask for workshop treatment. The confinement catalog and the speaker dials both exist to serve it.

JIG fires on these requests:

```text
workshop this specimen
workshop mode
JIG this
give this the workshop treatment
jig as news report
```

`dr workshop --specimen draft.txt` renders the first; `--kind "news report"` renders the last. It runs only on a text you supply. Asked for a random poem, it says it has no retrieval and asks you to paste one; the compiler refuses to run without `--specimen`. The treatment opens with a specimen card, which the compiler fills from the file's header block and the flags `--author`, `--provenance`, `--copyright`, `--kind`, `--unit`, and `--found-by`, counting Length in the declared unit. A poem with no author named is the user's own draft under the user's copyright; found text with no author named is a third party's, status unknown:

```text
Author:      [the user / named third party / handle as given / anonymous]
Provenance:  [the user's own draft / posted for critique at X / published in Y / public domain]
Copyright:   [the user's / in copyright / public domain / unknown]
Kind:        [poem / play excerpt / screenplay / fiction prose / news report / cut-up / label / correspondence / other]
Unit:        [line / sentence / speech / paragraph / fragment]
Found by:    [the user / named third party / a named procedure], for found text
Length:      N units, with the unit named
```

Provenance routes the request: a draft gets the workshop, finished work gets the sidecar, and found text gets either at your call. Kind and Unit default to poem and line. Copyright sets the exposure ceiling. Your own draft is quoted as freely as the critique needs; a third party's in-copyright poem caps at Level 3. If you supply someone else's poem without provenance, JIG asks once.

The treatment has twelve sections: Opening Reading, Image Inventory, Sound and Cadence Scan, Line Break Analysis, Diction and Language Check, Form Examination, Voice and Moral Substrate, Confinement Bay, Engine Bay, Function Bay, Revision Routes, and Workshop Verdict. With the TARE module loaded, TARE speaks the verdict. Every treatment closes on the same question:

> What is the poem honest enough to say, and where is it still pretending to be a poem?

The three bays descend in scale. Confinement Bay works at condition scale, on what the poem is able to know. Engine Bay works at poem scale, on what drives it, and names the Defamiliarization and Compartmentalization Engines when the draft supports them. Function Bay works at passage scale, on what one passage performs, and ends with one experiment. Confinement Bay's extraction and breach scan are standard. Engine Bay, Function Bay, and every kind of trial are optional, and an omitted section is left as an honest gap rather than renumbered away.

Function Bay's contrast trial can be named on `contrast at: [device]`, which turns the contrast on one device from the inventory: the wrong-way trial overuses or misplaces it, and the cleaner trial places it where the passage's action needs it. It ships in the trial form with `Reached` and `Seam`, and it is the apparatus's device-level trial without being a third trial class. On a found text the sections run at the declared unit, and section 4 reads the break at that unit.

The Workshop Verdict names which parts of the draft played together and which were overdubbed, from the kernel's Live Room, and reads the draft to the end before it says so. Revision Routes can offer the retake: the poet closes the draft and writes the poem again from the top in one sitting, in their own voice, with the live parts in mind. The apparatus names the parts and never writes the take, and no trial stands in for one.

### Trial Commands

A trial is a contrast rewrite of part of the poem, and there are two kinds. Both are flags on `workshop`; neither has a verb of its own, and `read` takes neither.

| Trial | Changes | Flags | Reports in |
|---|---|---|---|
| Confinement | what the poem is able to know | `--rewrites`, `--rewrite-under`, `--ars-poetica` | Confinement Bay |
| Dial | how the poem's speaker talks | `--dial-trial`, `--rewrite-at` | Function Bay |

One command can ask for neither kind, either kind, or both:

```
# no trials: the treatment, with extraction and the breach scan
python -m dr workshop --run swan

# both kinds, with the model picking the confinements and the dial
python -m dr workshop --run swan --label both --all
```

`--run swan` finds the run that `read` made and uses the `specimen.txt` already in it. The first command writes to `workshop/`, beside `read/`, and the second to `workshop-both/`. If the poem has no run yet, add `--specimen draft.txt` to the first command.

To rewrite the whole poem under one trial, add `--rewrite-whole`; see Whole Rewrite.

Each flag works without the others. `--rewrite-under` doesn't need `--rewrites`, `--rewrite-at` doesn't need `--dial-trial`, and asking for one kind of trial doesn't ask for the other.

`--rewrite-under` is in the flag tables of both sections because its value can include a dial setting, as in `"fixed vantage + diction altitude: low"`. That is still a confinement trial. It runs once without the dial setting and once with it. A trial takes one overlay, so `--ars-poetica` and a dial setting can't share one.

### Confinement Bay

Confinement Bay runs extraction and a breach scan on every workshop. Extraction reports the draft's own confinement in the catalog's fields:

```text
Position:       what the draft cannot know from where it stands
Surface:        the repeating rules that show on the page
Fold:           how those two route the withheld thing to the reader
Active site:    the small place where the confinement does its work
Forbidden:      the defaults the draft has closed off
Knowledge test: what is unavailable to the speaker, not merely unsaid
Axis:           upward, sideways, inward, or outward
```

An empty knowledge test means the draft is running a form, which routes to Form Examination. The breach scan finds where the draft breaks its own confinement and says whether the break is the poem's one earned exception or a slack default. Rewrite trials run only on command:

| Flag | Request line |
|---|---|
| `--rewrites` | `confinement rewrites` |
| `--rewrite-under "found inscription"` | `rewrite under found inscription` |
| `--rewrite-under "withheld case + flat predicate"` | `rewrite under withheld case + flat predicate` |
| `--rewrite-under "axis: upward"` | `rewrite under axis: upward` |
| `--rewrite-under "imposed by: institution"` | `rewrite under imposed by: institution` |
| `--rewrite-under "handle: Snow Crust"` | `rewrite under handle: Snow Crust` |
| `--ars-poetica` | `+ ars poetica` |
| `--no-rewrites` | `no rewrites` |
| `dr extract` | `extract confinement`, with the catalog-extraction set loaded |

Look up a confinement first. The `name` column is what `--rewrite-under` takes, and these print without a model:

```
python -m dr list confinements
python -m dr list confinements --class primitive
python -m dr list confinements --axis upward
python -m dr list confinements --handle "Snow Crust"
python -m dr list confinements --imposed-by institution
```

Then ask for the trials. Each command here is complete, and each has its own label, so all of them can sit in one run:

```
# the model picks the confinements
python -m dr workshop --run swan --label rewrites --rewrites

# one trial, under the confinement you name
python -m dr workshop --run swan --label inscription --rewrite-under "found inscription"

# one trial, under two confinements at once
python -m dr workshop --run swan --label case-predicate --rewrite-under "withheld case + flat predicate"

# two trials, one confinement each
python -m dr workshop --run swan --label two --rewrite-under "found inscription" --rewrite-under "withheld case"

# the model picks from the confinements on one axis, or from one poem's
python -m dr workshop --run swan --label upward --rewrite-under "axis: upward"
python -m dr workshop --run swan --label snow-crust --rewrite-under "handle: Snow Crust"

# a named confinement with the ars poetica overlay
python -m dr workshop --run swan --label ars --rewrite-under "found inscription" --ars-poetica
```

A confinement trial with a dial setting laid over it is under Dial Commands.

Each trial ships in this form:

```text
Trial:    [confinement name, or names, plus any overlay]
Span:     [what was rewritten]
[the rewrite]
Reached:  [what this trial got to that the draft's own confinement made unreachable]
Seam:     [where it failed, named]
```

Trial rules:

- Two trials by default and three at most.
- Three primitives per trial at most, one refusal primitive at most, and one overlay at most. A dial setting counts as the overlay.
- Past about twelve lines, a trial rewrites a declared span rather than the whole poem. `--rewrite-whole` lifts this limit.
- Selection runs against the draft's axis when nothing is named.
- The workshop abstains rather than force a trial whose stake warns against the draft.

Under the trial firewall, a trial is a contrast trial and never the poet's next draft. It enters Revision Routes only when the draft's own material supports the move, and the route is stated from the draft.

### Whole Rewrite

`--rewrite-whole` holds one trial through the whole poem. The treatment comes first and ends with a plan: the trial, the sections, and what every section has to keep. Then the model writes section 1 and stops.

```
# the model picks one confinement
python -m dr workshop --run swan --label whole --rewrite-whole

# the confinement you name
python -m dr workshop --run swan --label whole-inscription --rewrite-whole --rewrite-under "found inscription"

# one dial setting, held all the way through
python -m dr workshop --run swan --label whole-plain --rewrite-whole --rewrite-at "diction altitude:low"

# the same, without telling the model whose poem it is
python -m dr workshop --run swan --label whole-blind --rewrite-whole --blind
```

After each section, reply in the chat with one of these:

| Reply | Result |
|---|---|
| `next` | the following section |
| `redo`, with a note if you like | the same section again |
| `redo section 2` | a section already written, again; the model names any later ones that depended on it |
| `finish` | the remaining sections without stopping, then assembled |
| `assemble` | everything so far as one piece, then a check of the joins and of any section that drifted from the trial |

Sections follow the poem's own divisions, at about twelve lines or fewer each. Each one ships with a `Carried` line, for what later sections now depend on, and a `Seam` line, for where it strained.

In a `redo` note, name the section and the object or action to change. This one, from the phoning run, moved a sign from a closed picture house to the speaker's kitchen phone:

```text
redo section 1, and put the inscription on something that belongs to the phone, such as a do-not-call notice, instead of the picture house
```

The irony came from the new object: the card above a silent phone reads NO INCOMING CALLS. Asked for more irony in general terms, the chat drifted into prose and couldn't be used again. Decide what in the poem would produce the effect, and ask for that.

- Start with `redo`. A message without one of the replies above may be answered as ordinary chat.
- Change one thing in each note, and name any line you want kept.
- Read the plan's `Hold` line first. In the same run, the one for petition only ruled out irony, so a note asking for it would work against the trial.
- Save a version you like before you redo it. A bad version stays in the chat and can pull the next one toward it. If the chat app lets you edit an earlier message, go back to the last good point and send a new note from there.

It takes one trial, so it is refused with `--all` or with two trial flags. To hold two confinements at once, join them: `--rewrite-under "withheld case + flat predicate"`. The `host form` dial isn't available, because a whole poem recast in a borrowed form is an engine swap.

No dial is turned unless you name one. `--no-dial-trials` also says so in the request. To keep the speaker's way of talking from drifting, add the `--ask` shown under Free-Text Requests.

A whole rewrite is still a trial. The trial firewall applies to it, and it isn't offered as the poem's next draft. For a poem in copyright, save the assembled rewrite by itself and check how much of the original it kept; the limit is a quarter of the words and no two consecutive lines:

```
python -m dr verify runs/2026-11-29-swan/workshop-whole/rewrite.md --run swan
```

### Stand-downs

JIG stands down for any specimen whose author calibrates its own material, which currently means Kowit's poems. You can take a standard sidecar under a voice that doesn't collide:

```text
Jurisdiction: JIG stands down for this specimen.
```

A specimen by either author of the book that calibrates `13` stops only the dial operations. The rest of the treatment runs:

```text
Jurisdiction: dial trials stand down for this specimen.
```

Where both apply, JIG stands down.

## Speaker Dials

`13-speaker-dials` gives the workshop a second kind of trial. A dial is a setting of how the speaker talks, such as diction altitude or idiom density, and every poem sits at some setting on every dial. Turning a dial changes how the poem says what it knows and leaves what it knows in place. A dial therefore fails the knowledge test by construction, and the catalog admits dial settings as overlays rather than as entries.

A dial trial is a probe. It turns one setting to find what the draft holds that the current setting keeps off the page: a fact, a cost, a body, a relation, a feeling. A trial that only changes how a span sounds has reached nothing and reports it. This is the operator's ruling at the dial file's v0.2.

### Dial Set

| Dial | Status | Settings | Checks |
|---|---|---|---|
| sd-01 diction altitude | established | low, middle, high; high is ornamental or clinical | laundering, gating |
| sd-02 assertion position | established | none, opening line, middle, near the close, last line | open-or-corner, gating |
| sd-03 phatic density | established | bare, sparse, conversational, padded | laundering |
| sd-04 idiom density | established | none, flavored, steady, saturated, each with a named lingo source | laundering, gating, appropriation |
| sd-05 visible revision | provisional | finished, qualified, revising | none |
| sd-06 tempo | provisional | fast, measured, slow | none |
| sd-07 certainty | provisional | assured, hedged, unsure | none |
| sd-08 speaker count | provisional | one, quoted, several, self-quoted | appropriation |
| sd-09 host form | provisional | a borrowed public form, or none, plus a power direction | gating, appropriation |

A setting is named by the located words that fix it and is never scored. The provisional dials have ranges the apparatus supplied, and each trial's seam reports whether the range held on the draft; promotion is the operator's call. Five dimensions already named in the device inventory don't run as dials: address, self-disclosure, noun habitat, dual diction, and occasion mismatch.

### Dial Commands

| Flag | Request line | Effect |
|---|---|---|
| `--dial-trial` | `dial trial` | reasoning path selects the dial and setting |
| `--dial-trial "idiom density"` | `dial trial: idiom density` | named dial; setting selected against the draft |
| `--rewrite-at "diction altitude:high"` | `rewrite at diction altitude: high` | named dial and setting |
| `--rewrite-under "fixed vantage + diction altitude: low"` | `rewrite under fixed vantage + diction altitude: low` | dial overlay on a confinement trial, run as a pair |
| `--no-dial-trials` | `no dial trials` | suppress dial trials and overlays for the session |
| `dr list dials` | | index from the dial file, without a model |

Any dial flag loads `13`, and so does a dial setting inside `--rewrite-under`. `--no-dial-trials` leaves it out.

These are also flags on `workshop`. The Dial Set table has the names and settings, and `python -m dr list dials` prints the names. A dial belongs to the poem's speaker and has nothing to do with `--voices`, which picks among ASSAY, PLUMB, and the other commentators.

```
# the model picks the dial and the setting
python -m dr workshop --run swan --label dial --dial-trial

# you name the dial, and the model picks the setting
python -m dr workshop --run swan --label idiom --dial-trial "idiom density"

# you name the dial and the setting
python -m dr workshop --run swan --label diction-high --rewrite-at "diction altitude:high"

# one confinement, tried without the dial setting and then with it
python -m dr workshop --run swan --label vantage-low --rewrite-under "fixed vantage + diction altitude: low"

# a confinement trial and a separate dial trial
python -m dr workshop --run swan --label inscription-slow --rewrite-under "found inscription" --rewrite-at "tempo:slow"
```

Dial trials run only on command. In Function Bay a dial trial is the contrast trial: the wrong-way trial turns the dial one way and the cleaner trial the other. In Confinement Bay a dial overlay runs as a pair, the same confinement trial without the setting and then with it. In Engine Bay, Tuning Before Swap may ask which dial setting works against the current engine; a dial tunes an engine and never proposes one. Function Bay's closing experiment may come from the dial file unasked.

### Dial Trial Form

```text
Dial:     [name], from [draft's setting] to [trial setting]
Span:     [address]
[the rewrite]
Reached:  [what real thing surfaced, and the draft line where it was latent]
Seam:     [where it failed, named]
```

A trial that surfaced nothing reports it and ships only as that report:

```text
Reached:  nothing, setting only
```

The thing surfaced has to be in the draft already; a trial that invents a fact or a feeling has written a different poem. In an overlay pair, trial 2's seam reports what changed at the fold, and names carrier denaturation when the confinement's position and surface survive the change of setting and its fold doesn't. The pair counts as Confinement Bay's two default trials, and the dial setting uses the one overlay slot, so `+ ars poetica` and a dial setting never share a trial.

### Dial Rules and Checks

- Turn one dial one step per trial.
- Hold what the entry's `Holds fixed` field names, and hold or report any coupled dial.
- Run one dial trial pair per Function Bay target passage and one overlay pair per treatment.
- Leave trial text at the trial's setting. An upward sd-03 trial contains the asides and filler the default register bans; they stay in the trial and out of the commentary.

When nothing is named, selection looks first for cover, a setting that protects something, such as a high span over a death or idiom hurrying past a fact. The apparatus points to the line where the cover sits or doesn't claim it. Otherwise it selects against the draft's setting, and abstains with the page test alone when every candidate fails its checks.

Each check is a prompt answered before the trial ships:

| Check | Prompt | Mandatory on |
|---|---|---|
| Laundering | Does the trial setting make the draft's cost easier to accept than the draft made it? | Upward sd-03; every sd-04; sd-01 moving bodily or ethical material toward high |
| Gating | Does the trial setting sort readers into those it rewards and those it shuts out? | sd-01 toward high; every sd-04; sd-02 moving the assertion early; sd-09 voicing the form's power |
| Open or corner | Does this general sentence open the details around it, or corner them? | Every sd-02 |
| Appropriation | Whose talk is the trial borrowing, and does it belong to the draft's world? | sd-04 changing lingo source; every sd-08 and sd-09 |

A trial that launders or fails appropriation doesn't ship as a success. sd-07 is the one dial that can cross into a confinement. Before turning it, the apparatus asks whether the speaker is unsure how to say something or unsure what happened. The second is a knowledge limit, and the trial goes to Confinement Bay.

The dial file also converts fourteen of its source's drills into eleven experiments, operations the poet runs on the poet's own draft. ex-04, on sd-02:

> Find the one general sentence the poem's details answer to. Make three copies of the poem with it first, in the middle, and last, changing only the lines on either side of it.

### Dial Calibration

The calibration source is Tony Hoagland with Kay Cosgrove, *The Art of Voice: Poetic Principles and Practice*, in copyright and held at Level 0. Its chapter terms are Tier B coinages and never reach output. The source was never put to the voice test, and the dial file occupies no voice slot.

The dial file's source and the workshop's part at four points. The operator ruled on the three that were open, each for the workshop's position: a speaker is worth hearing for the depth of attention behind the lines; plain speech exposes cost rather than dressing it; the reader stays a peer. The fourth, abstraction, was already settled by the kernel's open-or-corner test.

## Confinement Inventory

A confinement is a pattern of absence that makes something unknowable from where the poem stands. A constraint is elected, and reading election would mean reading intention, so the catalog records only what the page enforces. Every entry must pass the knowledge test: something is unavailable to the speaker, not merely unsaid. A poem that fails the test is running a form, and it routes to Form Examination.

Each entry works on three levels:

- Position: what the writer can't know from where the poem puts him.
- Surface: the repeating rules that show on the page.
- Fold: what the two force the material into once both are running and something still has to be said.

Position and surface transfer to new material. The fold usually doesn't, because it was held in shape by what the confinement cost the original. That failure is denaturation, and the `stake` field exists to warn about it before a trial runs.

The entry schema:

```text
id:               cf-[handle initials]-[NN]
name:             lowercase words, never capitals
handle:           the specimen handle
rights ceiling:   exposure level available, and the level held here
axis:             upward / sideways / inward / outward
imposed by:       the agency that sets the limit
position:         [primary]
surface:          [secondary]
fold:             [tertiary]
active site:      [where the work happens]
forbidden:        [the blocked defaults]
knowledge test:   [what becomes unknowable]
stake:            [the cost the page shows, at P0; any cost to the poet, graded; what does not transfer]
assembly:         [combines with / cancels with]
engines admitted: [which whole-poem drives this enclosure will run]
device cluster:   [Extended Device Inventory categories]
stand-down:       [none, or the flag]
```

The four axes:

| Axis | Meaning |
|---|---|
| upward | Withheld from a power that can punish the speaker |
| sideways | Withheld behind decorum, in front of people who supply the missing term |
| inward | Withheld from the poem itself, which won't say what it knows |
| outward | Withheld by no one; the limit lies past what the speaker's position can reach, such as sleep, death, the future, or the sea |

The catalog's sections:

- A: composites, one per specimen, not combinable.
- B: primitives, two to four per specimen, combinable.
- C: overlays. The catalog holds one, accidental ars poetica, which fires only on explicit `+ ars poetica`. Speaker dial settings are overlays under the same definition and cap, and live in `13`.
- D: combination tables. These hold the refusal ceiling, the overlay cap, the cancellation rules, the cancellations and live pairs, and the recurrence notes. From v0.17 assembly is exhaustive, so a pair that no rule and no row names combines.
- E: the selection rule.
- F: rights and stand-down rules.
- G: the Candidate Log of extracted, held, rejected, and deferred items.
- H: failure modes.
- Provenance: a table per batch.

`dr list confinements` draws on the catalog's two index tables, with `--axis`, `--class`, `--handle`, and `--imposed-by` as filters. These rows are the primitives extracted from the Frost poem in the reading example above:

```text
| id       | name               | handle        | axis    | imposed by                                       | operation                                                   |
|----------|--------------------|---------------|---------|--------------------------------------------------|-------------------------------------------------------------|
| cf-ap-02 | absent arbiter     | Apple-Picking | outward | the absence of the one witness who could answer  | Name who could settle the question; do not answer for them  |
| cf-ap-03 | residual labor     | Apple-Picking | outward | a body that keeps the work after it stops        | The finished work returns as sensation and is read forward  |
| cf-ap-04 | unclassified state | Apple-Picking | outward | a state whose kind cannot be known from inside it | Two kinds of one state held level; neither chosen           |
```

cf-ap-04 is the catalog's most-rediscovered primitive; see Confinement Recurrence.

Contents at v0.16, unchanged since v0.12:

| Source | Specimens | Notes |
|---|---|---|
| Seeds: Wyatt, a New England broadside, Santos | 3 | Whoso List, Snow Crust, Small Branch |
| Rodman, One Hundred American Poems (1948), optical character recognition corpus | 11 | Attribution repaired by script |
| Stand Up Poetry: An Expanded Anthology (2002), optical character recognition corpus | 10 | Lineation damaged; Kowit and two reprinted poems excluded |
| In Fortune's Twilight (1900), JavaScript Object Notation lines | 10 | Author unidentified |
| Santos, McGrath, Vuong, three recent books | 5 | None from McGrath |
| Beckett, seventeen poems of the 1930s and 1940s | 9 | Grammar as the carrier |
| Hồ Xuân Hương in John Balaban's translation | 9 | The device inventory's calibration case for the Nôm opt-in |

That comes to 57 composites and 137 primitives. By axis the split is thirteen upward, seventeen sideways, twelve inward, and fifteen outward. Entries hold at Level 0 throughout, and none carries its source's wording.

v0.13 extracted nothing. It admitted dial settings as a second class of overlay and deferred a `carrier` field, because back-filling 194 entries needs every specimen's text on the page. v0.14 extracted nothing either, and deferred admission of non-verse specimens; see Outstanding. v0.15 added the prior-entry clause and the Prufrock convergence notes. v0.16 recorded Jackfruit as a recurrence of cf-rs-02 and cf-ob-03 rather than extracting it.

## Adding Entries

Each batch in the catalog followed this procedure:

1. Examine the corpus before extracting. Check attribution, record boundaries, lineation, excerpts, rights, and edition.
2. Repair attribution by script when it's broken. The script edits headers only and asserts on each line it expects, so in-copyright text never passes back through the model.
3. Check collisions. Exclude a poem whose author calibrates a voice or a mode.
4. Exclude a poem reprinted inside a calibration corpus with the source's commentary, including the dial file's.
5. Read candidates in full and apply the knowledge test. Take whole poems only; an excerpt's limit is the anthologist's cut.
6. Select up to the batch ceiling, breaking ties by the thinnest axis.
7. Write one composite and two to four primitives per specimen.
8. Write each stake field with the page's cost first at P0, then any biographical cost graded on the P0 to P5 ladder.
9. Check assembly against every existing primitive: the Section D rules first, then each entry's Forbidden field.
10. Record cancellations, live pairs, and recurrences in Section D.
11. Update the index tables, the Candidate Log, the Provenance table, and the revision note.
12. Register the new catalog version in the boot's Module Registry, with a version note.

Step 3 exists because entries from a colliding author would stand down in JIG, the catalog's only consumer. A poem by the dial file's source can enter, but its entries stand down for dial overlays.

Ids follow three rules. Take handle initials. If those collide, take the first two letters of the handle's first word. Numbered titles in a series take the title's first letter plus a letter for the number, so Enueg I is `cf-ea`.

## Confinement Recurrence

Counts come from `12-confinement-inventory` v0.12, and v0.13 changed no entries, so they hold: 57 specimens, 137 primitives, and 35 recorded recurrence links. The three seed specimens had nothing earlier to recur against, so rates use the other 54. Dates are approximate years of composition or first publication, most of them from memory (P4, the apparatus's own inference).

### Overall Rates

| Measure | Count | Share |
|---|---|---|
| Specimens that run at least one primitive from another specimen | 29 of 54 | 54% |
| Specimens that run another poet's primitive | 28 of 54 | 52% |
| Specimens with no recorded recurrence | 25 of 54 | 46% |
| Primitives found again in a second specimen | 27 of 137 | 20% |
| Primitives found again in two or more other specimens | 7 of 137 | 5% |
| New primitives per recorded recurrence | 137 to 35 | about 4 to 1 |

### By Period

| Period | Specimens | Run an earlier primitive | Rate |
|---|---|---|---|
| 17th century (Taylor) | 1 | 0 | 0% |
| Around 1800 (Hồ Xuân Hương, Vietnam) | 9 | 5 | 56% |
| 1850 to 1899 (Longfellow, Dickinson) | 3 | 1 | 33% |
| Turn of the century, 1900 to 1920 | 14 | 9 | 64% |
| Interwar, 1921 to 1945 | 12 | 5 | 42% |
| Post-war to 2002 (stand-up) | 10 | 4 | 40% |
| 2003 to 2019 (Santos) | 2 | 2 | 2 of 2 |
| Post-pandemic, 2020 on (Vuong) | 3 | 3 | 3 of 3 |

The rate also rises with the size of the catalog at the time a batch was extracted, which makes period differences weak evidence:

| Primitives on file when extracted | Specimens | Rate |
|---|---|---|
| 10 to 40 | 11 | 27% |
| 43 to 78 | 20 | 55% |
| 88 to 119 | 23 | 65% |

### By Region

| Region | Specimens | Rate |
|---|---|---|
| United States | 36 | 53% |
| Ireland and France (Beckett) | 9 | 56% |
| Vietnam (Hồ Xuân Hương, in translation) | 9 | 56% |

12 of the 33 cross-author links cross a region, which is 36%. Specimens from outside the United States are 33% of the catalog. By this measure, region doesn't predict recurrence.

### Time Spans

The median gap between a primitive's source and the specimen that runs it is 68 years.

| Gap | Links | Share |
|---|---|---|
| 25 years or less | 8 of 33 | 24% |
| 26 to 100 years | 15 of 33 | 45% |
| More than 100 years | 10 of 33 | 30% |

The longest gap is 487 years. Wyatt's found inscription from the 1530s reappears, scaled up to a whole poem, in Vuong's "Amazon History" (2022).

### Direction

23 of the 33 cross-author links run forward: the catalogued source is older than the poem that runs it. The other 10, 30%, run backward. Hồ Xuân Hương, writing in Nôm around 1800, runs four operations the catalog first drew from Frost, Beckett, and Trethewey. Those four can't be influence. For the forward links the catalog holds no evidence either way and makes no claim of influence.

### Most-Rediscovered Primitives

| Primitive | First found in | Found again in |
|---|---|---|
| cf-ap-04 unclassified state | Frost, 1914 | Dunn (c. 1989), "Path of Dreams" (1900), "Girl without a Sex" (c. 1800) |
| cf-mt-03 instrument limit | Crane, 1926 | Lux (1990s), Beckett (1935) |
| cf-mt-04 sole custodian | Crane, 1926 | Dobyns (1987), Beckett (1935) |
| cf-mc-03 posthumous verdict | Robinson, 1920 | two poems in the 1900 book |
| cf-sc-05 unknowing register | the broadside, c. 1786 | Longfellow (1854), Vuong (2022) |
| cf-hi-02 photographer outside the frame | Trethewey, 2000 | Vuong (2022, inverted), Hồ Xuân Hương (c. 1800) |
| cf-wl-02 found inscription | Wyatt, 1530s | Eliot (1915), Vuong (2022) |

Unclassified state also appears as the same operation, recorded as a cancellation rather than a run, in three more specimens: Norway, Philomela, and Proud Name. Counting those, one operation, two readings held level with neither chosen, spans seven specimens from around 1800 to around 1990.

Frost's "After Apple-Picking" and Crane's "At Melville's Tomb" together supply 10 of the 35 links, 29%.

### By Axis

| Axis | Share of recurrence links | Share of composites |
|---|---|---|
| outward | 34% | 26% |
| sideways | 29% | 30% |
| upward | 26% | 23% |
| inward | 11% | 21% |

### Author Signatures

Some operations recur within one poet's work rather than across poets:

- Santos: the flat predicate in "Where Once a Small Branch Fell" and "Out of the World There Passed a Soul".
- Hồ Xuân Hương: the speakable figure in "River Snail", "Three-Mountain Pass", and five held variants.
- Beckett: the truncated formula in "Enueg II" and "Sanies II".
- The 1900 poet: the wish to have died in another's place, and the parenthetical leak, each twice.
- Vuong: the title as the only frame in "Old Glory" and "Amazon History".

### Findings

Recurrence is common at the level of the poem and rare at the level of the operation. About half the specimens run at least one operation first found in another poet's poem. Yet four operations in five have turned up only once, and every recurring poem still adds two or three of its own. The typical poem takes one move from a common stock and invents the rest.

What recurs is concentrated. Seven primitives account for 15 of the 35 links. Most repeated operations are outward: limits nobody imposes, such as sleep, death, the reach of an instrument, or an answer held by someone or something absent. Inward operations, where a poem refuses what it knows, supply 11% of links against 21% of composites. Blindnesses look like common property. Refusals look like the poet's own.

The operations cross centuries, and the carriers stay with their period. By corpus:

- form in the 1948 anthology
- convention in the 1900 book
- grammar in Beckett
- comedy in stand-up
- documents in Vuong
- double entendre in Hồ Xuân Hương

The catalog has no field for the carrier. Speaker dials set properties of it, and the dial overlay pair tests whether a confinement's fold survives a change of carrier.

Where the catalog can test it, recurrence looks like rediscovery rather than transmission. Backward links are 30% of the total, and cross-region links run at about the rate the catalog's regional mix predicts.

### Caveats

- Recurrences are recorded when noticed, so every count here is a floor.
- Specimens were chosen by the knowledge test with axis tiebreaks, not sampled at random.
- The post-pandemic and 2003 to 2019 rows rest on three and two poems from single books.
- Post-war here means the stand-up anthology only.
- The United States supplies two thirds of the catalog.
- Hồ Xuân Hương is read through one translator.

## Regression

`regression/` holds fourteen cases on seven public-domain poems, each a condition the compiler resolves: a request block, an `expect` block pinning which stems must and must not load, and a specimen with its sha256 pinned. Every voice and both modes are loaded by at least one case; R11 reads The Raven against Poe's own account of composing it, which is the DATUM case. `dr regress` compiles a case into one reader prompt. Suite v0.7 removed the independent evaluator and the LLM adjudicator, so the operator reads the artifact; the control documents are reference for that reading and are no longer compiled into anything:

```
$ python -m dr regress --cases R10-D --out run-R10-D
```

R10-A to D withhold one file each from a common base and test graceful degradation; R9 is a canon scan with no poem text supplied. The cases, the conditions, and the handoff between roles are in `regression/README.md`.

## Output Policy

Three zones:

- Generated readings carry designations only.
- Apparatus-internal prose, such as headers, registries, loader notes, and this file, may name sources.
- Operator questions get plain answers. The compiler's `list` output is in this zone: `dr list voices` shows designations and the conditions each fires on, and `dr list plugins` shows handles, which carry specimen authors and are protected rather than masked.

Specimen attribution is never masked. Extensions take no designation; a dial trial ships inside the JIG treatment under JIG.

A name swap isn't anonymization. The designation layer defines five leak tiers:

- Tier A: the name.
- Tier B: coined phrases.
- Tier C: biographical anchors.
- Tier D: ally and target clusters, which stay.
- Tier E: field-standard terms, which stay.

Both audits run so far found their real leak at Tier B.

Source exposure uses the lowest level that preserves the mechanism:

| Level | Content |
|---|---|
| 0 | Address only: say where and what, quote nothing |
| 1 | A phrase |
| 2 | A line, or one sentence of a prose poem |
| 3 | A passage, only when the mechanism spans a junction |
| 4 | Full text: short, public domain, and necessary |

Quotes at Levels 1 to 3 are located quotes: minimal, verbatim, with an address, and never stitched by ellipsis. A finished reading must also pass the reassembly test, meaning its quotes read in sequence can't reconstruct the poem. The default ceiling for in-copyright work is under a quarter of the poem.

Claims are graded on the provenance ladder:

- P0: on the page.
- P1: documented.
- P2: attributed on the record.
- P3: attributed with proximity stated.
- P4: the apparatus's own inference.
- P5: absence recorded.

Grade every claim above P0, or the ungraded ones read as P0.

The default register is plain procedural English. It uses no em dashes and no decorative vocabulary, and it states findings as sentences rather than announcing them. Trial text is outside the register: the lines of a rewrite trial, a dial trial, or a contrast trial are written at the draft's setting or the trial's, and only the commentary around them is held to the register.

## Outstanding

These items come from the boot's Outstanding list, the catalog, the workshop, the registry, and a check of this bundle against the boot.

It is a record of what is known to be unfinished, not a queue. Nothing here blocks a reading, and an item can sit for a year without costing anything. The list exists so that a gap found once is not rediscovered, and so that a reading that trips over one can tell an apparatus defect from its own.

Audits:

1. Tier B and Tier C are unaudited across all five voice modules.
2. Confinement trials are unaudited against Tier B. A trial that reproduces a catalog source's sentences would leak in the Bay's most-shipped position.
3. Dial trials are unaudited against Tier B on the same terms.
4. The Small Branch seed primitives can be audited line by line against the poem in Square Inch Hours. The catalog's v0.10 checked only the seed composite's surface claims and one stake claim.

Consistency work:

5. The ASSAY, TARE, and RETICLE modules still carry source names in labels, zone names, and gate lines. The designation layer supersedes them at runtime.
6. The workshop's Register Lock exempts only Engine Bay and Function Bay from translation, while its Device Resolution Map calls Confinement Bay a device-name zone. The working resolution, plain workshop speech with device names where precise, isn't written into `3a-workshop`.
7. Closed at `7` 0.5. Section K is rewritten for a supplied corpus, and the venue list, fetch budget, and the rest of the retrieval procedure are gone with the guard. See Scan Mode.
8. Closed at `9` 0.7. The header says seven tools, and the manifest's procedures list all seven.

Policy gaps:

9. Closed at `0c` 0.7 and catalog 0.15. The catalog's Section F now governs reprinted specimens in both directions, with a prior-entry clause for specimens already extracted, and `0c` points to it. See the boot's Closed list.
10. Entries drawn from a calibration source's own poems have no consumer. Kowit's "Hell" and "I Attend a Poetry Reading" are on the page in the stand-up corpus and remain unextracted.
11. Closed at `0b` 0.7 by operator ruling: there are other things to read besides poems. A voice candidate's corpus may be readings of any text, and whether the method reaches poems is clause 2's question alone.

Catalog and dials:

12. Closed at `12` 0.17. Assembly ran across all 137 primitives: of 9,316 pairs, 1,615 cancel and 7,701 combine. Section D states the rules that name most cancellations, records the other 132 in rows, and adds 20 live pairs. A pair Section D does not name combines.
13. Five of the nine speaker dials are provisional. Promotion waits on trials across more than one draft and an operator call.
14. A `carrier` field for the catalog is deferred until every specimen's text is on the page. Until then dial overlay pairs report carrier change at the seam.
15. The 1900 collection's author is unidentified. Odette Tyler is a P4 lead from internal evidence. Held candidates wait in the Candidate Log, among them Beckett's "Serena III" and Machan's "Hazel Tells LaVerne".

Inventory:

16. The boot's registry disagrees with this bundle. See Registry Gaps.

Found text:

17. Admission of non-verse specimens to the confinement catalog is deferred at v0.14. Confinement Bay extracts from a found text at runtime; the catalog does not take the entries, because its recurrence findings measure whole poems. A second corpus, a `kind` field, or continued exclusion is the operator's call.
18. Three found-text devices entered `7` at v0.3: stage direction, dateline, attribution formula. Noticed and not added: the speaker cue, the byline, the caption.
19. The kernel's unit address forms (`Sp`, `SD`, `P`, `Hd`, `Dl`, `By`, `Frag`) are unaudited against the reassembly test, and the ceiling on a long prose specimen has not been set.

Extraction 14:

20. The tools of `14` are unexercised on a live specimen. The first readings to load it should say, per tool, whether it changed the reading or relabelled a finding.
21. The Prufrock entries, cf-pr-01 to cf-pr-05, are frozen against revision in any session where `14` is loaded, under the catalog's prior-entry clause. Not a defect; a standing condition to know about before editing them.
22. The activation notices of `8` and `9` name their sources in output, against the rule `0c` states for extensions and that `14` follows. Operator's call whether to bring them under it.

Compiler:

23. The compiled prompt's opening notice, that the load step was performed and the files below are the complete set, is untested in a live run. The first run of R1 and of R10-D is the test of whether the Reader reports its load state from the LOAD SET or from habit.
24. R9 as a text canon scan is unexercised. Its first run tests whether the model marks reconstructed quotations as reconstructed when nothing in the prompt supplies a text.
25. `dr/framework-registry.json` mirrors the boot by hand. `dr lint` reports drift against the boot's tables and the disk, and the mirror is a second place to edit when a module, dependency, or task changes. Item 16 is the same gap seen from the boot's side.
26. The regression base for R10 loads two voices and `11`; the suite's test cards were written against a condition that loaded every file. Whether the narrower base changes any card's reading of graceful degradation is open until the first run.

Live Room:

27. The Live Room in `0a` 0.3.20 was run by hand on *Hell* in `proposals/2026-12-13-live-room.md`. Three blind quick reads of Beckett's "Yoke of Liberty", run `2026-12-13-beckett-yoke`, filled the take. The first, before the nearest-candidate rule, found six answering pairs at their addresses and no overdubs, and said what to listen for on the next pass. The second, under the rule, found four live parts and one overdub, "sensitive" at L6 w2 on the swap sign, named the nearest leader candidate and passed it, and declined to credit a reading that formed only on a pass back from L13 to L1. The third, under the required listening line, found three live parts and no overdubs, named the nearest candidate for each sign, and ended "listen at L3/4 for the threat standing alone and the adjective that cuts it down." The swap test on "sensitive" went both ways: the second run failed it and the third passed it as answered by the pride at L7. One run per condition cannot separate the kernel changes from run-to-run variance. The boot carries this item without specimens or results, since it loads into every reading. Still untested: an overdub found by a reading, a stand-down, and a voice-bound verdict against the take field. The next test is a sidecar with a voice verdict on a specimen with overdubs. The six existing full-monty plugins record Final Classification without a take and are not backfilled.


Blind readings and whole rewrites:

28. Blind Reading in `0a` 0.3.21 has had two quick reads of "Plan B", run by a Claude model. With the title it reported `certain, from the title and the manner`; without it, `certain, from S3L1 and the manner`. Neither reply named the poet or the book or leaned on reputation. The line is the model's own report, which nothing here can check. Untested: a poem the model doesn't know, a full reading, a workshop, and another model. One run per condition can't show what the title added.
29. The Whole Rewrite in `3a` 0.7.5 is unexercised. Untested: whether a model stops after one section, whether a confinement holds past the third, and whether twelve lines is the right section size.

### Closed

Closed at boot v0.24 at the operator's request, items 7, 8, and 12 above:

- Item 7, Section K's retrieval procedure. `7-device-inventory-extended` 0.5 rewrites Section K for a supplied corpus and removes the procedure with its guard.
- Item 8, the Casanova tool count. `9-casanova-extraction` 0.7 gives seven tools in its header and its manifest.
- Item 12, partial catalog assembly. `12-confinement-inventory` 0.17 checks every pair of its 137 primitives, and Section D names each cancellation.

Closed at boot v0.13 by operator ruling:

- The doctrinal seams between the dial file's source and the workshop's. The workshop's position governs. See Dial Calibration.
- The section 7 heading. Voice and Moral Substrate keeps its name, as does Device Inventory Lite's Voice Devices bin, because the kernel's `voice` homograph entry covers both.

The axis item still sits in the boot's Outstanding list and needs no action. At v0.13 no axis is thin enough to direct the next pass.

Closed by this bundle: every pending edit the earlier README listed is applied in the files on disk, the device inventory carries a version line, and `4-gonzo-mode` is supplied.

## Maintenance Conventions

Every module carries a version line and dated revision notes. A revision note says what changed and why. Earlier notes aren't rewritten, because a rewritten log isn't a log. The version line is part of the release: kernel 0.3.12 shipped under a 0.3.12 file name with a 0.3.11 version line, and nothing caught it until an audit.

A new file takes an identifier only after a check against the boot's registry and the files on disk. The DATUM module once shipped as `4`, which the style mode already held, because its registry row was checked for state and not for a free identifier. A new file also takes a row in `dr/framework-registry.json`, with its load step, hard dependencies, and floors; `dr lint` warns about a file on disk the registry doesn't know, and `python -m unittest discover -s tests` pins the catalog counts (192 devices, 194 confinements, 9 dials, 21 directives), so a change to a catalog's shape shows up as a failing count rather than a silent miss.

Scars are recorded rather than repaired. Two unrelated voice modules share the `3` prefix and keep it, because renumbering a loaded module costs more than the confusion it removes. The boot records the shared prefix and the DATUM move so nobody has to reconstruct either.

Edits arrive as exact replacements that a script checks before applying, or as companion files that list the replacement text. Nothing that edits a file holding in-copyright text re-emits that text through the model.

Abstention is a completed result. A voice that holds silent, an empty device bin, a stand-down, a held candidate, a dial trial that reports `Reached: nothing, setting only`, and a batch that stops below its ceiling have all finished their work.

## History

`0d-apparatus-provenance` records how the apparatus came to its shape over about fifteen months. The file traces six phases:

1. A private, source-heavy boot.
2. The separation of procedure from source.
3. Pluralization into voices and modes.
4. The apparatus turning on its own prose.
5. The hygiene phase that produced the designation layer.
6. Confinement.

It also defines the fold, lists the pair that recurs across the apparatus, and closes on taste, the part of judgment no gate catches.

`0d` predates the dial file. The dial work is recorded in the revision notes of `13-speaker-dials` 0.1 and 0.2, `3a-workshop` 0.6.0 and 0.6.1, the kernel at 0.3.16, `0c` and `0b` at 0.5, the catalog at 0.13, the device inventory at 0.2, and the boot at 0.12 and 0.13.

## Glossary

Active site. The small place in a poem where a confinement does its work, or where a dial setting shifts.

Active Synthesis. Voiced output in a module's idiom. It's never an attributed statement by the real critic.

Axis. Where a confinement's limit sits relative to the speaker: upward, sideways, inward, or outward.

Blind reading. A reading made without the author's name, because the operator has withheld it. `--blind` on the command, Blind Reading in the kernel.

Breach scan. The Confinement Bay check for where a draft breaks its own confinement.

Calibration collision. A specimen whose author calibrates a loaded voice, mode, or calibrated extension. The voice or mode stands down for the specimen; for an extension, only its operations stand down.

Calibration source. The critic or poet whose corpus calibrates a voice, mode, directive, or extension. It's named in apparatus prose and never in output.

Carrier. The means by which a poem delivers what it knows or withholds: a joke, a borrowed idiom, decorum, a document, grammar, a double entendre. Dials set properties of the carrier.

Carrier denaturation. The failure in a dial overlay pair where the confinement's position and surface survive the change of setting and its fold doesn't.

Checkpoint Gate. The ten checks every reading passes before it ships.

Composite. A catalog entry describing one specimen's whole confinement. It isn't combinable.

Common ground. The line that opens Triangulated Commentary, stating in the default register what every deployed voice agrees is on the page, with an address. It records agreement and closes nothing.

Confinement. An imposed pattern of absence that makes something unknowable. Compare constraint, which is elected.

Contrast trial. Function Bay's pair of a wrong-way trial and a cleaner trial. Rewrite trials and dial trials share its footing, and none of them is a revision route.

Compiler. `dr`, the package that resolves a request into a load set and writes the prompt. It performs the boot's load step and records the result in `build-manifest.json`.

Coscienza. The two-axis awareness check on the poem and on the apparatus itself.

Counter-voice. A voice you add to a zone another voice already holds, so the two disagree in their own registers.

Coupled dial. A dial that moves when another is turned. A trial holds the partner or reports that it moved.

Cover. A setting that keeps something in the draft off the page. Dial selection looks for it first.

Default verdict slot. ASSAY's standing claim on the closing verdict when no more specific voice is loaded.

Denaturation. The failure in which a confinement's surface transfers to new material and its fold collapses.

Designation. The function name a slot carries in output: ASSAY, PLUMB, TARE, RETICLE, DATUM, and the modes JIG and VISE. Extensions take none.

Device translation. A voice zone in which the voice renders the device inventory in its own register.

Dial. A dimension of how the speaker talks, along which every draft has a setting. Established dials have ranges the source supports; provisional dials have ranges the apparatus supplied.

Dial overlay pair. A confinement trial run without and then with a dial setting over the same span, so the second seam can report what the change of carrier did to the fold.

Dial trial. A trial that turns one dial one step over a span and reports `Reached` and `Seam`.

Directive. A Portable Calibration Directive: one hard specimen's diagnostic force, stated as a prompt any reading can call.

Engine vs. Residue. The test of which feature collapses the poem when removed.

Experiment. An operation the poet runs on the poet's own draft, stated in workshop speech. The dial file's ex-01 to ex-11 are drawn from its source's drills.

Extraction. Two senses. Confinement extraction produces catalog entries. Critic extractions are files that carry a source's tools without a voice zone: `8`, `9`, `13`, and `14`.

Fold. What position and surface force the material into together. It's the level that doesn't transfer.

Found text. Any specimen whose kind is not poem: a play excerpt, a script, prose, a cut-up, a label, correspondence. Its provenance is `found`, which admits both the sidecar and the workshop.

Full monty plugin. A private, source-bearing calibration file for one poem or one critic's book.

Full Monty State. Whether a full monty plugin is loaded: absent, present, multi, or conflicted. The default is absent.

Genopersistation. The layers by which a poem persists: L0 artifact surface, L1 compositional making, L2 institutional support, L3 reception management.

Kind. What a specimen presents itself as, declared on the card. It sets the baseline for the absence scan and the Poetics Scan. Defaults to poem.

Knowledge test. The requirement that something be unavailable to the speaker, not merely unsaid.

Level 0 to 4. Source exposure levels, from address only to full text.

Lingo source. The region, trade, generation, class, institution, or community whose talk an idiom comes from. Every sd-04 setting above none names one.

Load set. The framework files a request resolves to, in the boot's order, each with the reason it is present. The compiled prompt opens with it as a table.

Located quote. A quote at Levels 1 to 3 with an address, meeting the seven properties.

Minimal runtime. The kernel's six-line reading.

Mixed Log. The record of live hypotheses, each closed only by evidence under the closure rule.

Named contrast trial. Function Bay's contrast trial with its device named on `contrast at:`. The apparatus's device-level trial; it adds no trial class.

Overlay. A rule that adds a requirement to a confinement trial and removes nothing knowable: the ars poetica overlay or a dial setting. One per trial.

P0 to P5. The provenance ladder, from on the page to absence recorded.

Page test. The part of a dial entry that reads the draft's current setting off the page, with addresses.

Period Fit. The check that a frame was available when the poem was written; later frames are marked retrospective.

Phase Tensions. The three modes of a poem's strain: Failed System, Intentional Glitch, Transparent Argument.

Poetics Scan. The kernel's pre-reading pass that grades what stands up in a text as overt, covert, latent, or null, each at an address. Null is a completed result.

Pressure point. The line, phrase, image, turn, silence, or seam whose removal would cost the poem most. Every reading names one.

Primitive. A combinable catalog entry isolating one operation from a specimen.

Reached. The line on every trial that names what the trial got to. For a dial trial, it names a real thing the draft held and the line where it was latent, or reports `nothing, setting only`.

Reading-order question. Checkpoint 6's second question, from kernel 0.3.18: whether the effect a named device carries registered in reading order before the scan named it. The scan finds devices; this decides which are credited.

Request line. The operator request as the compiler renders it, in the plain-language form the kernel and modules recognize. It is the last section of a compiled prompt, after the repeated load set.

Refusal ceiling. At most one refusal primitive per trial. The refusal primitives are cf-sc-02, cf-sb-04, cf-wa-04, cf-pr-02, cf-me-03, and cf-eb-02.

Rendering Note. A sidecar field emitted when a degraded or heavy rendering may inflate a judgment about the poem's difficulty, pace, density, or opacity.

Rewrite trial. A trial that rewrites a span of the draft under a catalog confinement other than its own.

Scan Mode. The device inventory's mode for finding a specimen that carries named devices, from the canon or from a corpus you supply.

Seam. The mandatory line on every trial that names where it failed.

Setting. A dial's value in a span, named by the located words that fix it and never scored.

Sidecar. The full diagnostic reading format.

Speaker. The poem's speaking presence. New vocabulary uses `speaker`, because `voice` already names a critic register.

Specimen. A text on the page with its attribution. A poem by default; any kind when declared.

Spine. The voice a VISE verdict rides, named in its label.

Stake. The catalog field recording what a confinement cost and what won't transfer.

Stand-down. A voice or mode, or an extension's operations, declining a specimen. It's recorded as a jurisdiction note without a stated cause.

Take. A voice's commentary on a subject with no text on the page, licensed for ASSAY, PLUMB, DATUM, and VISE. Distinct from a specimen reading of a found text.

Trial firewall. The rule that a trial is a contrast trial and never the poet's next draft.

Triangulated commentary. The sidecar field where each voice with something distinct to say speaks in its own person and the disagreement stands.

Unit. What an address counts: line, sentence, speech, paragraph, or fragment. Declared on the card; defaults to line.

Voice zone. A section of output a voice module declares and renders in its own person. The default register governs everything outside it.

Whole rewrite. One trial held through the whole poem, written a section at a time and then assembled. `--rewrite-whole`.

Withhold. Removing a file from a load set on purpose and listing it in the prompt as absent. The compiler's `--withhold`, and the regression suite's fault-injection condition. A card field marked `withheld by the operator` is a different thing; see Blind reading.

![Coolly Skeptical](./avatar/avatar-cholo-coolly-skeptical.png)

