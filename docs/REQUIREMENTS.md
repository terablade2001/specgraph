# Requirements

The requirement IDs used in tests, ADRs and code comments (for example `REQ-STO-03`).
`docs/REQUIREMENTS-COVERAGE.md` maps each one to its tests.

These statements were written afterwards from the tests, the code and the ADRs, because the
original wording was not kept. They describe what the tool is tested to do. IDs whose meaning
could not be established from the repository are left out (see the end of this file) rather
than guessed. If a statement here disagrees with the tool, ask the owner which one is right.

## STO — storage and Git

| ID | Requirement |
|---|---|
| STO-01 | The model is kept in one JSON file in the Git repository. |
| STO-02 | Organizing the model (folders, diagrams) changes content only; no file per element, folder or diagram. |
| STO-03 | An unchanged model serializes to identical bytes; changing one field gives a small diff. |
| STO-04 | What changed, when and by whom can be read from Git history. |
| STO-05 | The tool works on whatever branch is checked out; there is no branch rule (ADR-024, replaces the configured branch of ADR-009). |
| STO-06 | People working in parallel can merge: different items or fields merge cleanly, the same field changed twice is surfaced with both values kept. |
| STO-07 | A session holding an old view is told to reload instead of overwriting newer changes. |
| STO-08 | Agents read the model through read-only commands and change it through a command; the file itself stays plain, readable JSON. |
| STO-09 | Format version 4: an older model is upgraded on its first change without a change in behaviour, a tool before 0.9.0 refuses version 4, and a merge of a version-3 and a version-4 side is valid (ADR-047). *From 0.9.0.* |

## ELM — elements

| ID | Requirement |
|---|---|
| ELM-01 | An element has a type (called stereotype in the file and the editor), a topic, notes and a status. |
| ELM-02 | An element gets a generated label that is unique: the type prefix plus the first 8 characters of its id (ADR-023). |
| ELM-03 | Internal ids are random and need no coordination between people. |
| ELM-04 | The status of an element is one of the configured statuses. |
| ELM-05 | An element exists once in the model and may appear on several diagrams. |
| ELM-06 | Removing an element from a diagram keeps it; deleting shows where it is used and removes its links. |
| ELM-07 | Changing the type of an element gives it a new generated label of the new type, unless a label is given in the same change (ADR-026). |

## FLD — folders

| ID | Requirement |
|---|---|
| FLD-01 | Folders can be created, renamed and moved. |
| FLD-02 | Elements and diagrams can be moved between folders. |
| FLD-03 | The sub-folders, diagrams and elements of a folder can be put in an order, in the editor by drag and drop (ADR-024). |

## DGM — diagrams

| ID | Requirement |
|---|---|
| DGM-01 | A diagram shows elements and links of the model; it stores layout only. |
| DGM-02 | Elements can be placed, moved, resized and linked by dragging. |
| DGM-03 | Each diagram has its own layout; an element appears at most once per diagram. |
| DGM-04 | Link routing is straight, automatic or user-defined, and can be overridden per diagram. |
| DGM-05 | Elements show their type and status visually. |
| DGM-06 | A link's look follows its link type. |
| DGM-07 | Links between elements on a diagram appear from the model. |
| DGM-08 | A diagram can be exported as an image (SVG and PNG file) or copied to the clipboard as an image, from the *Export* menu of the diagram tools. |
| DGM-09 | Several elements of a diagram can be selected: Ctrl+A selects all, Ctrl+click or Shift+click adds or removes one, Shift+drag selects every element touching the rectangle (ADR-027). |
| DGM-10 | Dragging one element of a selection moves them all as one change; links follow while dragging, and the bend points of links between selected elements move along. |
| DGM-11 | The selected elements can be aligned with the last selected one, from the Align submenu or the keyboard: horizontally by left edge, centre or right edge (Ctrl+Shift+1/2/3), vertically by top edge, centre or bottom edge (Alt+Shift+1/2/3) (ADR-028). |
| DGM-12 | Elements can snap to a grid when they are created, moved or resized; the grid size and the switch are in the diagram tools, start at the same default for everyone (20, on) and are kept by the browser. |
| DGM-13 | An overview of the whole diagram shows which part is in view; a click there moves the view to that point and dragging its box moves the view. It can be hidden (ADR-028). |
| DGM-14 | *Fit* and the mouse wheel zoom out down to 2%, so a large diagram fits in the window. |
| DGM-15 | With *Auto size* on (the default), an element on a diagram is sized to show its whole text without changing a font, and is always wider than tall (width / height above 1.2): when it is created, when its topic, label or type changes, and when its width is dragged. *Fit to text* does the same on demand (ADR-030). |
| DGM-16 | A diagram can show other diagrams as boxes: a click selects that diagram in the explorer, a double-click opens it. A box is layout only and has no links; a diagram is shown at most once on another and never on itself (ADR-041). *From 0.5.0.* |
| DGM-17 | A diagram has a colour, green when none is set, in which its box is drawn on other diagrams as grid paper (ADR-043). *From 0.5.0.* |
| DGM-18 | Links are drawn behind the boxes or in front of them; a switch in the diagram tools and Ctrl+E (not while typing) change it. The browser keeps the choice, not the model; an exported image follows the screen. *From 0.11.0.* |

