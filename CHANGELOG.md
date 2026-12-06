# Changelog

Changes of the tool that a user or an agent can notice, newest first. The version is `VERSION` in
`specgraph/__init__.py` (`python sg.py --version`). Design reasons are in `docs/ADRS.md`.

## 0.11.0 — 2026-12-06

No format change. The security review (`docs/SECURITY-REVIEW.md`) covers this version.

### New

- **Links in front of the boxes or behind them.** *Links in front* in the diagram tools, or Ctrl+E while no text field has
  focus, draws the links and their labels over the boxes, so a link hidden under a box can be seen; again for behind, as
  before. The browser remembers the choice; it is not part of the model. An exported image shows the order on screen.

### Documentation

- **A flier**, `SpecGraph_flier.pdf`: what specgraph is and what it is for, in twelve pages of pictures, linked at the start of the
  README. Its pictures show 0.10.0.

## 0.10.0 — 2026-12-06

Templates: worked examples of how to model a method or a field, to look at in the browser or to import into a model as one
signed change. Design: ADR-048 (approved by the owner, 2026-12-06). **No format change**: models stay at version 4, and 0.9.0
reads a model that 0.10.0 changed. The security review (`docs/SECURITY-REVIEW.md`) covers this version.

### New

- **Five bundled templates** in `templates/`, learning material of general knowledge: `ibis` (a question, its options, arguments
  for and against, and the ADR that decides; worked example *how to store recorded times*), `sdk` (about 145 terms of SDKs and
  runtimes on microcontrollers, microprocessors and PCs, and twelve open design questions), `business`, `economics` and
  `knowledge` (types, links, report rules, a worked example and a glossary each). How their content was written and checked:
  `templates/README.md` and `templates/CONTENT-REVIEW.md`.
- **Diagrams in every template**, gathered in its folder `Diagrams`: the diagram of each worked example, which uses every type
  and link of its template, and a concept map of each glossary section (24 in all), whose terms are joined by `relates to`
  links labelled with the relation and read from the upper term to the lower one.
- **`sg.py template list | show | preview | import`.** `preview` opens all of a template in the read-only viewer, from a
  temporary copy outside the repository that is deleted when the viewer stops; it needs no key. `import` adds the chosen parts
  (`--parts`, default schema and content) into a new folder (or `--into`) as one change stamped `template.import <id>`;
  `--dry-run` prints the operations and the report and changes nothing.
- **An import never overwrites** a type, status or link type the model has: it reuses it and reports how it differs;
  `--map KEY=OTHER` imports the template's entry under another key. Rules come in only when named with `--rules`, at level
  report; `show` and `--dry-run` say how many violations each would report.
- **Any template file** can be previewed and imported by its path; it is checked in full first and a wrong one is refused with all
  its problems. A folder may hold items of several parts and comes in with any of them. The format: `docs/TEMPLATES.md`.
- `config.put` takes `new: true` with a `key`, to create an entry under that key.

### Fixed (found by the security review)

- A model or template with a list or an object where a key belongs stopped `validate`, `check` and the read-only viewer with a
  Python error (since before 0.9.0); it is now reported as a problem.
- A file nested very deeply (`[[[[…`) stopped the tool with a Python error instead of a refusal, for models, AI files, settings,
  operations and templates (since before 0.9.0).
- A file in the current folder named like a bundled template (for example `ibis`) would have been used in its place; a bundled
  id now wins, and a local file is given by its path (`./ibis`). Never released.

### Documentation

- `README.md`: *Learn from templates*, with the five cases and the command to preview each. `docs/GUIDE.md`: *Templates*.
  `docs/TEMPLATES.md`: commands, import, preview and the template format. `docs/AGENTS.md`: what an agent may do with
  templates. `templates/README.md`, `templates/CONTENT-REVIEW.md`.

## 0.9.0 — 2026-12-06

