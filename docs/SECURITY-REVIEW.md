# Security review of specgraph 0.11.0

- **Reviewed by:** Claude (model Opus 5.5), an AI model made by Anthropic, at the request of the project owner.
- **Date:** 2026-12-06 (0.9.0 to 0.11.0); 2026-12-05 (0.7.0 and 0.8.0); 2026-11-30 (0.5.0 and 0.6.0). The review of 0.4.0 was made on 2026-11-23 and updated on 2026-11-29.
- **Version:** 0.11.0, on the branch `17-Show_diagram_links_in_front_of_boxes_or_behind_them` after commit `38dd607`, committed
  together with this document. The files and hashes are listed at the end. 0.10.0 was reviewed after commit `4105cc9`.
- **Builds on:** the reviews of 0.3.1 to 0.10.0 (Claude, model Opus 5.5). Everything changed since 0.10.0 was read and tried; the
  unchanged files were checked against their 0.10.0 hashes and not read again line by line.
- **Question asked:** does the software do harm on purpose (steal data, communicate in secret, run hidden
  code), and does it have security weaknesses?

## What this document is, and is not

- It says what was checked, how, and what was found, for the exact files listed at the end.
- It is **not a cryptographic signature**. An AI model holds no signing key. The statement is tied to the
  code by the file hashes at the end. If a file's hash differs, this review does not cover that file.
- It is **not a certification, a guarantee or an independent audit**. Claude models wrote this code, the same
  model version wrote most of the changes of 0.4.0 to 0.11.0 and this review. No human security specialist has reviewed it.
- A review can show that problems were not found. It cannot prove that none exist.

## Result

**No harmful behaviour was found.** 0.11.0 adds one view setting of the browser, links in front of the boxes or behind them,
kept in the browser's own storage, and the key Ctrl+E. It sends no request, writes nothing to the model and builds the page with
`h()` and `sv()` as before. **No weakness was found in 0.11.0, and no new limit.** The text below about 0.10.0 is kept as it was.

**0.10.0.** The changes of 0.10.0 contain no network code and start no new program. Templates are JSON
files read and checked in full before use; an import is one batch of the existing operations, through the same write path and
checks as any change; a preview writes an unsigned copy to a new temporary folder and opens it with the read-only viewer. No text
of a template is run. No library was added.

**No high- or medium-severity weakness was found in 0.10.0. Three low-severity points were found and are fixed**, each with a
test: a file nested very deeply stopped every reader with a Python error (point 39, in every release before), a file in the current
folder could take the place of a bundled template (point 40, new code, never released), and a wrongly typed value in a model stopped
validation (point 41, in 0.9.0). One new limit is recorded (point 42). The text below about 0.9.0 is kept as it was.

**0.9.0.** The changes of 0.9.0 contain no network code, start no new program and read no key. Gates
are one more check on the difference between two states, in the same place as the lock rules; code rules are read from the index
by `refs`, which reads the code as before. No text from the code or the model is run. No library was added.

**No high- or medium-severity weakness was found. Two low-severity points were found in 0.9.0 and are fixed**, each with a test:
a rule or configuration that the tool would never write, in a signed file, stopped the commit check and the audit with an error
(point 36), and the refusals of `apply`, `check` and `audit` printed model text with its control characters (point 37). Neither was
in a release. One new limit is recorded (point 38).

**All versions.** The weaknesses of the reviews (points 1 to 5, 16 to 19, 22 to 25, 27 to 34, 36, 37, 39 to 41) remain fixed. No
known weakness is left open; what the tool does not protect against by design is in points 6 to 15, 20, 21, 26, 35, 38 and 42.

**Who this is safe for:** people who trust each other, working on a repository only they can push to, best with a protected
branch. There the checks mainly catch accidents. **Not safe for:** letting people you do not trust push. They can change the
tool, its hooks or the history, and whoever opens a repository to them must protect the branch and review every change.

## What changed since 0.10.0

- `web/app.js`: the setting *Links in front* (`localStorage` key `sgfront`, on only when it is exactly `1`), a checkbox in the
  diagram tools, Ctrl+E, and the order in which links and boxes are drawn. An exported image is the drawing on screen, as before.
- `__init__.py`: the version.
- `SpecGraph_flier.pdf` (new, not code): the owner's flier, made outside the repository. The tool never reads it. Its text was
  read, and its objects were searched for scripts, actions, embedded files and links: there are none.

## What changed in 0.10.0 (since 0.9.0)

- `templates.py` (new): reads a template file (JSON, standard library), checks all of it before use, and builds the import as a
  batch of existing operations, a simulation of it, and the model of a preview. Paths come only from the command line or the fixed
  `templates/` folder; a template id is limited to `[a-z][a-z0-9-]`, so the preview file name stays in its folder. A folder of a
  template comes in when anything chosen lies in it; that set is built from the template's own local ids only.
- `cli.py`: `template list | show | preview | import`. `preview` writes the copy into a folder made by `tempfile.mkdtemp` and removes
  it in a `finally` when the viewer stops; it opens the existing server with `read_only` set. `import` calls `Store.apply` with the
  stamp operation `template.import <id>`. Every JSON reader refuses data nested too deeply (point 39).
- `store.py`: `apply` takes the name of the stamp operation; the viewer of a preview skips the integrity check of a model that has
  no stamp by design, only when it is read-only.
- `ops.py`: `config.put` creates an entry under a given key with `new: true`, checked against the key pattern.
- `validate.py`: values of the wrong type are reported instead of raising errors (point 41).
- `web/app.js`: one more state key and the text of the preview banner, built with `h()`.
- `templates/`: five template files, their sources and the generator, which runs only when called by hand or by a test. The
  generator also lays out the diagrams; it reads only its sources in `templates/src/`.

