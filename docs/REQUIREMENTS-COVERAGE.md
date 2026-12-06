# Requirement → test

`core` = tests/test_core.py, `integ` = tests/test_integrity.py, `changes` = tests/test_changes.py,
`example` = tests/test_example.py, `descriptions` = tests/test_descriptions.py, `index` = tests/test_index.py, `sql` = tests/test_sql.py, `ai` = tests/test_ai.py, `models` = tests/test_models.py, `inner` = tests/test_inner.py, `refs` = tests/test_refs.py, `gates` = tests/test_gates.py, `templates` = tests/test_templates.py, `ui` = tests/test_ui.py and `views` = tests/test_ui_views.py (browser). What each requirement says: `docs/REQUIREMENTS.md`.

| Requirement | Covered by |
|---|---|
| STO-01, STO-02 | core `test_sto01_02_*` |
| STO-03 | core `test_sto03_*` |
| STO-04 | integ `test_sto04_hst01_*` |
| STO-05 | core `test_sto05_*` (any branch, old `settings.branch` ignored, no finding in the commit check) |
| STO-06 | integ `test_sto06_parallel_*`, `test_sto06_same_field_*`, `test_merge3_*`, `test_merge_without_driver_*` |
| STO-07 | core `test_sto07_*`; integ server test (stale base → 409) |
| STO-08 | integ `test_int03_sto08_*`; docs/FORMAT.md |
| STO-09 | gates `test_sto09_*` (reads 1 to 4; a version-3 file upgraded on its first change; no change in behaviour; merge of versions 3 and 4 without conflict; a reader of 1 to 3 refuses version 4) |
| ELM-01, ELM-02, ELM-04 | core `test_elm01_02_04_*` |
| ELM-03 | core `test_elm03_*`; integ `test_sto06_parallel_*` |
| ELM-05 | core `test_elm05_dgm03_*`; ui |
| ELM-06 | core `test_elm06_*`, `test_cli_delete_requires_confirmation`; ui (dialog shows usage) |
| ELM-07 | core `test_elm07_*` (generated and hand-typed labels, back to the old type, label given wins, no type change keeps it); ui `test_elm07_*` (properties, tree, diagram) |
| FLD-01, FLD-02 | core `test_fld01_02_*`; ui (tree) |
| FLD-03 | changes `test_fld03_*` (3 tests: order per folder and kind, locks, merge); ui `test_tree_order_*` (drag before/after, into another folder, top-level folders) |
| DGM-01, DGM-03 | core `test_elm05_dgm03_*` |
| DGM-02 | ui (place, move, link by dragging). Resize is implemented but has no automated test |
| DGM-04 | core `test_dgm04_*`; ui (override + bend by double-click) |
| DGM-05, DGM-06 | ui (stereotype marker, status pill, link stroke/dash asserted) |
| DGM-07 | ui (links appear from the model) |
| DGM-08 | ui (SVG and PNG download from the Export menu); ui `test_dgm08_14_*` (clipboard holds a PNG; PNG of a very large diagram is scaled down, not refused) |
| DGM-09..11 | ui `test_dgm09_10_*` (Ctrl+click on and off, Shift+drag rectangle, group move with a bend point and a link to an outside node redrawn mid-drag, one undo step, two alignments through the Align submenu, all six shortcuts, two buttons in the properties). *Delete* on a selection, the alignment buttons in the properties) |
| DGM-09 (Shift+click), USE-11, USE-12 | ui `test_dgm09_use11_12_*` (Shift+click on and off; mark on the diagram with the notes as tooltip and in the tree, appears with notes, not for blank notes; icon link served as SVG) |
| DGM-12 | ui `test_dgm12_*` (default 20/on, snap grid replaces the plain dots, move, group move keeps spacing, resize, drop from the tree, kept after a reload, off = no rounding). Placing from the context menu and *Place on current diagram* have no automated test |
| DGM-13 | ui `test_dgm13_*` (one box per node, a click centres that node, dragging the box moves it and the view, the model is unchanged, hidden and remembered after a reload) |
| DGM-14 | ui `test_dgm08_14_*` (Fit of a 30000-pixel-wide diagram shows every node at under 5%, no snap dots there, the wheel stops at 2%) |
| DGM-15 | ui `test_dgm15_*` (topic change resizes on all three diagrams in one undo step, shorter text shrinks the height, dragged width, new element, switched off: no resizing and portrait allowed by hand, Fit to text for one and for a selection). A type or label change resizes through the same code path and has no own test |
| DGM-09 (Ctrl+A), DGM-14 (overview), DGM-15 (badges, switching on) | ui `test_dgm16_*` (label clear of two badges and of one badge after Fit to text, Fit leaves the overview free, Ctrl+A, switching Auto size on fits only the selection) |
| USE-13 | ui `test_use13_*` (Ctrl and Shift on rows, an element not on the diagram, removal, the diagram adding its own, plain click resets; a selection dragged onto the diagram, into a folder, before an element) |
| DGM-16 | inner `test_dgm16_*` (place, move, resize, remove; itself, twice, missing, both or no argument; delete and undo; locks; a missing diagram warns and can be removed; malformed; merge; index); views `test_dgm16_*` (drop, click, double-click, resize, move and align with an element, overview, image, remove, delete). That 0.4.0 keeps the boxes was tried by hand with its code |
| DGM-17 | inner `test_dgm17_*` (set, remove, bad values); views `test_dgm17_*` (default, set, default again, overview, a hand-edited colour, all box sizes). Which drawing it is has no test |
| DGM-18 | views `test_dgm18_*` (behind by default, the switch, kept after a reload, Ctrl+E both ways, not while typing, the SVG image follows the screen, the model is unchanged) |
| USE-14 | views `test_use14_*` (four changes at once on a slowed server, undo behind a change, a drag and a text in between; an outside change refuses the waiting ones together) |
| USE-15 | views `test_use15_*` (drag, keys, commands, dialogs, buttons; kept after a reload) |
| USE-16 | views `test_use16_*` (button, and leaving the browser's full screen) |
| USE-17 | views `test_use17_*`; for a diagram `test_dgm16_*` |
| SRC-06 | views `test_src06_*` (80% and another percentage kept, links, image, nothing found, closing the results). The overview has no test |
| SRC-07 | views `test_src07_*` (button, Esc, × of the results, empty search, another panel) |
| SRC-08 | views `test_src08_*` (groups, counts, folding, six orders, kept after a reload) |
| SRC-09 | inner `test_src09_*` (name, id, filters, folder); views `test_dgm17_src09_*` (group, open, fading, type filter) |
| USE-19 | integ `test_use19_*` (an agent that must not be asked, an unregistered key, outside git, every change refused, bytes kept, hand-edited, unreadable); views `test_use19_*` (switch, banner, a page that skips its own check) |
| USE-20 | views `test_use20_*` (waiting change, typed text, read-only, no answer, question on closing) |
| USE-21 | views `test_use21_*` (each on and off, while typing, after a reload, the mouse, Align keys). The browser's tab switching with Ctrl+1 was not tried in a window with several tabs |
| LNK-01..03 | core `test_lnk01_02_03_*` |
| TRC-01..03 | core `test_trc01_02_03_*`; ui |
| TRC-04 | core `test_trc04_matrix`, impact in `test_trc01_*`; ui |
| TRC-05 | core `test_trc05_*` |
| TRC-06 | verification `test_trc06_*` (match, `null` for not set, no filter, two fields and boolean, 7 wrong filters, removing a used field or option, moving the rule to another type, index, kept by older tools); views `test_trc06_*` (set and clear in the dialog) |
| TRC-07 | gates `test_trc07_*` (a new rule is `link`, `report`; a code rule has no link fields; cover and level checked; `validate` skips code rules; index columns and `coverage_scope`); views `test_trc07_*` (*Covered by* and *Level* in the dialog) |
| TRC-08 | gates `test_trc08_*` (a status change, a link delete, a field change, a type change and a test delete refused, each fixed by the new link first; a batch checked at its end; unrelated change allowed; turning a gate on lists the violators; relaxing allowed; administrators only; code rules never stop a model change; validate and index mark gates); views `test_trc08_*` (Check marks GATE, the refusal is shown) |
| CFG-01, CFG-02, CFG-05 | core `test_cfg01_*`; ui (new link type in the dialog); views `test_cfg01_*` (the dialog is resized and keeps its size) |
| CFG-03 | core `test_cfg03_*`; ui. Status transitions (MAY) not built |
| CFG-04 | core `test_cfg04_*` |
| CFG-06 | core `test_cfg06_*` |
| CFG-07 | core `test_cfg07_*` |
| CFG-08 | core `test_cfg08_*` |
| CFG-09 | descriptions `test_cfg09_*` (6 tests: defaults, new entries, validation, v2 upgrade, merge of v2 and v3); ui (description typed in the configuration dialog, saved and shown as tooltip) |
| CFG-10 | verification `test_cfg10_*` (new model, existing model unchanged, values and the link type's limits) |
| CFG-11 | verification `test_cfg11_*` (blank start, with `--user` and then editable, plain `init` unchanged) |
| AGT-01 | index `test_agt01_*` (6 tests: location and `.gitignore`, content, deleted elements absent, same model same index, hand-edited model indexed with a warning, `sg.py index`) |
| AGT-02 | index `test_agt02_*` (4 tests: rebuilt on model/schema/tool change only, broken file replaced, failed build keeps the old index, a reader holding the old index; on Windows the private copy) |
| AGT-03 | sql `test_agt03_*` (reading queries incl. recursive CTE, pragma functions and FTS; 24 kinds of writing, ATTACH, transactions, pragmas, VACUUM INTO, load_extension and two statements refused with the index unchanged; SQL errors; time limit; stale index rebuilt; warning on a hand-edited model) |
| AGT-04 | sql `test_agt04_*` (text table and footer, 50-row default, `--limit`/env/0, counting ceiling, 200-character cells, `--width`/env/0, NULL and line breaks, JSON shape) |
| AGT-05 | index `test_agt05_*` (configuration with descriptions, every table and column described); sql `test_agt05_*` (`sql --schema`) |
| AGT-06 | index `test_agt06_*` (FTS5 with stemming, accents and field values; build without FTS) |
| AIL-01 | ai `test_ail01_*` (no AI file: as before; file next to the model, signed, canonical; the model untouched) |
| AIL-02 | ai `test_ail02_*` (hash fields; status change keeps labels, content change makes them stale; vocabulary changes stale only what they touch; merge and split) |
| AIL-03 | ai `test_ail03_*` (label checks, rules, idempotent, admin-only vocabulary/rules/gc, one version per batch, gc, hand-edited file refused, `sg.py ai`) |
| AIL-04 | ai `test_ail04_*` (todo: missing/stale only, light links, context once, limit and remaining, neighbours capped at 10, `--label-new`, `--vocab` packet, label and hash prefix, empty labels, files in and out through `sg.py ai`) |
| AIL-05 | ai `test_ail05_*` (index tables with staleness, rebuilt when only the AI file changes; validation ignores labels) |
| AIL-06 | ai `test_ail06_*` (commit check and audit: vocabulary and findings changed by a non-admin, hand-edited file; labels by any user pass; `.gitattributes`) |
| AIL-07 | ai `test_ail07_*` (labels as a cache, vocabulary and rules per key, same key on both sides; two clones labelling in parallel merge through the driver with a signed result and a clean audit; hand-edited side refused; `ai resolve` without the driver) |
| AIL-09 | ai `test_ail09_*` (quoted evidence stored with hashes, index rows, stale after a change, the model untouched; five kinds of refusal; dismissed never back, open duplicates refused, close; admin only; review packet by concept, children, limit and later concepts; merge: dismissal wins) |
| AIL-10 | ai `test_ail10_*` (narrower concepts over two levels, one row per element, stale; `ai status` concepts and hint, `sql --schema` text and examples that run) |
| AIL-11 | ai_view `test_ail11_*` (mark of the file; labels, signer, model; every reason for stale, same elements as `ai todo`; totals as `ai status`; rules and findings; nothing written, token needed; browser: the tab, read once, kept, refreshed; typed text saved when switching) |
| AIL-12 | ai_view `test_ail12_*` (the elements of `v_concepts`, stale marked; retired concepts; browser: search, fading, end) |
| AIL-13 | ai_view `test_ail13_*` (no file; unreadable and damaged files; hand-edited; tab comes and goes; very long words) |
| REF-01 | refs `test_ref01_*` (markers in Python, JS and Markdown with a label and an id; fixture text without the marker; one element's mentions; read only through the index; a full scan of this repository within 5 s). Every test function of this repository carries a marker line, checked by `refs --check` |
| REF-02 | refs `test_ref02_*` (clean code passes; unknown, deprecated, rejected, other words and an empty marker found, the model's path and commit named; broken stamp refused; usage error) |
| REF-03 | refs `test_ref03_*` (only staged changes, the staged text wins over the disk, the index is not written; outside git refused) |
| REF-04 | refs `test_ref04_*` (settings file, flags win; tests as folders or patterns; 5 wrong settings and non-JSON refused; hidden, excluded, linked, binary and large files skipped; no git network command, no remote) |
| REF-05 | refs `test_ref05_*` (50 lines and "+N more", `--limit 0`, `SPECGRAPH_SQL_LIMIT`, `--width`; exit code counts all) |
| REF-06 | refs `test_ref06_*` (`code_refs` rows, NULL element for an unknown label, source folder and commit; `sql` and `--schema`) |
| REF-07 | refs `test_ref07_*` (alone in a code repository: a bad commit is refused and a good one passes; beside the model hook and kept by `install-hooks --force`; a foreign hook is kept) |
| REF-08 | gates `test_ref08_*` (report lists gaps and passes; gate fails; tests, code or either; a new marker closes a gap; `--staged` ignores code rules; `sql` answers the gaps; output unchanged without code rules) |
| TPL-01 | templates `test_tpl01_*` (a valid template; about 30 kinds of wrong content each refused with its message; not JSON; unknown names; bundled file name; huge file; the model form is valid; a folder may hold items of several parts), `test_sec_*` (wrong types anywhere and deep nesting refused, never crashed) |
| TPL-02 | templates `test_tpl02_*` (list with a broken entry; found from any folder; show with clashes and without a model; a wrong template refused; nothing changes), `test_sec_*` (plain text in the terminal; a bundled id is not replaced by a local file) |
| TPL-03 | templates `test_tpl03_*` (dry run changes nothing; one stamp, new ids, no local id left; second tree; `--into` by path; a lock refuses and nothing is written; left-out items reported; `config.put` with a new key; a folder with items of several parts comes with any of them) |
| TPL-04 | templates `test_tpl04_*` (reused and never overwritten, differences reported; `--map` to a new and to an existing key; five wrong maps refused) |
| TPL-05 | templates `test_tpl05_*` (no rule unless chosen; a chosen rule is a report and its violations equal `validate`'s; unknown rule refused) |
| TPL-06 | templates `test_tpl06_*` (every part and rule, no user, no stamp; served read-only from a temporary folder outside the repository and removed; a preview note, not a stamp warning; a wrong template refused) |
| TPL-07 | templates `test_tpl07_*` (stored files match the generator; each template into a default, minimal and example model; examples keep their rules; shared definitions and terms identical; all together in either order; import by id) |
| TPL-08 | templates `test_tpl08_*`, `test_tpl07_a_bundled_template_imports_by_its_id` |
| TPL-09 | templates `test_tpl09_*` |
| TPL-10..12 | templates `test_tpl10_to_12_*` |
| TPL-13 | templates `test_tpl13_*` (one folder Diagrams holding every diagram, no box over another; a concept map of every glossary section with all its terms, `relates to` links with a label, each going downward; a worked example with every type and link type and its diagram; the folder comes with whichever part brings a diagram) |
| AIL-08 | ai `test_ail08_*` (one log line per operation with reason, confidence, model, stamp) |
| SRC-01, SRC-02, SRC-05 | core `test_src01_02_05_*`; ui |
| SRC-03, SRC-04 | ui |
| INT-01 | integ `test_int01_*` |
| INT-02 | integ `test_int02_*` (two tests), `test_adr031_*` (a merge refuses a hand-edited side, driver and `resolve`) |
| INT-03 | integ `test_int03_sto08_*` |
| INT-04 | core `test_int04_*` |
| INT-05 | docs/ADRS.md ADR-003 (a document, not testable) |
| INT-06 | models `test_int06_*` (12 tests: stranger, ordinary user and administrator; one push and two; missing line; locks; unreadable version in between; merge; AI file; `adopt`; `init`; a first version) |
| USR-01, USR-02 | integ `test_usr01_*` |
| LCK-01, LCK-02 | integ `test_lck01_02_*`, (anyone unlocks; the confirmation in CLI and server has no test); ui (bob refused). The unlock dialog in the editor has no automated test |
| LCK-03 | integ `test_lck03_04_*` (data); ui (badge on diagram, tree, properties) |
| LCK-04 | integ `test_lck03_04_*` (owner may link, others refused) |
| LCK-05 | integ `test_lck05_*`, `test_chk03_*` |
| LCK-06 | integ `test_sto06_same_field_*` (two people lock the same folder); ADR-005 |
| CHK-01, CHK-02 | integ `test_chk01_02_*` |
| CHK-03 | integ `test_chk03_*` |
| CHK-04 | integ `test_chk04_*` (whole history, a range with and without a finding, the first commit, `<from>` up to HEAD) |
| CHK-05 | integ `test_chk05_*` (old finding on the remote does not block, new branch, new finding blocks, branch deletion) |
| CHK-06 | models `test_chk06_*` (16 tests: the error for a missing model names the listed ones, the list, commit and push checks of every listed model with its log and AI file, removed lines at commit, merge and push, unlisted and missing models, wildcard lines, old hooks, unlistable paths, AI files of two models merged with their own users, old driver setting refused, `audit --all`) |
| CHK-07 | models `test_chk06_a_line_*`, `test_chk06_a_removed_line_*`, `test_chk06_a_merge_must_keep_*` |
| CHK-08 | models `test_chk06_listed_edited_and_unlisted_*` |
| CHK-09 | gates `test_chk09_*` (`check --staged` and `audit` refuse a change made around the tool; a merge that creates a violation is refused) |
| CMD-01 | core `test_batch_ops_are_atomic`, `test_cli_delete_requires_confirmation` |
| HST-01 | integ `test_sto04_hst01_*` |
| USE-01 | ui |
| USE-02 | integ `test_use02_*` |
| USE-05 | integ `test_use05_*` (no key in ssh-agent, no editor) |
| USE-06 | integ `test_use06_*` (two keys loaded: prove, apply and serve refuse) |
| USE-07 | ui `test_tree_order_*` (context menu). Shift+click on the arrow and the two entries of the tree background menu have no automated test |
| USE-08 | ui `test_tree_order_*` (three lines dragged, size kept after a reload, double-click resets) |
| USE-09 | ui `test_use09_10_*` (diagram opens; folder opens and closes; Ctrl and Alt with sub-folders; two separate clicks as a person makes them) |
| USE-10 | ui `test_use09_10_*` (from the diagram's context menu with a scrolled explorer, from the properties of an element, a diagram and a folder) |
| USE-03, USE-04, DOC-01..04 | documents; not testable |
| DOC-05 | ui `test_sample_model_is_valid`; example `test_doc05_*` (2 tests: the README example builds and is valid, the stored `specmodel.example.json` matches the builder) |
| DOC-06 | integ `test_doc06_*`, `test_use05_*` |
| ADR-016 author and date on every element | changes `test_adr016_*` (5 tests: set on change, untouched otherwise, validation, version-1 upgrade, merge) |
| ADR-017 undo, N steps | changes `test_adr017_*` (3 tests), server part in `test_adr019_*`. Button and Ctrl+Z checked by hand in a browser, no automated ui test |
| ADR-018 deleted elements log | changes `test_adr018_*` (3 tests) |
| ADR-019 confirmation before delete | changes `test_adr019_*` (server); core `test_cli_delete_requires_confirmation`. Pop-ups for folder, configuration entry and user, and the copy-id button, have no automated test |
| Tool version | changes `test_tool_has_a_version` |
| Security review 0.3.0, point 3: colours | ui `test_sec_colours_*` (hand-edited colours and markup in the model: no outside colour in any style or drawing, no script, no outside request) |

Honest notes: the tests were written alongside the code rather than strictly before it. Signing
tests need the real `ssh-keygen` and `ssh-agent`; they start a private agent and skip without them.
The Windows agent service (named pipe) is not exercised by the tests.