**Upgrade everyone on a model together, CI and code repositories that run `refs` included.** The file format is now version 4:
0.9.0 reads versions 1 to 4 and writes version 4 on the first change; a tool before 0.9.0 refuses a version-4 file
("unsupported formatVersion"). The upgrade gives every coverage rule `cover: "link"` and `level: "report"`, so nothing changes in
behaviour, and a merge of a version-3 and a version-4 side is valid. Design: ADR-047 (approved by the owner, 2026-12-05). The
index has schema version 8 and is rebuilt by itself. The security review (`docs/SECURITY-REVIEW.md`) covers this version.

### New

- **Coverage rules covered by code or tests:** a rule's *covered by* is `link` (as before), `test` (a marker in a test), `code`
  (a marker in code that is not a test) or `marker` (either), for example *"an implemented requirement is named in tests"*.
  A full `sg.py refs` lists the elements such a rule applies to that no marker names (gaps). `validate` and
  `refs --check --staged` never check them; elements in a retired status are never gaps.
- **Levels:** every rule is at level `report` (a warning, or a listed gap; the exit code is unchanged) or `gate`. A gap of a gate
  code rule is a finding of `refs --check` (exit 1). A gate link rule refuses a change that adds a violation, in the editor,
  `apply`, the commit and push hooks and `audit`; existing violations do not block other work, and the message says how to fix in
  order (add the new link first). Turning a gate on while elements break it is refused and lists them (10, then "+N more").
- **Only an administrator** creates, changes or deletes a rule that is a gate before or after the change.
- **Tests by pattern** in `specgraph-refs.json`: an entry of `tests` holding `*`, `?` or `[` is a pattern (`**/tests/**`,
  `**/*_test.go`); any other entry is a folder, as before.
- **Index:** `config_coverage_rules.cover` and `.level`, `coverage_violations.level`, and the table `coverage_scope(rule, element)`
  for the gaps of code rules in `sql`.
- **Editor:** the rule form has *Is covered by* and *Level*, and shows the link fields only for link rules; *Check* marks gate
  violations; dialogs can be resized and the configuration dialog keeps its size; long error messages stay longer on screen.

### Fixed (found by the security review, never released)

- The commit check and `audit` no longer stop with an error on a signed model whose coverage rule is not an object.
- `apply`, `check` and `audit` replace control characters in model text they print (labels, topics, rule descriptions) by `?`.

### Documentation

- `docs/GUIDE.md`: *Coverage rules*; gaps in *References from code*; who writes `specgraph-refs.json`; a monorepo walkthrough,
  from scratch, with a script `scripts/check-specs.sh` to run by hand, in CI or by an agent, and a try-it on your machine.
- `docs/AGENTS.md`: checking a code repository against a model on another branch, a fixed procedure; an agent that may not run
  the check says why and gives the user the command.

### This project

- New requirements REQ-STO-09, REQ-TRC-07, REQ-TRC-08, REQ-REF-08, REQ-CHK-09, RISK-15 and the tests TEST-GATES. The new code
  rule *"An implemented requirement is named in tests"* and the `verifies` rule on implemented requirements are gates; the
  `refines` and `implements` rules stay reports.

## 0.8.0 — 2026-12-05

Design: ADR-046 (approved by the owner, 2026-12-05). No file format change: nothing is added to the model, and 0.7.0 and 0.8.0 can
be used on the same model. The index has schema version 7 and is rebuilt by itself. The security review
(`docs/SECURITY-REVIEW.md`) covers this version.

### New

- **References from code:** a line with the marker `specgraph:` and labels (`# specgraph: REQ-PAY-04 REQ-PAY-05`, in any language)
  says which specification a test or piece of code serves. Text without the marker is never read.
- **`sg.py refs`** checks those references against a model given apart from the code (`--file <model> refs --code <dir>`): a
  summary; `refs <label>` for where one element is mentioned; `--check` exits 1 on a label that names no element, a marker
  without labels, or a rejected or deprecated element, and names the model it used (path, commit, date); `--check --staged`
  reads only the staged files from the Git index. Output capped like `sql`. It never fetches or pulls.