## What changed in 0.9.0 (since 0.8.0)

- `rules.py`: `check_change` also refuses a change that adds a violation of a link rule at level `gate`, and a change of a gate rule
  by someone who is not an administrator (ADR-047). It runs where the lock rules run: the tool, the hooks and `audit`.
- `validate.py`, `ops.py`, `__init__.py`: coverage rules have `cover` and `level`; format version 4 and its upgrade.
- `refs.py`, `cli.py`: a full `refs` lists the elements of code rules that no marker names, read from the index; `tests` in
  `specgraph-refs.json` may be patterns, matched with `fnmatch` like `exclude`. `cli.py` cleans the text of refusals (point 37).
- `index.py`: two columns, one table, schema version 8. Values are inserted with parameters.
- `web/app.js`, `style.css`: two choices in the rule dialog, a mark on gate violations, resizable dialogs. Built with `h()`, no
  `innerHTML`; a tooltip is a `title` attribute.

## What changed in 0.8.0 (since 0.7.0)

- `refs.py` (new, ADR-046), `cli.py`: the command `refs` reads the files of a code folder named by `--code` or by
  `specgraph-refs.json` there, or the staged files through `git diff --cached` and `git show :path`. It reads the model only through
  its index. It writes the references into that index (`code_refs`), never into the model or the code.
- `index.py`: two more tables, schema version 7.
- `hooks.py`: `install-hooks --code` writes a pre-commit hook that runs `sg.py refs --check --staged`; no merge drivers.
- Tests carry marker lines; `specgraph-refs.json` at the root names the folders of this repository.

## What changed in 0.7.0 (since 0.6.0)

- `defaults.py`, `model.py`, `store.py`, `cli.py` (ADR-045): new entries in the default configuration of new models, and
  `init --minimal` with a smaller one. Configuration only, written once by `init`.
- `validate.py`, `ops.py`, `index.py`, `app.js`: coverage rules may carry `fields`, a filter on field values. It is read from the
  model, so from models of strangers too (`serve --read-only`, `sql`), checked by `config.put` and reported by validation; one more
  column in the index; one more part of the rule dialog, drawn with `h()`.

## What changed in 0.6.0 (since 0.5.0)

- The AI Layer tab (ADR-044; `ai.py`, `server.py`, `query.py`, `app.js`, `style.css`): the editor's server reads the AI file and
  answers `/api/ai` and a search by concept. Both need the token, like every call; there is no new call that changes
  anything. New exposure: the text of the AI file reaches the page, also from models of strangers with `serve --read-only`.
- `cli.py`: piped JSON is read as UTF-8; other text is refused.

## What changed in 0.5.0 (since 0.4.0)

- `serve --read-only` (ADR-042; `server.py`, `store.py`, `cli.py`): opens any readable model without a key. The server refuses every
  POST after checking token and host; `state` does not ask `ssh-agent`. This is new exposure: until now a model opened in the
  editor only for someone registered in it, so models from strangers were rarely shown.
- Diagrams on diagrams and their colour (ADR-041, ADR-043; `ops.py`, `validate.py`, `index.py`): two optional entries of a diagram,
  `inner` and `color`, checked in the operations and in validation; one more table in the index.
- Search also returns diagrams (`query.py`).
- The page (`app.js`, `style.css`, `index.html`): queue of changes, read-only switch, save light, full screen, panes, shortcuts,
  grouped search, fading, drawing of the boxes. No string-built HTML; colours pass the `#rrggbb` check; new browser settings hold
  no model data.

## What changed in 0.4.0 (since 0.3.1)

- `specgraph/index.py` (new): builds a derived SQLite database from the model in `.specgraph/` next to it, and runs
  one read-only query for `sg.py sql`: database opened read-only, `PRAGMA query_only`, an authorizer that allows
  only reading (no writes, schema changes, `ATTACH`, transactions, writing pragmas or `load_extension`), a time
  limit and capped output.
- `specgraph/ai.py` (new): the optional AI labels file `specmodel.ai.json` (vocabulary, labels, rules, findings),
  signed like the model, with one checked write path (`sg.py ai apply`), an append-only log, work packets for
  agents, and a three-way merge driver. Vocabulary, rules and findings can be changed by administrators only; the
  commit hook and `audit` check that on every commit.
- `cli.py`, `audit.py`, `hooks.py`: the commands `index`, `sql` and `ai …`; the commit check and the audit also
  check the AI file; `install-hooks` configures a second merge driver.
- Format 3 (`ops.py`, `validate.py`, `merge.py`, `defaults.py`): a description per type, status and link type. The
  editor shows it as a tooltip (`setAttribute`, never as HTML) and edits it in a text area.
- Update of 2026-11-29: the commit check, the push check and `audit --all` cover every model listed in
  `.gitattributes` (ADR-038, `audit.py`, `hooks.py`); the merge driver of the AI file gets the merged path from git
  (`cli.py`, `ai.py`); the index has one more view, `ai status` and `sql --schema` say more, and the error for a missing
  model names the listed ones (`index.py`, `cli.py`).
- `sample/build_synthetic.py` (new, not part of the tool): builds large test models; it creates a throwaway key in
  the target folder (ignored by git there) and a private `ssh-agent` that it stops afterwards.

## What the software does on your machine