## LNK — links

| ID | Requirement |
|---|---|
| LNK-01 | Links are typed. |
| LNK-02 | Links belong to the model, not to a diagram. |
| LNK-03 | A link type can restrict the element types of its source and target. |

## TRC — traceability

| ID | Requirement |
|---|---|
| TRC-01 | Traceability follows links over several levels. |
| TRC-02 | Traceability uses the model, not diagrams. |
| TRC-03 | A link type can opt out of traceability. |
| TRC-04 | A matrix of element type × element type for chosen link types, and impact analysis (downstream). |
| TRC-05 | Coverage rules are configurable and violations are reported. |
| TRC-06 | A coverage rule can be limited to elements whose enum or boolean fields have given values, "not set" included; a field or value a rule uses cannot be removed (ADR-045). *From 0.7.0.* |
| TRC-07 | A coverage rule is covered by a link, or by a marker in tests, in code or in either; the link fields belong to link rules only, and `validate` never checks a rule covered by markers (ADR-047). *From 0.9.0.* |
| TRC-08 | A link rule at level `gate` refuses a change that adds a violation, in the tool, the hooks and the audit, and names the elements; a fix in the right order is always possible; only an administrator creates, changes or deletes a gate (ADR-047). *From 0.9.0.* |

## CFG — configuration

| ID | Requirement |
|---|---|
| CFG-01 | Element types can be added and changed through the tool. |
| CFG-02 | Statuses can be added and changed through the tool. |
| CFG-03 | Which statuses an element type allows is configurable (status transition rules: optional, not built). |
| CFG-04 | Element types can have typed custom fields. |
| CFG-05 | Link types can be added and changed through the tool. |
| CFG-06 | Data refers to configuration by stable key, never by display label. |
| CFG-07 | A configuration entry that is in use cannot be deleted, but can be retired: existing data stays valid and editable, new use is refused. |
| CFG-08 | A default configuration ships with the tool (element types, statuses, link types; see ADR-020); everything in it can be edited. |
| CFG-09 | Every element type, status and link type has a free-text description (empty when not written) that the tool stores and shows but never interprets; older models get empty descriptions on their first change (ADR-033). *From 0.4.0.* |
| CFG-10 | A new model has the link type `verifies` (from tests), the REQ field `verification` (Test, Analysis, Inspection, Demonstration) and the B-REQ field `successCriterion`; existing models are not changed (ADR-045). *From 0.7.0.* |
| CFG-11 | `init --minimal` starts a model with three plain types (ITEM, NAMESPACE, DOC), three link types (refines, trace, relates to), the six default statuses and no rules (ADR-045). *From 0.7.0.* |

## SRC — search