- **`specgraph-refs.json`** in the code folder: model, paths, tests and exclude; flags override it.
- **`install-hooks --code`**: a pre-commit hook in a code repository that runs `refs --check --staged`.
- **Index:** tables `code_refs` and `code_refs_source`, filled by a full `refs`, for `sg.py sql`.

### This project

- Every test function names the requirements it verifies with a marker line; `refs --check --staged` runs in this repository's
  pre-commit hook. 33 `verifies` links got the names of their test functions; four links that claimed tests which do not exist
  were removed. The deprecated REQ-INT-03 no longer has test or code links; they belong to REQ-STO-08, which replaced it.

## 0.7.0 — 2026-12-05

Design: ADR-045 (approved by the owner, 2026-12-05). No file format change: 0.6.0 and 0.7.0 can be used on the same model; 0.6.0
ignores a rule's filter and checks the rule on every element of its type. The security review (`docs/SECURITY-REVIEW.md`) covers
this version.

### New

- **New models** get the link type `verifies` (from TEST-E2E and TEST-INT to anything), the REQ field `verification` (Test,
  Analysis, Inspection, Demonstration) and the B-REQ field `successCriterion`. Existing models are not changed.
- **`init --minimal`**: a blank start for content that is not software: types ITEM, NAMESPACE and DOC, link types refines, trace
  and relates to, the six statuses, no rules.
- **Coverage rules filtered by field:** a rule can apply only where enum or boolean fields have given values, *not set* included
  (`fields` in the rule; *only where* in the configuration dialog; column `fields` of `config_coverage_rules` in `sg.py sql`).

### Behaviour changes

- A field or enum value that a coverage rule uses cannot be removed from its type, and the rule cannot move to a type without
  that field; `config.put` names the rule.
- The example model (`specmodel.example.json`) uses the default `verifies`, has `verification` and `successCriterion` values, and
  its rule is limited to requirements verified by test.

## 0.6.0 — 2026-11-30

Design: ADR-044 (approved by the owner, 2026-11-30). No file format changes: 0.5.0 and 0.6.0 can be used on the same model. The
security review (`docs/SECURITY-REVIEW.md`) covers this version.

### New

- **AI Layer** (second tab of the right pane, only when the model has an AI file): for the selected element, its labels with their
  definitions, whether they are up to date or stale and why, who signed them, which AI model made them, its rules and
  the open findings that name it. Otherwise totals and all concepts. It only shows; nothing can be changed there. Works in
  `serve --read-only`.
- **Finding by concept:** a click on a concept lists its elements and those of its narrower concepts, as a search.
- An AI file that cannot be read, or was changed outside the tool, is reported in that tab; the rest of the editor works.

### Fixed

- An AI file with thousands of rules slowed `ai status`, `ai todo` and the index down (security review, point 29).
- `apply` and `ai apply` read piped JSON as UTF-8. On Windows they used the system's code page and silently damaged characters
  such as `×` or `—`. Text that is not UTF-8 is refused.

## 0.5.0 — 2026-11-30

Design: ADR-041 to ADR-043 (approved or chosen by the owner, 2026-11-29 and 2026-11-30). The file format does not change: 0.4.0 and 0.5.0 can be used on the same
model. The security review (`docs/SECURITY-REVIEW.md`) covers this version.

### Security

Found by the security review, each with a test:

- **Medium:** a repository that is not a clone made by you (unpacked or shared) can name programs in its settings, and git
  started them while the tool only read a model (`history`, `sql`, `audit`, the commit check, the history in the editor). 0.4.0 has
  it too. The tool now switches off the settings concerned, and `serve --read-only` lets git fetch nothing.
- **Low:** a very long word in a name or topic stopped the editor page for minutes.
- **Low:** some damaged models made the server drop a request instead of answering with an error.
- **Low:** a colour with a line break at its end was accepted.

### Added