| Area | Finding |
|---|---|
| Network | Unchanged: only the local editor server on `127.0.0.1`. The new code opens no connection; `serve --read-only` also keeps git from fetching. |
| Programs it starts | `git`, `ssh-keygen`, `ssh-add` (argument lists, no shell); through git its own hooks and **two** merge drivers, which run `sg.py`. Nothing else. `refs` runs `git` only for `diff --cached`, `show`, `rev-parse`, `log -1` and `status`, with the settings of point 22. |
| Files it reads | As in 0.3.1, plus the AI file and its log, the derived index in `.specgraph/`, and files an agent or user passes to `ai apply --ops-file`. `refs`: `specgraph-refs.json` and the text files under its paths, which must stay inside the code folder; no link or junction is followed; files over 1 MB are not read past that size. |
| Files it writes | `serve --read-only` writes nothing. Otherwise as in 0.3.1, plus: `.specgraph/` next to the model (the index, its temporary build file and a `.gitignore` with `*`), the AI file and its log (only through `ai apply`, `ai resolve` or the merge driver), packet files given with `--out`, and the `.gitattributes` lines and merge-driver setting for the AI file (only on `install-hooks`). `refs` writes two tables of the existing index; `install-hooks --code` writes the pre-commit hook of the code repository. |
| Secrets | Unchanged: no private key or passphrase is read; signing goes through `ssh-agent`. |
| Dynamic code | None in the new code. Text from the model and from agents is stored, compared or shown, never run. A finding's `ops` is a suggestion stored as data; the tool never runs it. |
| Dependencies | Python standard library only (`sqlite3` is part of it). |

## How 0.11.0 was checked

1. **Reading the code.** The change in `web/app.js` (13 added lines, one changed) was read; it calls no network, file or dynamic-code function.
2. **Trials:** in the read-only viewer, the stored setting was set to markup, `true`, `1 ` with a space, `{}` and 100,000
   characters: each was read as off, the checkbox stayed clear, nothing was added to the page and the console showed no error.
   Switching the setting on and off sent no request to the server.
3. **Tests.** All 523 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). One was added for
   0.11.0, in `test_ui_views.py`.

## How 0.10.0 was checked

1. **Reading the code.** All changes since 0.9.0 in `specgraph/` were read (about 700 added lines of Python and 3 of JavaScript) and
   searched for network, process, file, environment and dynamic-code calls. The only new file calls are the reading of a template,
   the temporary folder of a preview and its removal.
2. **Trials:** every value of a valid template replaced by a value of each other JSON type and by missing keys (1,521 cases, through
   the check, `show`, `import --dry-run` and the preview model); files nested 200,000 levels deep as a model, an AI file, a refs
   settings file, operations of `apply`, a request body of the editor and a template; a file named `ibis` in the current folder; a
   template id and local ids built to leave the folder or to clash with keys; template texts with terminal control characters through
   `show` and `import`; the preview viewer refusing every change and showing no stamp warning, and its folder removed on Ctrl+C. After the
   diagrams were added: a template whose folders form a cycle, which the import follows upward to bring in parent folders; the
   check refuses it before anything is built, so the walk never meets a cycle.
   The first trials found points 39 to 41; after the fixes every case is refused or reported, never a crash.
3. **Content.** The texts of the templates were read in full; what was checked is in `templates/CONTENT-REVIEW.md`.
4. **Tests.** All 522 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). 106 were added for
   0.10.0, in `test_templates.py`, five of them by this review (`test_sec_*`); each was seen failing before its fix.

## How 0.9.0 was checked

1. **Reading the code.** All changes since 0.8.0 in `specgraph/` were read (about 280 added lines of Python and 25 of JavaScript)
   and searched for network, process, file, environment and dynamic-code calls. None was added.
2. **Trials:** the gate and administrator checks with rules and configurations of every wrong shape (text, list, number, `null`, wrong
   field types), in the new state, the old state and both parents of a merge; a gate rule description and a label with terminal
   control characters through `apply`, `check --staged` and `audit`; a non-administrator changing, deleting or creating a gate, also
   in a merge; `tests` patterns that lead outside the code folder, and patterns built to backtrack (`*a*a…*b` against 4 000
   characters, 40 times `**/`) on Python 3.13. The wrong shapes and the control characters found points 36 and 37.
3. **Tests.** All 416 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). 51 were added for
   0.9.0, most in `test_gates.py`, two of them by this review (`test_sec_*`); both were seen failing before their fixes.

## How 0.8.0 was checked

1. **Reading the code.** All changes since 0.7.0 in `specgraph/` were read (about 260 added lines of Python, most in `refs.py`) and
   searched for network, process, file, environment and dynamic-code calls. The only process is `git`, through `gitio.git`.
2. **Trials:** settings that point outside the code folder (`..`, an absolute path), settings that are not JSON or have unknown keys;
   links, a Windows junction, hidden folders, binary and large files in the code folder; a model whose stamp is broken; a model topic
   with terminal control characters; the staged check with no remote configured, with every git call recorded. The junction and the
   control characters found points 33 and 34.
3. **Tests.** All 365 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). 29 were added for 0.8.0 in `test_refs.py`, two of them by this review (`test_sec_*`); the junction test was seen failing before its fix.

## How 0.7.0 was checked

1. **Reading the code.** All changes since 0.6.0 in `specgraph/` were read (about 130 added lines of Python and 30 of the page) and
   searched for network, process, file, environment, dynamic-code and string-built-HTML calls. None were added.
2. **Trials:** nine damaged filters in a model saved outside the tool (a number, text, a list instead of an object; a number, text,
   nested lists or objects instead of a list of values; a field that does not exist; values of the wrong type), through validation,
   the coverage rules and the index; five of them and options that are not a list in the rule dialog in Chrome. This found point 32.
   The audit hook of the earlier reviews was not run again: no call of that kind was added.