| ID | Requirement |
|---|---|
| SRC-01 | Search by id (or its start), label and text. |
| SRC-02 | Search results list the diagrams that show each element. |
| SRC-03 | A search result can open a diagram with the element centred and selected. |
| SRC-04 | An element's context menu finds it in all diagrams. |
| SRC-05 | A list of elements that are not used (not linked or not on a diagram). |
| SRC-06 | While search results are shown, the items on a diagram that were not found are drawn transparent, by a percentage that can be changed (80 at first). *From 0.5.0.* |
| SRC-07 | A search is ended with a button, with Esc in the search field or with an empty search: field, filters, results and fading go. *From 0.5.0.* |
| SRC-08 | Search results are shown in groups per type, folded at first, sorted by name, date changed or user, ascending or descending. *From 0.5.0.* |
| SRC-09 | A search finds diagrams by name and id, with the diagrams that show them (ADR-043). *From 0.5.0.* |

## INT — integrity

| ID | Requirement |
|---|---|
| INT-01 | Every change carries a unique, signed stamp with who, when and tool version. |
| INT-02 | A change that bypassed the tool is detected. |
| INT-03 | Changes by agents also go through the tool (merged into STO-08). |
| INT-04 | The model is validated: structure, references and configuration rules. |
| INT-05 | What the integrity mechanism does and does not prove is documented (ADR-003). |
| INT-06 | A model that was removed continues when it is added again: only its earlier users may bring it back, and only its earlier administrators may change its users or start it anew (ADR-040). |

## USR — users

| ID | Requirement |
|---|---|
| USR-01 | Users are names with existing SSH public keys; no passwords. |
| USR-02 | There is an administrator role: only administrators change users and, in the AI file, vocabulary, rules and findings. Any registered user may change the rest, except content locked by someone else. |

## LCK — locks

| ID | Requirement |
|---|---|
| LCK-01 | A folder can be locked, covering its sub-folders and contents; only the owner's key may change locked content. |
| LCK-02 | Anyone can unlock; unlocking another user's lock needs a confirmation (ADR-022). |
| LCK-03 | Lock information is available for the tree and diagrams. |
| LCK-04 | Locked content can still be viewed and placed on other diagrams; only the lock owner may link to it (ADR-022). |
| LCK-05 | A hand edit of locked content is rejected, even if re-stamped with a valid key. |
| LCK-06 | Two people locking the same folder is surfaced as a conflict. |

## CHK — checks

| ID | Requirement |
|---|---|
| CHK-01 | A pre-commit hook blocks hand edits and invalid models. |
| CHK-02 | One command installs the hooks and the merge driver. |
| CHK-03 | A history audit reports integrity, lock and identity violations. |
| CHK-04 | The audit run by hand checks the whole history, or only the commits from one given commit to another, both included (ADR-025). |
| CHK-05 | The pre-push hook checks only the commits that the remote does not have yet. |
| CHK-06 | The hooks check every listed model that a commit or push changes; nobody chooses a model. A model is listed by its line in the root .gitattributes; install-hooks writes it and refuses a path that git cannot list (ADR-038). *From 0.4.0.* |
| CHK-07 | A model's line in .gitattributes cannot be removed while the model is in git: a commit, a merge or a push that does so is refused (ADR-038). |
| CHK-08 | A full audit can cover every model that was listed in any audited commit, and the lines removed (audit --all, ADR-038). |
| CHK-09 | The hooks and the audit refuse a commit or merge that adds a violation of a gate rule, also one made around the tool (ADR-047). *From 0.9.0.* |

## HST, USE, DOC