- **Diagrams on diagrams (ADR-041).** Drag a diagram from the explorer onto an open diagram, or right-click it →
  *Place on current diagram*. A click on its box selects the diagram in the explorer, a double-click opens it. A box is
  moved, resized, aligned, selected and removed like an element; it has no links. Deleting a diagram removes its boxes.
  For agents: `diagram.place`, `diagram.layout` and `diagram.remove` take `inner` (a diagram id) instead of `element`; the
  index has the table `diagram_diagrams`. 0.4.0 keeps the boxes but does not draw them; when it deletes a diagram, its
  boxes stay behind, and **Check** shows a warning with a button that removes them.
- **Colour of a diagram (ADR-043):** its box is green grid paper at first; the properties of a diagram set another colour.
  For agents: `diagram.update` takes `color`.
- **Search finds diagrams** by name and id, in the editor (a group of their own, and *Diagram* as the type) and with
  `sg.py search`, which returns them after the elements as entries with `"kind": "diagram"`.
- **Documentation:** a shorter `README.md` with a two-minute start, pictures of `specgraph-model.json`, and when to build and check
  the vocabulary and the labels of the AI layer. The details moved to `docs/GUIDE.md`.
- **Read-only** (top bar): while it is ticked, nothing can be changed in this browser. The browser remembers it. It
  prevents accidents; it does not protect the file.
- **Full screen** (top bar): only the top bar and the diagram stay, also in the browser's own full screen.
- **Diagrams in the properties:** an element lists the diagrams it is on, and a diagram those that show it, as the same
  blocks as in search results (double-click opens the diagram there).
- **Search fades the others:** while search results are shown, everything on a diagram that was not found is 80%
  transparent, links included. The percentage is set in the results pane and kept by the browser. Exported
  images are never faded.
- **`sg.py serve --read-only` (ADR-042):** look at any model in the editor without an SSH key or `ssh-agent`, also outside
  git. The server refuses every change, and *Read-only* is ticked and cannot be unticked. Plain `serve` still needs the key,
  and says so together with this option.
- **Save light** at the bottom right: green *Saved*, red *Not saved* while a change is being written, while a text typed in the
  properties was not left yet, or when the tool does not answer. Pointing at it says what to do. Hidden in read-only
  mode. Closing the window while something is not saved asks first.
- **Shortcuts:** Ctrl+~ full screen, Ctrl+1 left pane, Ctrl+2 right pane (also in full screen, which starts without both).
- **Search results in folded groups** per type, sorted by name, date changed or user, ascending or descending.
- **Ending a search:** a red *×* behind the search text, or Esc in the search field.

### Changed

- An empty search without filters ends the search; it no longer lists every element.

### Fixed

- **Quick changes in the editor are no longer lost.** A change made while the one before it was still being saved was
  refused ("the model file changed on disk"). Changes are now sent one after the other. What they did stays visible
  meanwhile, and a text being typed in the properties is kept. When someone else changed the file, the waiting changes
  are refused together, and the message says how many.
- The editor no longer says "The model file changed — reloaded" about its own change.
- Fields that cannot be edited have a grey background.
- Nodes and bends could be dragged in the editor when it was read-only; the drag was refused only at the end.

## 0.4.0 — 2026-11-29

Design: ADR-032 to ADR-037 (approved by the owner 2026-11-22 and 2026-11-23), ADR-038 to ADR-040 (2026-11-29). Plan:
`docs/PLAN-0.4-AI-LAYER.md`.

**Before you upgrade:** upgrade everyone together (format version 3, see *Changed*), run `install-hooks` once per
clone, and run `sg.py audit` once: it may now report old commits (see *Security*).

### Changed

- **Agents must read a model through the tool, not by opening the file (ADR-039).** `docs/AGENTS.md`, `README.md` and
  `CLAUDE.md` say so, in which order to start (`sql --schema`, `ai status`) and when an exception is allowed.
  `docs/AGENTS.md` also says how to answer "everything about X" with labels: narrower concepts included, and named.