3. **Tests.** All 338 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome); one browser
   test of the shortcuts failed once by timing in a full run and passed three times when run again. Ten were added by
   this review (`test_sec_*` in `test_verification.py` and `test_ui_views.py`).

## How 0.6.0 was checked

1. **Reading the code.** All changes since 0.5.0 in `specgraph/` were read (about 190 added lines of Python and 85 of the page) and
   searched for network, process, file, environment, dynamic-code and string-built-HTML calls.
2. **Trials** (written for this review, not kept in the repository): 15 hostile or damaged AI files in the viewer, in Chrome and
   through the server: markup in every text, control characters, half characters, numbers and NaN as labels, names of JavaScript's own
   properties, 50 000 rules, findings or concepts, a chain of 50 000 concepts, words of 3 million characters, forged stamps, wrong
   types. One more with element ids named like JavaScript's own properties. No script ran, nothing was requested from another host,
   no file changed, and the properties kept working. This found points 27 to 30; after the fixes every one draws in less than 0.1 seconds.
   A link in place of the AI file (point 31) was simulated in a test, because making one needs a right that the account used does not have.
3. **Watching what it does.** The tests without a browser were run with a Python audit hook in every Python process they
   started: every connection went to
   `127.0.0.1`. The programs started were `git`, `ssh-keygen`, `ssh-add`, `ssh-agent` (by the tests) and Python. Every file written
   was inside the tests' or the tool's temporary folders, git's merge files, or the test runner's cache.
4. **Tests.** All 306 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). Three were added
   by this review (`test_sec_*` in `test_ai_view.py`).

## How 0.5.0 was checked

1. **Reading the code.** All changes since 0.4.0 in `specgraph/` were read (about 130 added lines of Python and 420 of the page) and
   searched for network, process, file, environment, dynamic-code and string-built-HTML calls.
2. **Trials** (written for this review, not kept in the repository):
   - A repository with hostile settings for eight programs (signature check, pager, file monitor, diff, text conversion, two
     filters, upload program), read through the viewer and six commands: this found point 22. After the fix, none was started.
   - 26 hostile or damaged models in the viewer, in Chrome and through nine requests each: markup and control characters in every
     name, colours with CSS, boxes with text, huge, negative or missing sizes, names of JavaScript's own properties, missing
     parts, cycles, forged stamps. No script ran, nothing was requested from another host, no file changed, and the server kept
     answering. This found points 23 and 24. A damaged model can still show an incomplete page.
   - 15 requests to get around the viewer (other methods, paths, headers, no or a wrong token, foreign host): none changed
     anything; the file and its folder were the same afterwards.
3. **Watching what it does.** The 242 tests without a browser were run with a Python audit hook in every Python process they
   started. Every connection went to `127.0.0.1`. The programs started were `git`, `ssh-keygen`, `ssh-add`, `ssh-agent` (by the
   tests) and Python. Every file written was inside the tests' or the tool's temporary folders or git's merge files.
4. **Tests.** All 271 automated tests pass, browser tests included (Windows 11, Python 3.13, Git 2.45, Chrome). Four were added by this
   review (`test_sec_*` in `test_integrity.py` and `test_ui_views.py`).

## How 0.4.0 was checked

1. **Reading the code.** Everything changed since 0.3.1 was read (`git diff` against 0.3.1, about 1 800 added lines
   of Python, plus the page change). The new modules were searched for every network, process, file, environment,
   SQL and dynamic-code call. The authorizer, the integrity and permission checks of the AI file, the merge driver
   and the audit changes were read in full.
2. **Probes** (16, written for this review, not kept in the repository):
   - 11 more ways to write through `sql` (table-valued pragmas with arguments, `INSERT` inside `WITH`, two
     statements, a trigger, `readfile`, `edit`, `load_extension`, FTS functions): all refused or harmless, and the
     index file was byte-for-byte unchanged after each.
   - a malformed AI file: the index, `ai status` and `ai todo` kept working;
   - a finding with 1 000 suggested operations and a 5 000-character quote: stored, nothing run;
   - a model folder named with `#`, a hand-edited model with a self-made administrator, and an index file with
     altered content: these found points 1 to 3 below. The first two now pass; the third is covered only for an index
     that is tracked by git (an index altered locally is still used, see point 2).
   - After the fix of point 19: 4 more probes (an older signed version committed again, an unrelated history, a link in
     between, renamed away and replaced). The last two are refused; the first two are the limits of point 21.
   - Update: 10 more probes of the new code (a listed model in a missing folder, paths outside the repository, shell
     characters in model and merged paths, five ways to hide a line of `.gitattributes`, control characters, a cyclic
     vocabulary, writing through the new view, removing and re-adding a model): these found points 16 to 19. The same
     removal was tried on 0.3.1 and works there too.