| ID | Requirement |
|---|---|
| HST-01 | An element's history is shown in words from Git history. |
| USE-01 | The editor has an explorer (folder tree), diagrams and a properties panel. |
| USE-02 | The editor cannot be reached from other machines or used by other web pages (see ADR-002). |
| USE-05 | The editor opens for changing only for someone who can sign with the registered private key (ADR-021). |
| USE-06 | Changing a model and opening the editor for changing need exactly one key loaded in ssh-agent. Reading commands and viewing (USE-19) need no key. |
| USE-07 | A folder can be collapsed or expanded together with all its sub-folders. |
| USE-08 | The widths of the explorer and the properties pane, and the height of the bottom panel, are changed by dragging the line next to them. |
| USE-09 | In the explorer, a double-click opens a diagram and opens or closes a folder; Ctrl+double-click opens a folder with all its sub-folders, Alt+double-click closes them all. |
| USE-10 | "Find in explorer" opens the folders above the selected item, selects it there and scrolls it into view. |
| USE-11 | An element with notes is marked on the diagram and in the tree; pointing at the mark shows the start of the notes. |
| USE-12 | The editor has its own icon in the browser tab. |
| USE-13 | In the explorer, Ctrl+click and Shift+click add or remove elements from the one selection the explorer and the open diagram share; dragging one selected element moves all selected ones (into a folder, before or after an element, onto the diagram). |
| USE-14 | Changes made in the editor while an earlier one is still being saved are saved too, in order; what they did stays visible and a text being typed is kept. *From 0.5.0.* |
| USE-15 | With *Read-only* ticked, nothing can be changed in that browser. *From 0.5.0.* |
| USE-16 | Full screen shows only the top bar and the diagram. *From 0.5.0.* |
| USE-17 | The properties of an element list the diagrams it is on, those of a diagram the diagrams that show it; double-click opens one there. *From 0.5.0.* |
| USE-19 | `serve --read-only` opens any readable model without a key and without ssh-agent; the server refuses every change (ADR-042). *From 0.5.0.* |
| USE-20 | A light shows whether everything is in the model file, and why not; it is hidden in read-only mode. *From 0.5.0.* |
| USE-21 | Ctrl+~ switches full screen, Ctrl+1 the left and Ctrl+2 the right pane, also in full screen, which starts without both. *From 0.5.0.* |
| DOC-05 | An example model, built through the tool's own operations (sample/build_example.py; the smaller demo of sample/build_sample.py serves the browser tests). |
| DOC-06 | Three commands start a project: init creates the model with the caller as administrator, install-hooks sets up the checks, serve opens the editor. Nothing is installed (CON-STDLIB). |

## CMD — commands for agents

| ID | Requirement |
|---|---|
| CMD-01 | A batch of changes is applied completely or not at all; a refusal says why, and deleting an element needs a confirmation. |

## AGT — reading by agents (0.4.0, ADR-032)

| ID | Requirement |
|---|---|
| AGT-01 | A derived index of the model can be built; it lives next to the model outside git, is never a source of truth, and deleting it loses nothing. |
| AGT-02 | The index is rebuilt when the model file, its AI labels file, the index schema or the tool version changed, and not otherwise; a reader never sees a half-built index. |
| AGT-03 | An agent can run a SQL query on the index; anything that would write, attach another database or change the schema is refused. |
| AGT-04 | Query output is capped in rows and cell length (configurable per call and by environment; defaults 50 rows, 200 characters), says how much was left out, and is available as text or JSON. |
| AGT-05 | The index describes its own tables and columns, and carries the model's configuration with its descriptions. |
| AGT-06 | The index works without full-text search when the Python build lacks it, and says which search it has. |

## AIL — AI labels (0.4.x, ADR-034, ADR-035)

| ID | Requirement |
|---|---|
| AIL-01 | A project can keep a controlled vocabulary of concepts and per-element labels in a second file next to the model, signed like the model; without that file the tool works as before. |
| AIL-02 | Labels are keyed by the element's content (type, topic, notes, fields); an element whose content changed, or whose labels were retired or redefined, shows its labels as stale until relabelled. |
| AIL-03 | Labels, vocabulary, rules and findings change only through one checked write path: a label must be in the active vocabulary and allowed by the rules; vocabulary, rules and findings change only by an administrator. |
| AIL-04 | The tool gives an agent work packets (elements to label with light neighbours; material for vocabulary work) and never calls a language model itself. |
| AIL-05 | The index carries the vocabulary and the labels with their staleness; labels are never used for validation, coverage, locks or any decision. |
| AIL-06 | The commit check and the audit verify the AI file's stamp and that only administrators changed vocabulary, rules and findings. |
| AIL-07 | Parallel labelling on two branches merges without a person; only both sides changing the same vocabulary key at the same version is a conflict. |
| AIL-08 | Every AI operation is recorded in an append-only log that the tool never reads to decide anything. |
| AIL-09 | An agent can review the specs concept by concept and record findings (ADR-036): each finding quotes the specs as evidence, a dismissed finding is never accepted again, and the model is never changed by a review. |
| AIL-10 | The tool's own output leads an agent to the labels: one query gives everything about a subject, narrower concepts included, and `ai status` and `sql --schema` say so. |
| AIL-11 | The editor shows the AI layer of the selected element, read-only, in a tab beside the properties: labels with their definitions, state with the reasons when stale, signer, AI model, rules and open findings; otherwise totals and concepts (ADR-044). |
| AIL-12 | In the editor a click on a concept lists its elements and those of its narrower concepts as a search. |
| AIL-13 | Without an AI file the editor has no such tab; an AI file that is unreadable or changed outside the tool is reported in the tab and does not disturb the rest of the editor. |