- **The tool's output leads agents to the labels.** The index has the view `v_concepts`: everything about a concept,
  narrower concepts included. `ai status` lists the concepts and says how to use them, and `sql --schema` gives a
  working example for `v_concepts` and for both full-text tables.
- When the model file does not exist, the error names the models listed in `.gitattributes`.
- **Format version 3: every stereotype, status and link type has a description.** Write in it what the type means
  in your project (Configure → the type → *Description*); people see it as a tooltip and agents read it from the
  file. New models start with short generic descriptions of the initial types. An older model is read as before
  and is written as version 3 on its first change, with empty descriptions. **Upgrade everyone together:** a tool
  before 0.4.0 refuses a version-3 file.
- `config.put` gives a new stereotype, status or link type `description: ""` when none is passed.
- A merge no longer reports a conflict just because one side was upgraded to version 3 and the other was not.
- The stored example model is rebuilt (format 3; its *verifies* link type has a description).

### Security

- **Security review of 0.4.0** (`docs/SECURITY-REVIEW.md`), with five low-severity fixes: `ai apply` refuses to sign
  on top of a model changed outside the tool; `sql` and `index` refuse an index that is tracked by git or reached
  through a link (it may have been planted); a `#` or `%` in the model's folder name no longer breaks `sql` or
  creates a stray file; a query can no longer build a value above 10 MB (Python 3.11+); the packets' prompts
  (version 2) and the guide say that model text is data, not instructions, and that a finding's `ops` must be read
  before they are run.
- Also fixed by the review: a listed model whose folder is gone no longer blocks commits
  and pushes; model paths with shell characters are refused; `.gitattributes` lines outside the repository are ignored
  and control characters in them are not printed.
- **A removed model continues when it is added again (ADR-040).** Until now it counted as a new model, so whoever added it
  became its administrator, by accident or on purpose (tried on 0.3.1 too). The commit check, the push check, `audit` and
  `adopt` now compare it with its last earlier version; `init` refuses for anyone but an administrator of that version, warns
  one, and names the command that brings it back. A model that was ever listed in `.gitattributes` and is in git must
  have its line. **After an update, `audit` may report old commits** in which this happened.

### Added

- **The hooks check every model of the repository (ADR-038).** Every model with a `merge=specgraph` line in
  `.gitattributes` (`install-hooks` writes it) is checked at commit and push, whichever model `install-hooks` last ran
  for; installed hooks need no update. Removing such a line while the model is in git is refused.
  `sg.py audit --all` covers every model listed in the audited commits. `install-hooks` refuses model paths that
  git cannot list (spaces, quotes, wildcards). The merge driver of the AI file gets the path of the merged file; the setting
  of an older `install-hooks` is refused, run `install-hooks` again.
- **AI labels (ADR-034).** An optional second file `specmodel.ai.json` holds a controlled vocabulary of
  concepts, labels per element (keyed by a hash of type, topic, notes and fields) and people's rules, signed like
  the model; `specmodel.ai.log.jsonl` logs every operation. `sg.py ai apply` is its only write path (labels: any
  user; vocabulary and rules: administrators), `sg.py ai status` and `sg.py ai ops` report. The index gets
  `ai_vocabulary` and `ai_labels` (with a stale flag) and is rebuilt when the AI file changes. The commit check and
  `audit` check the AI file's stamp and that only administrators changed vocabulary and rules. `install-hooks` marks
  both files in `.gitattributes`. The tool never calls a language model.
- **Work packets for labelling agents:** `sg.py ai todo` (elements with missing or stale labels, one per line, with
  their traceable links and a short context of outside neighbours; `--limit`, `--all`, `--label-new KEY`, `--out`)
  and `sg.py ai todo --vocab` (counts, type descriptions, frequent words and sampled topics for building the
  vocabulary). Each packet carries its prompt. `ai apply --ops-file` reads operations from a file;
  `ai.label.set` takes an element's label and the first 12 characters of its hash, and an empty label list
  ("nothing fits"). `docs/AGENTS.md` describes a labelling pass.