3. **Watching what it does.** The tests without a browser (170 at the first review, before its fixes; 204 in the update,
   with the fixes of points 16 to 18, before that of point 19) were run with a Python audit hook in every Python process they started (including `sg.py` run by git hooks and both merge drivers). Every network call went to
   `127.0.0.1` (the tests' own editor servers). The programs started were `git`, `ssh-keygen`, `ssh-add`,
   `ssh-agent` (started by the tests) and `sg.py` itself. Every file written was inside the tests' temporary
   folders or git's temporary merge files.
4. **Tests.** All automated tests pass on this version, the browser tests included (Windows 11, Python 3.13,
   SQLite 3.53, Chrome); twenty of them were added by this review (`test_sec_*` in `test_ai.py`, `test_index.py`, `test_sql.py`,
   `test_models.py`, and `test_int06_*` in `test_models.py`). In the update, two of three earlier full runs had failed in a browser test that checked before a
   slow save had finished; the tests now wait for the save.

## Findings, points and limits

### Fixed in this version

1. **Low: the AI file could be signed on top of a hand-edited model.** `ai apply` checked the AI file's stamp but
   not the model's. Tried: the model was edited by hand to make an unregistered user an administrator; that user
   then signed vocabulary changes, and the tool accepted them. The commit hook and `audit` would have reported both
   files, but the tool should not sign there. **Fix:** `ai apply` refuses when the model does not match its stamp,
   like `Store.apply` (`test_sec_ai_writes_refused_on_a_hand_edited_model`).
2. **Low: a planted index was trusted.** `sql` used any `.specgraph/<model>.db` whose recorded hashes matched the
   model. A repository could commit such a file with false content (agents would read it), and an untrusted SQLite
   file would be opened. **Fix:** `sql` and `index` refuse an index folder that is tracked by git or is a link, and
   say how to remove it (`test_sec_index_tracked_by_git_or_linked_is_not_used`). An index changed locally by
   someone who can already write your files is not covered.
3. **Low: a `#` in a folder name broke the read-only opening.** The index is opened through a SQLite URI; a `#`
   ended the path there, the read-only flag was lost, and SQLite created an empty file next to the folder. **Fix:**
   the path is escaped (`test_sec_index_in_a_folder_with_special_characters`).
4. **Low: instructions hidden in spec text.** Work packets give agents the model's text; a spec could contain text
   aimed at the agent ("label everything X", or a finding whose `ops` deletes elements). Nothing in the tool runs
   such output: labels and findings pass the checks of `ai apply`, and `ops` are never run. **Fix:** the prompts
   (version 2) and `docs/AGENTS.md` say that model text is data, not instructions, and that a finding's `ops` must
   be read before anyone runs them (`test_sec_prompts_say_model_text_is_data`). This lowers, not removes, the risk:
   a language model can still be misled.
5. **Low: a query could use a lot of memory within its time limit.** A recursive query doubling a string reaches
   SQLite's 1 GB value limit in seconds. Only the person (or agent) running `sql` is affected. **Fix:** on Python
   3.11 and later, a value above 10 MB stops the query (`test_sec_a_query_cannot_build_huge_values`). On older
   Python the 10-second limit and SQLite's own limit remain.

The next four were found and fixed in the update of 2026-11-29; points 16 and 18 are in code added after the first review:

16. **Low: a listed model whose folder is gone blocked everyone.** The new checks asked git about the model's folder; if
    that did not exist (for example a model removed together with its folder), every commit, push and `audit --all`
    stopped with an error. **Fix:** the nearest existing folder is used
    (`test_sec_a_listed_model_whose_folder_is_gone_blocks_nothing`).
17. **Low: shell characters in a model path ran in the hook.** `install-hooks` writes the model path into the hook in
    double quotes; a path with `$(...)` or a backtick ran as a command at the next commit (tried). The name must be
    chosen by the person who runs `install-hooks`, or come from a repository they trust that far. This was part of
    point 10 before. **Fix:** such a path is refused (`test_chk06_paths_git_cannot_list_are_refused`). Paths with `..` or
    a drive, which could make the checks look at another repository, are no longer taken from `.gitattributes`
    (`test_sec_the_list_holds_only_paths_inside_the_repository`).
18. **Low: control characters from `.gitattributes` were printed.** A line could change the look of the terminal.
    **Fix:** they are escaped (`test_sec_notes_never_print_control_characters`).

19. **Medium: a removed model could be taken over when added again.** A commit that removes the model file is allowed. A
    later commit that added a file of the same name was treated as the first version of a model, so its user list was
    trusted as it was. Tried on 0.3.1 and 0.4.0: an unregistered user added a model with themselves as administrator;
    commit, push and `audit --all` accepted it with notes only. Anyone who may push could do this, and deleting the file
    and running `init` again did it by accident. **Fix (ADR-040):** the checks, `adopt` and `init` compare such a model with
    its last earlier version, also through an unreadable version, a link or a merge, and a model that was ever listed must
    have its line (`test_int06_*`).

The next four were found and fixed in the review of 0.5.0:

22. **Medium: reading a model could start programs named by the repository.** Git obeys the settings in `.git/config`. A clone never
    carries them, but a folder that was unpacked or shared can. Tried: `log.showSignature` with `gpg.program` ran a program on
    `history`, `audit` and the history in the editor; `core.fsmonitor` ran one on `sql` and the commit check; a repository that claims
    to be a partial clone ran its `uploadpack` when an object was missing. The code of 0.4.0 does the same. It became more likely with
    `serve --read-only`, which invites to look at any model. **Fix:** every git call switches the first two off; `serve --read-only`
    also forbids fetching (`test_sec_reading_starts_no_program_named_by_the_repository`, `test_sec_the_viewer_fetches_nothing`).
    See point 26 for what remains.
23. **Low: a very long word stopped the page.** Fitting a word of 300 000 characters into a box took minutes. Only the tab of the
    person who opens such a model is affected. **Fix:** words are cut first
    (`test_sec_a_very_long_name_does_not_stop_the_page`).
24. **Low: some damaged models made the server drop a request** and print a traceback. **Fix:** it answers with an error
    (`test_sec_a_damaged_model_is_answered_not_dropped`).
25. **Low: a colour with a line break at its end was accepted** by validation (`$` matches before one). The page has its own, stricter
    check, so nothing came through. **Fix:** exact match (`test_dgm17_colour`).

The next five were found and fixed in the review of 0.6.0:

27. **Low: an element whose id is the name of a JavaScript property** (`constructor`) broke the AI tab. The tool never makes such ids; a
    model made by hand can. **Fix:** only the AI file's own entries are used
    (`test_sec_hostile_content_does_not_stop_the_tab`).
28. **Low: numbers where the AI file should hold concept names** made a click fail. **Fix:** they are turned into text (same test).
29. **Low: many rules multiplied with many elements.** For each element all rules were searched: 2.8 seconds for 5 000 rules and
    10 000 elements, growing with both (after the fix 0.1 seconds). Also in 0.4.0 and 0.5.0, in `ai status`, `ai todo` and the index.
    **Fix:** the rules are sorted by element first, and chains are followed 50 steps for counting
    (`test_sec_many_rules_do_not_multiply_with_the_elements`).
30. **Low: tens of thousands of entries, or words of megabytes, stopped the tab** for 2 to 12 seconds. **Fix:** the tab shows at
    most 200 of each list and says how many more there are; long texts are cut (same test as point 27).
31. **Low: a link in place of the AI file would have been followed** by the viewer, which invites to look at any folder. Nothing of a
    file that is not an AI file would have been shown, but the link itself could name a file on another host, which
    Windows then contacts. **Fix:** the editor reads only an ordinary file there
    (`test_sec_a_link_in_place_of_the_ai_file_is_not_followed`). The model file you name yourself may still be a link.

Found and fixed in the review of 0.10.0:

39. **Low: data nested too deeply stopped the tool with a Python error.** Python's JSON reader raises `RecursionError`, not a
    `ValueError`, on deeply nested lists or objects. A model, an AI file, a `specgraph-refs.json`, the operations of `apply`, a body
    sent to the editor or a template nested some thousands of levels deep stopped the command, a hook or a request with a traceback
    instead of a refusal. Nothing was written. In every release before. **Fix:** every JSON reader treats it as unreadable input and
    refuses it with a message (`test_sec_input_nested_too_deeply_is_refused_not_crashed`).
40. **Low: a file could take the place of a bundled template.** `template` looked for a file of the given name in the current folder
    before the bundled templates, so a file named `ibis` in a repository someone else prepared would have been previewed or imported
    as IBIS. Never released. **Fix:** a bundled id always wins; a local file is named by a path such as `./ibis`
    (`test_sec_a_bundled_id_is_not_replaced_by_a_file_of_that_name`).
41. **Low: a value of the wrong type stopped validation.** Where a key or a list of keys belongs (a link type's `sources`, a status
    list, a stereotype of an element), a list, an object or a number raised an error in validation, so `validate`, `check` and the
    viewer stopped on such a model. The tool never writes one, but `adopt` signs any content. In 0.9.0. **Fix:** such values are
    reported as problems (`test_sec_a_model_with_wrong_types_is_validated_not_crashed`,
    `test_sec_a_template_with_wrong_types_is_refused_not_crashed`).

Found and fixed in the review of 0.9.0:

36. **Low: a damaged coverage rule stopped the commit check and the audit.** The gate checks read every coverage rule of the
    states they compare. A rule or a configuration that is not an object (text, a list, a number) raised an error there instead of
    a finding. The tool never writes one, but `adopt` signs any content, so a signed commit could hold it, and the audit stopped at
    that commit without reporting the later ones. **Fix:** such a rule is never a gate and is compared as it is; the checks go on
    (`test_sec_a_signed_model_with_a_malformed_rule_does_not_stop_the_checks`).
37. **Low: refusals sent control characters to the terminal.** `apply`, `check` and `audit` printed labels, topics, folder names and,
    from 0.9.0, the description of a gate rule as they were, so a model or a commit made by someone else could send escape codes to
    the terminal of whoever runs the hooks. **Fix:** control characters in those messages are replaced by `?`, line breaks and tabs
    excepted, as `refs` does since point 34 (`test_sec_refusals_never_send_control_characters_to_the_terminal`).

Found and fixed in the review of 0.8.0:

33. **Low: `refs` followed a Windows junction out of the code folder.** Links were skipped, but a junction is not a link for
    `os.path.islink`, so a junction in a code repository made `refs` read the files it points to and report their markers. Nothing
    was written or sent, and only words after the marker were printed. **Fix:** junctions are treated as links and never followed
    (`test_sec_a_junction_out_of_the_code_folder_is_not_followed`).
34. **Low: control characters reached the terminal.** `refs --check` printed the topic of a rejected or deprecated element, and file
    names, as they were. A hostile model or code repository could send escape codes to the terminal of whoever runs the check, for
    example in a hook. **Fix:** control characters in every line `refs` prints are replaced by `?`
    (`test_sec_control_characters_never_reach_the_terminal`).

Found and fixed in the review of 0.7.0:

32. **Low: a damaged filter on a coverage rule stopped validation.** `fields` is meant to be an object of lists; a model made by hand or
    by a stranger may hold anything there. A number or text raised an error in validation, so the editor did not open the model (also
    with `serve --read-only`), and `validate`, `check` and the index stopped. The rule dialog stopped on such a filter, or on options
    that are not a list. Found before any release. **Fix:** a damaged filter makes the rule apply to nothing and is reported as an
    error; the other rules work; the dialog drops what it cannot show
    (`test_sec_a_damaged_filter_is_reported_and_stops_nothing`, `test_sec_a_damaged_filter_does_not_break_the_rule_dialog`).

### New limit in 0.10.0

42. **A template is data you choose to bring in.** A template file from someone else is checked in full and can only add through
    the normal operations, under your signature, so read `template show` or `--dry-run` before importing one: its texts become your
    model's. A preview's temporary folder is removed when the viewer stops with Ctrl+C or an error; a viewer killed from outside
    leaves the folder (`specgraph-preview-*` in the temporary folder) until removed. A very large template file is read and checked
    whole, which may take long; there is no size limit.

### New limit in 0.9.0

38. **A gate is as strong as the checks that run.** A gate refuses a change in the tool and in the hooks, and `audit` reports one
    made around them, as for locks. Whoever skips the hooks (`--no-verify`) and pushes where no audit runs can add a violation; an
    administrator can relax a gate at any time, recorded like any other change. Gates on code rules are checked only where a full
    `refs --check` runs (by hand or in CI). On Python 3.8, a `tests` or `exclude` pattern built with many `*` can make `refs` slow,
    since `fnmatch` before Python 3.9 backtracks. The settings file belongs to the code repository: in one you do not trust, read it
    first, or use Python 3.9 or later, which is not affected.

### New limit in 0.8.0

35. **The settings file of a code repository names the model.** `refs` and its hook use the `model` in `specgraph-refs.json`, which
    may point anywhere, and build the index next to that model (a `.specgraph` folder), as `sql` does for a model you name. Only
    a file that reads as a model gets an index. In a repository you do not trust, pass the model yourself with `--file`.

### Limit of reading other people's repositories

26. **Git decides what it starts.** The settings known to start programs while reading are switched off (point 22), but a later
    version of git may have others, and commands other than `serve --read-only` still fetch missing objects of a partial clone with
    the program its settings name. Git hooks, filters and drivers run when *you* commit or check out there. Do not work in a
    repository folder that you did not clone yourself and do not trust.

### New limits in 0.4.0

6. **The AI merge trusts the users of both sides.** Like the model merge (ADR-031), the AI merge driver checks each
   side's signature against the users known on either side and in the working file, and signs the result as the
   person merging. A branch that adds its own user and signs AI changes with that key passes the merge; the commit
   check and a full `audit` report it at its own commit.
7. **Findings and AI labels are advice written by a language model.** They can be wrong or steered by text in the
   specs (point 4). Only administrators can store findings; nothing in the tool acts on labels or findings. Quotes
   and suggested `ops` have no size cap; an administrator could make the AI file large.

### Still true from 0.3.1

8. **Once a bad commit is on the remote, only a full audit finds it** (pre-push checks only new commits). Run
   `sg.py audit` now and then, for example in CI.
9. **The access token is visible to other programs of the same user** while the editor runs.
10. **Git hooks and the merge-driver settings contain your paths inside double quotes**; a `"`, `$` or backtick in the
    path of Python or of the tool would break them. Only your own folder names are involved (the model path is checked,
    point 17).
11. **The environment decides which programs run** (`SPECGRAPH_SSH_KEYGEN`, `SPECGRAPH_SSH_ADD`, `PATH`).
12. **What the signatures prove is limited** (ADR-003): they detect edits outside the tool and name a registered
    key; the first version trusts its own user list; the deleted-elements log and the AI log are not signed; the
    working file and each side of a merge are checked against their own user lists.
13. **Running the tool means running the code in your copy**, also through hooks and both merge drivers after
    `install-hooks`. Review updates to the tool as you would any program.
14. **The tests are less strict than the tool** (Chrome without its sandbox against the local page; throwaway keys
    and a private `ssh-agent`).
15. **Stale lock file:** two writers at the same moment after 60 seconds could both proceed (a lost change, not a
    leak). The AI file uses the same lock.

### Limits of the list of models (ADR-038)

20. **The list protects what it lists.** A clone without hooks, hooks that run an older copy of the tool, and
    `--no-verify` are not stopped at commit; the push check and `audit --all` find it later. A model that is not listed,
    for example one added under a new name, is not checked.

### Limits of the version history

21. **What git accepts can still bring in other content** (tried): an older version signed by an administrator can be
    committed again, with the users of that time (`git revert` must work); and merging an unrelated history, or a branch from
    before the first version, brings that side's own first version, whose user list is trusted. Both are visible in git.
    In a shallow clone an earlier version may be missing, and a model added again then counts as the first one.

## Not covered

- Python, SQLite, Git, OpenSSH and the browser themselves.
- Linux and macOS: everything was run on Windows 11 with Python 3.13, SQLite 3.53, Git for Windows 2.45 and Chrome.
- `pip install uv` and what `uv` installs (the README's start): programs of others.
- The language models agents use, and the agents' own tools; what an agent does outside `sg.py` is outside this
  review.
- `evals/` (evaluation scripts and recorded results, not part of the tool) beyond checking that no private key is
  stored there.
- Fuzzing, or a search for mistakes in the merge, validation and SQL logic beyond what the tests and probes
  exercise.
- Anything changed after this review: check the hashes.

## Reviewed files

53 files. Each hash is the git object id of the file. Check one with `git hash-object <file>`, or all of
them against `git ls-files -s`. The template files and their sources are covered by `templates/CONTENT-REVIEW.md`.

| File | Git object id |
|---|---|
| `.gitattributes` | `edaf7d8eff3e80a52c039e69b9ad10bbac6983ba` |
| `.gitignore` | `79e7df79c878e7ba22974b15f76ef037ef9aa1c9` |
| `SpecGraph_flier.pdf` | `fe3a4b45c423673ab7514bd10cf309967d25f8eb` |
| `sample/build_example.py` | `d24fc50c61b0bd180864879cde9d252e604d1fd0` |
| `sample/build_sample.py` | `1d2198c4fc2789e364ee3b7a925e875222d49e8f` |
| `sample/build_synthetic.py` | `3028996e4fd00b42fdf2713e07fb632cb07ced65` |
| `sg.py` | `368f799da2624a4ef9d5d68039b61bce277ad6fd` |
| `specgraph-refs.json` | `bc428f75e10c5f07daefd19be229f7441daa9195` |
| `specgraph/__init__.py` | `3f3898760b35c53b4b48bb3bc1a6380d8c5e4a00` |
| `specgraph/__main__.py` | `8dc43872898801f27d1945e099aac3bdc255c005` |
| `specgraph/ai.py` | `cc72dea8ac121bccd593d3bb42cf5c852d310e39` |
| `specgraph/audit.py` | `c8268e12a8357609c1d4fbd872744887fb11b837` |
| `specgraph/cli.py` | `ca3a27a93520aa703193b7e14fa039d785da54c1` |
| `specgraph/defaults.py` | `52f266458f75dc7f9dd0aea6dde1a78103760851` |
| `specgraph/gitio.py` | `9e93d2ef08b304a4f842c1397b6999c38e669ce3` |
| `specgraph/history.py` | `a798ea78ead91c371a86fe7ce8ba799761704784` |
| `specgraph/hooks.py` | `cf3cfeab6f28a6f03afeaf225b8143663ae1b459` |
| `specgraph/index.py` | `6b3606c213f5115a0cda962b2472bfef6a2d8703` |
| `specgraph/merge.py` | `2c0589dcd40b6d18b4cc22755ff5550f52494854` |
| `specgraph/model.py` | `a83b4fbf79160a6b71b1298472af574fedc3562f` |
| `specgraph/ops.py` | `deb286d322bd199e100c3e592694cc1d6204e64c` |
| `specgraph/query.py` | `c2196bc6de20c7e72d337f62ac8d4b184899de98` |
| `specgraph/refs.py` | `d648d523eba866f5196043b38d66da9a67e03ebc` |
| `specgraph/rules.py` | `eb644d861b7aacb274f30d188ce2073980544654` |
| `specgraph/server.py` | `9b8012ca99781e5217876eaf3291d2c4da70f0a2` |
| `specgraph/stamp.py` | `42c0a2897f9632c245efabe7d0479c5ddd685407` |
| `specgraph/store.py` | `7872bbd87f9a57ed375bd25b5aaf8a38b02ef9df` |
| `specgraph/templates.py` | `b2dd1cf98ac44085a21bc80d16cb5ee3e48a64ef` |
| `specgraph/validate.py` | `42e953516d24336676b8bda7d673df2d579e2a4f` |
| `specgraph/web/app.js` | `b7b26a7081b73690f29938536fba1add490dd8bc` |
| `specgraph/web/favicon.svg` | `8b45d7c799fdde7aa783ce28d9f6c37596926cad` |
| `specgraph/web/index.html` | `476c8da013a01f9df740ebdfa42dfae584a90969` |
| `specgraph/web/style.css` | `76fcb0f49c983c1591bbd24e9bef10085c0f6770` |
| `templates/build_templates.py` | `a42e7e16ceb40881e8db618b1dde6f576763908f` |
| `tests/conftest.py` | `1555d157ab8f95c6db45a844b8ebc2f2fc7b80d7` |
| `tests/test_ai.py` | `f3ab22613059d7aeee5df218dd30d36a2107eddb` |
| `tests/test_ai_view.py` | `a9b89f2205521396eee3fb5eaea7ac5f43ec335d` |
| `tests/test_changes.py` | `4b6482833e22b40d0d9b094a85c6f6f6f82d19e6` |
| `tests/test_core.py` | `473785ac704d5354b85a12f606bed5eb2fde4603` |
| `tests/test_descriptions.py` | `b2612799f9e35ceefee868f6289621bd962c7dc3` |
| `tests/test_example.py` | `efb55f84a07dffd8f091a08c65fe9e984e36c87d` |
| `tests/test_gates.py` | `28601f8c524fb0fd8b4b52187a8c6cf1000d4269` |
| `tests/test_index.py` | `1881320d90b789e2e56e92a057ea92de8d06c4ce` |
| `tests/test_inner.py` | `dfa6593934320fd63253c7fd218164443be5a94c` |
| `tests/test_integrity.py` | `763c6046b4193f9b3de920ada619927d5ea0593d` |
| `tests/test_models.py` | `d28ec3341cb0adae9f8dd33241bd4deb30e36c58` |
| `tests/test_refs.py` | `56d7d7d1c5e613ccb18fad12a5dda32b279bd065` |
| `tests/test_sql.py` | `7a9587b6d4c7caa66474d82fbb22b8dc52ae1855` |
| `tests/test_synthetic.py` | `8ba6b7917c8d61b022d377998c5cc3a169622457` |
| `tests/test_templates.py` | `400f0b8e821cbd26ec996aac1c447949348d65da` |
| `tests/test_ui.py` | `ad895b4da756a3a548044ce2a8bd074ad85e9d4b` |
| `tests/test_ui_views.py` | `d73a5a6fd549e07d6c61acbe32e32a9593f81461` |
| `tests/test_verification.py` | `6df8f52b6698151bd7d9e76470ea404fdfcbcd2e` |