## REF — references from code (0.8.0, ADR-046)

| ID | Requirement |
|---|---|
| REF-01 | `sg.py refs` finds the labels (or ids) written after the marker `specgraph:` in a code tree given apart from the model, in any language; text without the marker is never a reference; `refs <label>` lists where one element is mentioned. |
| REF-02 | `refs --check` fails on a word that names no element, a marker without labels, or a rejected or deprecated element, and names the model it used (path, commit, date); a model with a broken stamp is refused. |
| REF-03 | `refs --check --staged` checks only the staged files, read from the Git index, and never writes the index. |
| REF-04 | The settings of a code tree are in `specgraph-refs.json` (model, paths, tests, exclude), overridden by flags; an entry of `tests` is a folder or, from 0.9.0, a pattern such as `**/*_test.go` (ADR-047 §10); only those paths are read, hidden, binary and large files are skipped, no link is followed and nothing goes over the network. |
| REF-05 | The output of `refs` is capped like `sql` and says what was left out; its exit code counts every finding. |
| REF-06 | A full `refs` writes `code_refs` and `code_refs_source` (code folder, commit, time) into the index. |
| REF-07 | `install-hooks --code` installs `refs --check --staged` in a code repository's pre-commit hook, beside the model's own hook where there is one. |
| REF-08 | A full `refs` lists the elements a coverage rule covered by markers applies to that no marker of the required kind names; at level `report` the exit code is unchanged, at level `gate` `refs --check` exits 1; `--staged` ignores such rules (ADR-047). *From 0.9.0.* |

## TPL — templates (0.10.0, ADR-048)

| ID | Requirement |
|---|---|
| TPL-01 | A template file is read and checked in full before anything uses it; a wrong template is refused with every problem listed, and a value of a wrong type, or input nested too deeply, gives a problem, never a crash. |
| TPL-02 | `template list` shows the bundled templates; `template show` gives a template's header, parts, rules and how its configuration meets the model; a bundled id wins over a file of that name. |
| TPL-03 | `template import` adds the chosen parts as one signed change of existing operations, stamped `template.import <id>`, with `--parts`, `--into` and `--dry-run`; every item gets a new id; items whose type or ends are not imported are left out and reported; a folder comes in when anything chosen lies in it. |
| TPL-04 | An import reuses a configuration key the model has, never overwrites it, and reports how it differs; `--map KEY=OTHER` imports a key under another one. |
| TPL-05 | A template's rules are imported only when named with `--rules`, at level report; `show` and `--dry-run` give the violations each would report. |
| TPL-06 | `template preview` opens the whole template in the read-only viewer, as a temporary unsigned model outside the repository that never reaches the user's model. |
| TPL-07 | The bundled templates are built by `templates/build_templates.py` and stored; each imports alone into a default, a minimal and an example model; shared definitions and shared terms are identical. |
| TPL-08..12 | The bundled templates IBIS (with a worked example), SDK terminology (with open design questions), Business, Economics and Knowledge. |
| TPL-13 | Every bundled template gathers its diagrams in a folder `Diagrams`: a worked example with every type and link type and its diagram, and a concept map of each glossary section, read from top to bottom. |

## IDs with no recorded meaning

`USE-03`, `USE-04` and `DOC-01`..`DOC-04` are mentioned in `docs/REQUIREMENTS-COVERAGE.md` and
ADR-002 as documents or constraints that tests cannot check. Nothing in the repository says what
they required, so they are not restated here. ADR-002 lists the constraints that shaped the
design (start from a Python script, nothing non-Python to install, no licence risk).