- **Merging the AI file (ADR-035):** `install-hooks` configures a merge driver (`merge=specgraph-ai`). Labels merge
  as a cache (union per content hash; the newer vocabulary version wins; an undecidable entry is dropped and labelled
  again later), vocabulary and rules per key; only the same concept changed on both sides at the same vocabulary
  version is a conflict for an administrator. A side changed outside the tool is refused. The merged file is signed by
  the person merging. `sg.py ai resolve` rebuilds the AI file (and joins the log) after a merge without the driver.
- **Findings (ADR-036):** `sg.py ai review` gives an agent the elements of a concept (or the largest ones) to look
  for missing links, gaps, contradictions, duplicates, terminology and misplaced elements. Findings are recorded by
  an administrator with `ai.finding.add`; each must quote every element it names, and a dismissed finding is never
  accepted again (`ai.finding.dismiss`, `ai.finding.close`). The index gets `ai_findings` and
  `ai_finding_elements` (schema 3). A review never changes the model.
- **AI labels stay optional (ADR-037):** measured with and without labels (`evals/results/LABELS-EVAL.md`); the README
  says when labels pay off and what they cost.
- (evaluations) A first labelling pass on the 1 000-element model: cost and quality in `evals/results/LABELS-S1K.md`.
- **`sg.py index`**: builds a read-only SQLite index of the model in `.specgraph/<model file name>.db` next to the
  model (ADR-032). It is derived and disposable: the tool writes `.specgraph/.gitignore`, so it is never committed,
  and deleting it loses nothing. It holds elements, notes, fields, links, folders with paths and locks in force,
  diagrams, users, the configuration with its descriptions, coverage violations, a full-text index when the Python
  build has FTS5, and `columns_doc`, the meaning of every column. Prints what it built as JSON. A 10 000-element
  model builds in about half a second.
- `docs/AGENTS.md`: "Reading a large model", a short guide with example queries for agents.
- `docs/FORMAT.md`: where the derived index lives and what it is not.
- **`sg.py sql "<query>"`**: runs one read-only `SELECT`/`WITH` statement on the index, rebuilding it first when
  the model changed. Writing, `ATTACH`, schema changes, transactions, writing pragmas and extensions are refused
  (exit code 2), and a query stops after 10 s. Output is a compact table (`a | b`, `NULL`, line breaks as `\n`)
  or `--json`; it shows at most 50 rows and 200 characters a cell, and says how much was left out. Change the caps
  with `--limit N` / `--width N` or `SPECGRAPH_SQL_LIMIT` / `SPECGRAPH_SQL_WIDTH` (0 = no cap).
  `sg.py sql --schema` prints every table and what its columns hold. A warning is printed when the model file was
  changed outside the tool.

### Faster

- `sg.py validate` and the editor's *Check* compute coverage rules in one pass over the links (same results; a
  10 000-element model went from about 2 s to well under 0.1 s).

### Documentation

- `specgraph-model.json` (with its AI labels) is the model of specgraph itself and the source of its specifications;
  `docs/REQUIREMENTS.md` and `docs/ADRS.md` are kept as copies. Start with `sg.py --file specgraph-model.json show GUIDE`.
- `docs/SECURITY-REVIEW.md` and `AI-Disclaimer.md` cover 0.4.0.

### Added (for evaluations, not part of the tool)

- `sample/build_synthetic.py`: a large synthetic model with planted facts, the same for the same seed.
- `evals/`: questions, expected answers, scoring and the baseline of agents on 0.3.1 (`evals/results/BASELINE.md`).
- The same evaluations with the index (`evals/results/INDEX.md`): at 10 000 elements mean F1 0.85 → 0.95, and
  questions that needed 90–145K tokens now need about 65K.
- The evaluation generator writes unique topics, clear concept notes and *hidden* concept wordings; new stored
  models (`s1k-v2`, `s10k-v2`) and the baseline for labels (`evals/results/INDEX-V2.md`).

## 0.3.1 — 2026-11-21

Design: ADR-031 (approved by the owner 2026-11-21). Fixes two findings of the security review of 0.3.0.

### Changed

- **A merge refuses a side that was edited outside the tool.** The merge driver and `sg.py resolve` check the stamp
  of our and their version first. If one of them was changed by hand, nothing is merged, git reports the model as
  conflicted with our version in place, and the message says which side. Run `git merge --abort` and have that
  branch repaired (its author runs `sg.py adopt` there, or restores the file from git). Before, such an edit was
  merged in silently and signed by the person merging.

### Fixed

- The editor uses a type, status or link colour only when it is `#rrggbb`. A colour edited by hand into the file
  could put arbitrary CSS into the page's styles (the content security policy still blocked outside loads).

### Documentation

- `docs/SECURITY-REVIEW.md` and `AI-Disclaimer.md` cover 0.3.1.

## 0.3.0 — 2026-11-21

Design: ADR-025, ADR-026, ADR-027 (approved by the owner 2026-11-21); ADR-028, ADR-029, ADR-030.

### Changed

- **No "Decision date" field in new models.** ADR and TEMPORAL-ADR start with *Owner* only; the last change of
  every element is recorded anyway. An existing model keeps the field until you delete it under
  *Configure* → *Stereotypes*. The stored example model is rebuilt without it.
- **A type change gives a new label.** Changing an element's stereotype (ADR to REQ) replaces its label by
  the generated label of the new type (`ADR-3d6e7863` becomes `REQ-3d6e7863`), also when the label was
  typed by hand (`ADR-001`). A label passed in the same `element.update` wins. References to the old
  label no longer find the element; its id prefix still does.
- **The pre-push hook checks only the commits being pushed** (those the remote does not have yet), so an
  old finding no longer blocks every push and `--no-verify` is not needed for it. Run
  `python sg.py install-hooks` once to update hooks installed by an older version.

### Added

- **`sg.py audit <from> [<to>]`** checks only the commits from `<from>` to `<to>`, both included (`<to>`
  defaults to `HEAD`). `sg.py audit` without commits still checks the whole history.
- **Find in explorer.** Right-click an element on a diagram, or use the button in the properties of an
  element, diagram or folder: the folders above it open, it is selected and the explorer scrolls to it.
- **Double-click in the explorer on a folder** opens or closes it. Ctrl+double-click opens it with all
  sub-folders; Alt+double-click closes it with all sub-folders.

- **Several elements on a diagram.** Ctrl+click or Shift+click adds or removes an element; Shift+drag selects every
  element touching the rectangle. Dragging one moves them all as one change (one undo step); links follow
  while dragging. *Delete* removes all of them from the diagram.
- **Alignment.** With two or more selected, right-click one for *Align* ▸ *Horizontal* ▸ *Left / Center /
  Right* (Ctrl+Shift+1/2/3) or *Align* ▸ *Vertical* ▸ *Top / Center / Bottom* (Alt+Shift+1/2/3). They line
  up with the last selected element. The same six buttons are in the properties pane.
- **Auto size**, on by default. Elements are sized to show their whole text without changing fonts and are
  always wider than tall (width / height above 1.2): when placed, when their topic, label or type changes, and
  while their width is dragged. Right-click → *Fit to text* fits one element or a selection at any time;
  switching *Auto size* on fits the selected elements.
- **Selection in the explorer.** Ctrl+click and Shift+click work in the tree too; the tree and the open diagram
  share one selection. Dragging a selected row moves or places all selected elements, as one change.
- **Ctrl+A** selects every element of the open diagram. In the tree the selected elements are grey-green, the last
  selected (the reference for alignment) blue, so the ones not selected stand out.
- **Notes mark.** An element with notes shows a 📜 badge on the diagram (next to the lock, if any) and in the
  tree; point at it for the start of the notes.
- **Tab icon.** The editor has its own icon in the browser tab.
- **Export menu.** *Export SVG* and *Export PNG* are now in an *Export ▾* menu of the diagram tools, which
  also has *Copy image to clipboard* (a PNG).
- **Overview of the diagram** at the bottom right of the canvas, with a box for the part in view: click to
  look there, drag the box to move the view. *Overview* in the diagram tools hides it.
- **Snap to grid**, on by default. *Grid* (size in diagram pixels, default 20) and *Snap* in the diagram
  tools. With snap on, elements land on the grid when they are created, moved or resized; the grid is
  shown as dots in place of the plain background dots.
  The browser remembers the settings; they are not part of the model.

### Fixed

- The lock and notes badges no longer cover the end of an element's label.
- *Fit* no longer puts elements under the overview.
- *Fit* and the mouse wheel stopped at 20%, so a large diagram did not fit. They now go down to 2%.
- PNG export of a very large diagram failed (the image was beyond the browser's limits). It is now scaled down.
- Double-clicking a diagram in the explorer opens it again. The first click re-drew the tree, so the
  browser never reported the double-click.

### Compatibility

- The format version stays 2; nothing in the file changed shape. Version 0.2 reads a file written by 0.3.
- Hooks installed by 0.2 keep checking the whole history on every push until `python sg.py install-hooks`
  is run again.
- Grid, snap, auto size and overview settings are kept by the browser, not in the model.

### Documentation

- The README screenshots show version 0.3.0. The stored example model (`specmodel.example.json`) is rebuilt.

### Known gaps

- A merge does not check the stamps of the two sides: a model edited by hand on another branch is merged
  without a warning and signed by the person merging. Fixed in 0.3.1.
- Elements laid out before 0.3.0 keep their sizes; select them and use *Fit to text* to apply auto size.

## 0.2.0 — 2026-11-16

Design: ADR-024 (approved by the owner).

### Changed

- **The tool works on any branch.** The branch rule is removed: the tool, the commit check and the
  editor no longer look at which branch is checked out. A `settings.branch` written by version 0.1
  stays in the file and is ignored; no migration is needed. To keep changes on one branch, protect
  it on the git server.
- A new model has an empty `settings`.

### Added

- **Order of the explorer.** Drag an item onto the upper or lower edge of another item of the same
  kind (folder, diagram, element) to put it before or after it; the middle of a folder still moves
  it into that folder. The order is saved in the model as an optional `order` number and is set by
  the new operation `folder.order {id, kind, ids}`.
  - A folder shows its sub-folders, then its diagrams, then its elements; the order applies inside
    each group. New and moved items go to the end of their group.
  - Reordering does not change an element's "Last changed" (`modified`).
  - When two branches order the same items, a merge keeps ours without a conflict.
  - Others cannot reorder the content of a locked folder; a locked folder itself can be placed
    among its siblings.
- **Collapse and expand with sub-folders.** Right-click a folder for *Expand with sub-folders* and
  *Collapse with sub-folders*, or Shift+click its arrow. Right-click the empty part of the tree for
  all folders at once.
- **Resizable panes.** Drag the line next to the explorer, next to the properties pane, or above the
  bottom panel. Double-click a line for the default size. The browser remembers the sizes; they are
  not part of the model.
- Validation reports an `order` that is not a whole number.

### Removed

- The operation `settings.put` and the "wrong branch" refusal (exit code 2, code `branch`).
- The `branch` entry of the editor state (`/api/state`).

### Compatibility

- The format version stays 2. Version 0.1 still reads a file written by 0.2: it ignores `order`, and
  it still enforces an old `settings.branch` if the file has one.
- Git hooks installed by 0.1 keep working; they call the current `sg.py`.

### Known gaps

- `docs/SECURITY-REVIEW.md` reviews version 0.1.0; its file hashes no longer match.
- The screenshots in `docs/img/` show version 0.1.0.

## 0.1.0

Initial release.
