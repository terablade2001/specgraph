# User guide

The details behind the [README](../README.md): setup, the editor, working on branches, checks. For AI agents see
[AGENTS.md](AGENTS.md).

Contents: [Setup](#setup-once-per-person-about-two-minutes) · [Daily use](#daily-use) · [Branch workflow](#branch-workflow) ·
[Checks](#checks-no-ci-server) · [Example model](#example-model) · [Tests](#tests)

## Setup (once per person, about two minutes)

Run the commands from the folder that contains `sg.py` (the root of this repository). They work
in Windows cmd, PowerShell and Linux/macOS shells unless marked; do not paste the `#` comments into cmd.

1. **Python 3.13** (3.8+ works). If your default Python is another version or things fail,
   make a project-local environment (the tool itself needs no packages):

   ```
   pip install uv
   python -m uv python install 3.13
   python -m uv venv --python 3.13 .venv
   ```

   Activate it in **every new terminal**: Windows `.venv\Scripts\activate`,
   Linux/macOS `source .venv/bin/activate`. Check `python --version` prints 3.13.
   If `uv` is "not recognized", keep writing `python -m uv …`; no PATH fix needed.
2. **An SSH key, loaded in `ssh-agent`.** Every change is signed with your SSH key, and the
   administrator registers its public half under *Users*. Use the key you already have, or
   create one with a passphrase: `ssh-keygen -t ed25519`. There is nothing to configure and no
   path to point to: the tool asks `ssh-agent` which keys are loaded and uses the one registered
   in the model. It never reads a private key file and never asks for a passphrase.

   Load the key once per terminal session (the full routine is under *Daily use → Starting the
   editor*). On Windows use **Git Bash** (it ships with Git):

   ```
   eval "$(ssh-agent -s)"
   ssh-add
   ```

   `ssh-add` loads `~/.ssh/id_ed25519`; for another key, give its path. Check with `ssh-add -l`.
   (On Linux/macOS the agent usually runs already. Windows cmd/PowerShell also work if the
   *OpenSSH Authentication Agent* service is running.)

   - **No key in the agent, no editor.** `serve` signs a short challenge through the agent
     before it opens and refuses to start if that fails, for example after `ssh-add -D`.
     Every `init`, `apply` and save also signs through the agent.
   - **Protect the key with a passphrase.** A key without one can be used by anyone who can read
     the file. The passphrase is asked only by `ssh-add`.
   - **Exactly one key must be loaded.** With none, or with two or more, the tool refuses to run and
     tells you how many it found. It never picks one for you. Unload all with `ssh-add -D`, then load
     only the key you work with: `ssh-add <path to your key>`.
   - On Windows `ssh-keygen` and `ssh-add` ship with Git for Windows. If not found, set
     `SPECGRAPH_SSH_KEYGEN` / `SPECGRAPH_SSH_ADD` to their full paths
     (usually under `C:\Program Files\Git\usr\bin\`).
3. **Branch.** The tool works on whatever branch is checked out. A new repository needs at least one
   commit first. A branch of its own for the specifications keeps their history apart from the code, for example:

   ```
   git switch -c docs/specifications
   ```

4. **Start the model** (first person only; you become administrator):

   ```
   python sg.py init
   python sg.py install-hooks
   git add specmodel.json .gitattributes
   git commit -m "Start the model"
   ```

   - `init` starts with types for software (B-REQ, U-REQ, FEAT, REQ, ADR, tests, risks, …). A REQ has the field
     *verification* (Test, Analysis, Inspection, Demonstration: how you know it is met), a B-REQ *successCriterion*
     (how you know the goal was reached), and tests *verify* requirements. For anything that is not software, use
     `init --minimal`: the types `ITEM`, `NAMESPACE` and `DOC`, the link types *refines*, *trace* and *relates to*, the six
     statuses and no rules. Everything can be changed later under *Configure*.
   - Your administrator name is your `git config user.name` with spaces turned into dots
     ("Ann Smith" → `Ann.Smith`). Choose another with `init --user NAME`.
   - `whoami` and `serve` fail with "cannot read specmodel.json" until `init` has run.
   - The repository's `.gitattributes` has `* text=auto eol=lf`, so every text file is
     LF on Windows and Linux alike and no "LF will be replaced by CRLF" warning appears.
     Keep that line when you copy the tool into another repository; `install-hooks`
     only adds the `specmodel.json` rule. If a repository already shows the warning,
     add the line, then run `git add --renormalize .` and commit.
   - `install-hooks` stores the path of the Python that ran it: run it with the
     environment active, and again with `--force` if `.venv` is recreated.
5. **Everyone else:** `git pull`, activate Python, run `install-hooks`, then send the
   administrator your **public** key (`.pub` file, never the private one). The
   administrator adds you under *Users*. `python sg.py whoami` shows
   whether you are recognised.

### Setup problems

| You see | Cause and fix |
|---|---|
| `can't open file …\sg.py` | You are not in the folder that contains `sg.py`: `cd` there first |
| `invalid reference: <branch>` | Branch does not exist: `git switch -c <branch>` |
| `no key is loaded in ssh-agent` / `cannot reach ssh-agent` | Start the agent and run `ssh-add` (step 2) |
| `cannot read …specmodel.json` | No model yet: run `init` |
| `cannot prove that you hold the private key` / `signing failed` | The key is not loaded in `ssh-agent`: `ssh-add` it (step 2) |
| `'uv' is not recognized` | Use `python -m uv …` |
| `'source' is not recognized` (cmd) | Windows activate is `.venv\Scripts\activate` |

## Daily use

### Starting the editor

The editor opens only when your SSH key is loaded in `ssh-agent`. Each time you start work:

1. **Open Git Bash** in the repository folder (Windows: right-click the folder → *Open Git Bash here*).
   Use the **same terminal for steps 2 to 5**: the agent is found through variables of that terminal.
2. **Activate Python** (if you use the project `.venv`): `source .venv/Scripts/activate`
   (Linux/macOS: `source .venv/bin/activate`).
3. **Start an agent**, unless one is already running (`ssh-add -l` answers "Could not open a
   connection" when none is):

   ```
   eval "$(ssh-agent -s)"
   ```

4. **Load your key** and type its passphrase when `ssh-add` asks:

   ```
   ssh-add
   ```

   For a key that is not `~/.ssh/id_ed25519`, give its path: `ssh-add ~/.ssh/my_key`.
5. **Check, then start:**

   ```
   ssh-add -l
   python sg.py serve
   ```

   `ssh-add -l` must list your key. Open exactly the link that `serve` prints.

If `serve` stops with `no key is loaded in ssh-agent` or `cannot reach ssh-agent`, repeat steps 3
and 4 in that terminal. A new terminal window has no agent of its own and needs both steps again
(a second Git Bash window does not share the first window's agent).

To lock the tool again: `ssh-add -D` (unloads all keys) or `ssh-agent -k` (stops this agent).
The editor already open keeps running until you stop it, but its next save needs the key again.

Windows without Git Bash: start the *OpenSSH Authentication Agent* service once (Services → Startup
type Automatic), then run `ssh-add` in cmd or PowerShell. That agent is shared by all windows and
survives restarts of the terminal. This path is not covered by the tests.

### Looking at a model without a key

```
python sg.py --file specgraph-model.json serve --read-only
```

Opens any model in the editor for viewing. No SSH key, `ssh-agent` or user is needed, and nothing can be changed.

### Using the editor

Your browser opens the editor (it only listens on your own machine).

- **Left:** folder tree. Right-click a folder for *New REQ / ADR / …*, *New diagram*, *Lock*.
  Drag items between folders. Double-click a diagram to open it, or a folder to open or close it
  (Ctrl+double-click: with all sub-folders, Alt+double-click: close them all).
  - **Find in explorer:** in the right-click menu of an element on a diagram, and as a button in the
    properties of an element, diagram or folder. It opens the folders above the item, selects it and
    scrolls the explorer to it.
  - **Order:** drag an item onto the upper or lower edge of another item of the same kind (folder, diagram,
    element) to put it before or after it; a line shows where it lands. The middle of a folder moves it into
    that folder. The order is saved in the model. New items go to the end of their group.
  - **Collapse / expand:** right-click a folder for *Expand with sub-folders* and *Collapse with sub-folders*,
    or Shift+click its arrow. Right-click the empty part of the tree for all folders at once.
- **Pane sizes:** drag the line between the tree and the diagram, between the diagram and the properties, or
  above the bottom panel. Double-click a line for the default size. The browser remembers the sizes.
- **Middle:** diagrams. Drag elements in from the tree, or right-click the background to create one there.
  Drag to move, corner handle to resize, blue dot to draw a link to another element.
  Double-click a link to add a bend (user-defined routing). *Delete* key removes from the diagram only.
  - **Diagrams on a diagram:** drag a diagram from the tree onto the open diagram. Its box looks like a sheet
    of grid paper; its colour is set in the properties of that diagram. Click it to select that diagram in the tree, double-click it to open it. It is moved, resized,
    aligned and removed like an element, and it has no links.
  - **Several elements:** Ctrl+click and Shift+click work in the tree too, and the tree and the diagram share
    the selection. Drag one selected row to move all of them into a folder, between elements, or onto the
    diagram. In the tree the last selected element is blue and the other selected ones grey-green. Ctrl+A selects all. Ctrl+click or Shift+click elements to add or remove them, or hold Shift and drag a rectangle
    (every element it touches is selected). Drag one of them to move them all; links follow. *Delete*
    removes all of them from the diagram.
  - **Align:** right-click one of the selected elements, then *Align* ▸ *Horizontal* ▸ *Left / Center / Right*
    (Ctrl+Shift+1/2/3) or *Align* ▸ *Vertical* ▸ *Top / Center / Bottom* (Alt+Shift+1/2/3). The properties
    pane has the same six buttons. The last selected element stays where it is (solid outline; the others are
    dashed); after a Shift+drag that is the lowest one. If Alt+Shift switches your keyboard language in
    Windows, use the menu.
  - **Export ▾** in the diagram tools: *SVG file*, *PNG file*, or *Copy image to clipboard* (paste it into a
    document or chat). *Fit* shows the whole diagram, zooming out as far as 2%; so does the mouse wheel.
  - **Auto size** (diagram tools, on by default): elements get the size that shows their whole text, and are
    always wider than tall (width / height above 1.2). It applies when an element is placed, when its topic,
    label or type changes (on every diagram), and while you drag its width. Right-click → *Fit to text* fits
    one element or a selection at any time, for example after a change made by an agent. Switching it on
    fits the selected elements at once. Switch it off for manual sizes of any shape.
  - **Overview:** the small map at the bottom right shows the whole diagram and a box for the part in view.
    Click anywhere in it to look there, or drag the box. *Overview* in the diagram tools hides it.
  - **Links in front:** links are drawn behind the boxes. *Links in front* in the diagram tools, or Ctrl+E while no
    text field has focus, draws them over the boxes, so a link or label hidden under a box can be seen; Ctrl+E again
    puts them back. The browser remembers it; an exported image shows the order on screen.
  - **Snap to grid:** on by default. *Snap* in the diagram tools switches it, *Grid* sets the size in diagram
    pixels (default 20). New, moved and resized elements land on the grid, which is shown as darker dots
    in place of the plain background. When several move, the
    one you drag lands on the grid and the others keep their distance. Alignment is not snapped. The
    browser remembers both settings; they are not part of the model.
- **Right:** properties of the selected item. They list the diagrams an element is on: double-click one to open it
  there.
- **Search** (top bar): finds elements and diagrams. The results are grouped by type; click a group to open it. *Sort by* name, date changed or
  user, ▲ ascending or ▼ descending. While they are shown, everything on a diagram that was not found is drawn
  transparent (80%; *Others transparent* changes it, 0 = off). The red *×* behind the search text, or Esc in the search
  field, ends the search.
- **Full screen** (top bar or Ctrl+~): only the top bar and the diagram. *Exit full screen*, Ctrl+~ or Esc ends it.
- **Panes:** Ctrl+1 hides or shows the left pane, Ctrl+2 the right one. Full screen starts without them; the same keys
  show them there.
- **Save light** (bottom right): green when everything is in the model file, red while something is not. Point at it for
  the reason. Saved is not committed: that is git's work.
- **Read-only** (top bar): while it is ticked, nothing can be changed in this browser, and the browser remembers it.
  It prevents accidents; it does not protect the file.
- **AI Layer** (a tab beside *Properties*, only when the model has an AI file): what the AI noted about the selected element.
  - *Up to date*, *stale* with the reasons, or *not labelled*; each label with its definition, broader and narrower concepts.
  - Who signed the labels and which AI model made them; rules people set; open findings, with quotes and suggestion.
  - Nothing, a folder, a diagram or a link selected: totals and all concepts, with their numbers of elements.
  - A click on a concept lists its elements, those of narrower concepts included, like a search.
  - It only shows. Labels, vocabulary, rules and findings change with `sg.py ai apply` ([AGENTS.md](AGENTS.md)). It is made by AI
    and can be wrong.
- **Undo**: the *Undo* button or Ctrl+Z takes back your last changes in this editor session
  (20 steps; `serve --undo N` or `SPECGRAPH_UNDO=N` to change, 0 = off). The list is emptied when
  the editor stops or the file is changed by something else (a command, `git pull`).
- **Deleting from the model** always asks first. Deleted elements are written to
  `specmodel.deleted.jsonl` with their last commit; commit that file with the model.
- Every element shows who last changed it and when; the ⧉ button next to an id copies it.
- The tool version is shown next to the name in the top bar (`python sg.py --version`).
- **Right:** properties of what is selected. Edits apply when you leave the field. Changing the
  *Stereotype* gives the element a new label of that type (`ADR-…` becomes `REQ-…`); type the label again
  afterwards if you want another one.
- **Search** (top): id or the start of an id, label, or any text. Each result lists its diagrams;
  **double-click a diagram** to open it with the element centred and selected.
- **Notes mark:** a 📜 badge on an element (on the diagram and in the tree) means it has notes; point at
  it to read the start of them.
- **Locks:** *Lock* on a folder says "I am working here". While it is set, nobody else changes the
  folder, its sub-folders or anything in them, and nobody else links to its elements; you still can.
  Others can view it and place its elements on their diagrams. It is meant to be temporary: when you
  are done, *Unlock*. **Lock, then commit and push**, and tell people to pull: the lock only protects
  once they have it. If the person is gone, anyone can unlock, after a confirmation that names the owner,
  the reason and the date; the unlock is recorded in the history.
- **Check:** validation problems, the integrity state and merge conflicts to settle.
- **Configure:** stereotypes, statuses, link types, custom fields, coverage rules. **Users:** people and keys.
  A coverage rule can apply *only where* an enum or boolean field has certain values, for example "every implemented REQ
  is verified by a test" only where *verification* is *Test* or not set. Tick *not set* when an element that has no value
  should still be checked; otherwise forgetting the field takes the element out of the rule. A field or value that a rule
  uses cannot be removed from its type.

Then commit and push as usual. Git history is the history of the model; *History* on an
element shows it in words ("status Proposed → Validated, by bob, 2026-11-13").

### Coverage rules

A coverage rule says what every element of a kind must have, for example *"every implemented REQ is verified by a test"*
(Configure → Coverage rules, ADR-047). Each rule has:

| Setting | Values |
|---|---|
| Type, statuses, *only where* | which elements the rule applies to |
| *Is covered by* | `link`: a link in the model (then link type, direction and the type at the other end); `test`: a marker in a test; `code`: a marker in code that is not a test; `marker`: either |
| *Level* | `report`: a warning, nothing is refused; `gate`: binding |

What checks what:

- **Link rules** are checked on the model. At level `report` they are warnings under *Check* and in `validate`. At level `gate` the
  tool refuses a change that **adds** a violation: in the editor, in `apply`, in the commit and push hooks and in `audit`. Existing
  violations do not block unrelated work, and a fix is always possible in the right order: **add the new link first**, then remove
  the old one or change the status, type or field. Turning a gate on while elements break it is refused and lists them; set it to
  `report`, fix them, then turn it on.
- **Rules covered by markers** (`test`, `code`, `marker`) need the code, which the model never sees. Only a full `sg.py refs` checks
  them (see [References from code](#references-from-code)): at level `report` it lists the gaps; at level `gate` `refs --check`
  fails on them. `validate`, the model's hooks and `refs --check --staged` ignore them.
- **Only an administrator** creates, changes or deletes a rule that is a gate before or after the change. A gate can stop urgent
  work: an administrator can set it back to `report`, and that change is recorded like any other.
- Elements in a retired status (`rejected`, `deprecated`) are never gaps.

Several rules on the same elements all apply: *covered by a `verifies` link* and *named in tests* are two rules.

**Upgrading to 0.9.0.** Rules gained *covered by* and *level*, so the file format is now version 4. 0.9.0 reads older models and
writes version 4 on the first change (existing rules become `link`, `report`: nothing changes in behaviour). A tool before
0.9.0 refuses a version-4 file, so upgrade everyone working on a model together, CI and code repositories that run `refs`
included.

## Branch workflow

- The tool works on whatever branch is checked out (ADR-024). Which branch the model is edited on is your
  team's agreement; protect it on the git server if changes elsewhere must be stopped.
- Several people work in parallel and `git pull`. The installed merge driver merges per item and
  per field, so most pulls just work. If two people changed the same field, git reports a conflict,
  the file stays valid, and the editor shows both values under **Check** — pick one, then
  `git add specmodel.json && git commit`.
- If a merge was done without the driver and the file has conflict markers: `python sg.py resolve`.
- A merge refuses a side whose model was edited outside the tool (ADR-031). Run `git merge --abort` and have
  that branch repaired first: its author runs `python sg.py adopt` there, or restores the file from git.
- Never edit `specmodel.json` by hand. If it happens, the tool goes read-only and offers
  *Adopt* (take responsibility for the change under your name) or restore it with `git checkout -- specmodel.json`.

## Checks (no CI server)

| When | What runs |
|---|---|
| every change in the tool | validation of the change, lock rules, identity, signed stamp |
| `git commit` (hook) | `sg.py check --staged`: valid model, intact stamp, known signer, locks respected, no new violation of a gate rule |
| `git commit` in a code repository (hook of `install-hooks --code`) | `sg.py refs --check --staged`: the labels written in the staged files name elements that are not rejected or deprecated |
| `git push` (hook) | `sg.py audit --push`: only the commits being pushed that the remote does not have yet |
| any time | `sg.py audit` reports every commit of the history that broke a rule, even if hooks were skipped |
| any time | `sg.py audit <from> <to>` checks only the commits from `<from>` to `<to>`, both included (`<to>` defaults to `HEAD`) |
| any time | `sg.py audit --all` checks every listed model (see below), and finds lines removed from `.gitattributes` |

**Several models in one repository.** Choose one per command with `--file` (or `SPECGRAPH_FILE`). Run
`python sg.py --file <model> install-hooks` once per model and commit `.gitattributes`: it lists the model there, and
the hooks of everyone check every listed model. A model that is not listed (a playground, a stored example) is not
checked. To stop checking a model, remove its line and the file from git in one commit (`git rm --cached` keeps it on
your disk).

**A removed model** continues when it is added again under the same name (ADR-040): only its earlier users may bring it
back, and only its earlier administrators may start it anew. To get it back after an accident:
`git checkout <commit> -- <model>`; the messages of `init` and of the commit check name the commit. A new model needs a
new file name.

**Who is trusted.** These checks protect against accidents and show changes made outside the tool, among people you trust
to push. Someone who may push can also change the tool, its hooks or the history. If you let people work on the repository
whom you do not trust, protect the branch on the git server and review their changes; see [SECURITY-REVIEW.md](SECURITY-REVIEW.md).

An old finding that is already on the remote no longer blocks a push; `sg.py audit` still reports it.
Hooks installed by version 0.2 or older check the whole history on every push: run `python sg.py install-hooks`
once to update them.

## References from code

A test or a piece of code says which specification it serves with a line holding the marker `specgraph:` and labels (or full ids)
of elements, separated by spaces or commas (ADR-046):

```python
def test_refund_needs_a_reason():
    # specgraph: REQ-PAY-04 REQ-PAY-05
```

```js
// specgraph: ADR-012
```

The marker counts wherever it is in a scanned file; no language is parsed. Reading stops at the first character that cannot be
in a label, so `"""specgraph: REQ-PAY-04"""` and `<!-- specgraph: REQ-PAY-04 -->` work. A trailing `.` or `-` is dropped from a word.
Write only labels after the marker: other words on that line are reported. A label with spaces or commas cannot be written
there; use the element's id. Text without the marker (fixture data, examples) is never read as a reference.

**Commands.** All of them read; none changes the model.

| Command | What it does |
|---|---|
| `sg.py --file <model> refs --code <dir>` | summary: files scanned and skipped, references in tests and in code, elements mentioned, findings, and the model used |
| `refs --code <dir> <label or id>` | `file:line  test` or `code` for each mention of one element |
| `refs --code <dir> --check` | findings only; exit 1 when there is one, `ok` and exit 0 otherwise |
| `refs --code <dir> --check --staged` | only the staged files, read from the Git index (not from disk); prints nothing when fine. For hooks |

Findings: a word that names no element; a marker without labels; a mention of an element whose status is `rejected` or
`deprecated`. The last line names the model used: its path and, when it is in Git, its commit, the date and whether it has
uncommitted changes. Output is capped like `sql` (`--limit`, `--width`, `SPECGRAPH_SQL_LIMIT`, `SPECGRAPH_SQL_WIDTH`; 0 = no
cap); the exit code counts every finding. Exit 2: a usage or settings error, or a model whose stamp is broken (code is not
checked against an untrusted model).

**Gaps of coverage rules** (from 0.9.0, ADR-047). When the model has rules covered by markers ([Coverage rules](#coverage-rules)),
a full `refs` also checks the other way round: each element such a rule applies to must be named in a test, in code or in either.
The summary counts the gaps; `--check` lists them. A gap of a rule at level `report` is printed and does not change the exit code
(`ok; N gap(s) of coverage rules at level report`); a gap of a rule at level `gate` is a finding and exits 1. `--staged` sees only
some files, so it never reports gaps. After a full `refs`, `sql` answers them too, through the tables `coverage_scope` and
`code_refs`.

**Model and code apart.** The model is a path; it does not need to be in the code's repository. When your specifications live on
their own branch, keep a checkout or worktree of that branch and name its model file. specgraph never fetches, pulls or pushes.
A label that is missing in the model means: write the specification first, or your copy of the model is older than the code.
Updating that copy is your step (or your CI's), not the tool's.

**Settings.** `specgraph-refs.json` at the root of the code repository. The people who own the code write it by hand and
commit it with the code; specgraph only reads it (`refs` and the hook of `install-hooks --code`), never writes it. Every key is
optional and the flags win:

```json
{"model": "../specs/specmodel.json", "paths": ["src", "tests"], "tests": ["tests"], "exclude": ["**/generated/**"]}
```

`model` is relative to the settings file. `paths` (default `["."]`) are the files and folders scanned. A scanned file that
matches `tests` (default `["tests"]`) counts as a test, any other as code. An entry of `tests` is a folder (`tests`,
`services/billing/tests`), or, when it holds `*`, `?` or `[`, a pattern (`**/tests/**`, `**/*_test.go`, `**/*.test.ts`;
ADR-047). `exclude` takes patterns like `**/generated/**`; `**/` also matches at the top. Paths and patterns must stay
inside the code folder. An unknown key or a wrong value stops `refs` with exit 2 before anything is read. With the file present, `refs` needs neither `--file` nor `--code` when run in that folder. Without it and
without `--code`, `refs` stops with a usage message. Always skipped: hidden folders (`.git`, `.venv`), `__pycache__`,
`node_modules`, links (never followed), and files that are binary or over 1 MB (counted as skipped).

**Hook.** `python sg.py install-hooks --code` in a code repository installs a pre-commit hook that runs `refs --check --staged`
with the repository's `specgraph-refs.json`. It installs no merge drivers and touches no `.gitattributes`. In a repository that
also holds a model, the same hook checks both. An existing hook that specgraph did not write is kept unless `--force`.

**In the index.** A full `refs` (not `--staged`) writes the references into the model's index: `code_refs` (element, label,
file, line, kind) and `code_refs_source` (which folder, which commit, when). So `sql` answers questions such as *which
implemented requirement is mentioned in no test*:

```
sg.py sql "SELECT label, topic FROM elements WHERE stereotype = 'REQ' AND status = 'implemented'
           AND id NOT IN (SELECT element FROM code_refs WHERE kind = 'test' AND element IS NOT NULL)"
```

The table is empty again after the index is rebuilt for a changed model, until `refs` runs again.

### Example: a monorepo, from scratch

A team keeps its code in a monorepo developed on `dev`, and its specifications on the branch `Docs/Specgraph`, in the model file
`code.json`. They want each commit to name real specifications, and every implemented requirement to be named in a test. The
commands are for Git Bash; `SG` is wherever the tool is.

```
shop/                                   code repository, branch dev
  services/billing/src/invoice.py
  services/billing/tests/test_invoice.py
  libs/money/money.go
  libs/money/money_test.go              a Go test beside the code
  web/src/cart.ts
  web/src/cart.test.ts                  a TypeScript test beside the code
  web/dist/bundle.js                    generated: not to be scanned
```

1. **The tool, once per machine.** specgraph 0.9.0 or later (a format-4 model is refused by older ones), Python 3.8+ and git.
   Nothing is installed into Python, and no SSH key or agent is needed: `refs` only reads.

   ```bash
   git clone https://github.com/terablade2001/specgraph.git ~/tools/specgraph
   SG=~/tools/specgraph/sg.py
   python "$SG" --version
   ```

2. **The model beside the code, once per clone.** The developer stays on `dev`; the model branch gets a worktree of its own.
   Every developer (and the CI) uses the same relative place, because the settings file names it.

   ```bash
   cd ~/work/shop
   git fetch origin
   git worktree add --detach ../shop-specs origin/Docs/Specgraph
   python "$SG" --file ../shop-specs/code.json search "invoice" --stereotype REQ
   ```

3. **Markers** in tests and code, as described above:

   ```python
   def test_invoice_total_includes_vat():      # services/billing/tests/test_invoice.py
       # specgraph: REQ-PAY-04
   ```
   ```go
   func TestRoundHalfEven(t *testing.T) {     // libs/money/money_test.go
       // specgraph: REQ-PAY-05
   }
   ```

4. **`specgraph-refs.json` at the root of `shop`**, committed there. Choose one:

   *Fixed folders.* Each module's test folder is listed; a new module must be added. A test beside the code (`money_test.go`,
   `cart.test.ts`) cannot be described by a folder and counts as code.

   ```json
   {
     "model": "../shop-specs/code.json",
     "paths": ["services", "libs", "web"],
     "tests": ["services/billing/tests"],
     "exclude": ["web/dist/**"]
   }
   ```

   *Patterns.* A new module needs no change; tests beside the code count as tests.

   ```json
   {
     "model": "../shop-specs/code.json",
     "paths": ["services", "libs", "web"],
     "tests": ["**/tests/**", "**/*_test.go", "**/*.test.ts"],
     "exclude": ["**/dist/**"]
   }
   ```

5. **Check**, from the root of `shop`, on `dev`:

   ```bash
   python "$SG" refs                  # summary
   python "$SG" refs REQ-PAY-04       # where one requirement is mentioned, in tests and in code
   python "$SG" refs --check          # exit 1 on findings; the last line names the model's commit
   ```

6. **On every commit** (optional): `python "$SG" install-hooks --code`. The hook runs `refs --check --staged`: a marker must
   name a live element. It does not see the rest of the code, so it never checks code rules (step 8).

7. **Rules, in the model.** Whoever keeps the model adds, in their checkout of `Docs/Specgraph` and with their key, a coverage
   rule: *every REQ in status implemented is covered by a marker in tests* (Configure → Coverage rules; *is covered by*:
   a marker in tests). Level `report` lists the gaps; level `gate` (an administrator sets it) makes `refs --check` fail on them.

8. **Every day and in CI**, the full check, the only one that sees code rules. Save it once as a script, for example
   `scripts/check-specs.sh`, and run that: by hand, in CI, or by an agent you already work with, which then spends about 1,000
   tokens on it instead of working out the steps. Commit it for the team, or keep it local with
   `echo scripts/check-specs.sh >> .git/info/exclude`.

   ```bash
   #!/bin/sh
   # Are the specification references of this code still valid? Exit 0: yes; 1: findings; 2: a usage or settings problem.
   SG="${SG:-$HOME/tools/specgraph/sg.py}"            # the tool
   BRANCH="${SPECS_BRANCH:-Docs/Specgraph}"           # the model's branch on origin
   SPECS="${SPECS_DIR:-../shop-specs}"                # its worktree (step 2)
   cd "$(git rev-parse --show-toplevel)" || exit 2
   git fetch -q origin "$BRANCH" 2>/dev/null || echo "check-specs: fetch failed; using the last fetched model" >&2
   git -C "$SPECS" checkout -q --detach "origin/$BRANCH" || exit 2
   exec "${PYTHON:-python}" "$SG" refs --check "$@"
   ```

   Run it with `sh scripts/check-specs.sh`. Extra arguments go to `refs --check`, such as `--limit 0`. To let an agent you
   work with run it without a prompt, allow that one command in the agent's permission settings; a check then costs it about
   1,000 tokens. An agent that may not run it says why and gives you the command to run yourself (`docs/AGENTS.md`).

| Where | What it checks |
|---|---|
| hook in the code repository (`--staged`) | markers in the staged files name live elements |
| full `refs --check` (step 8, CI) | the same for all files, and the gaps of code rules |
| the model's branch (editor, `apply`, its hooks) | link rules, and their gates |

#### Try it on your machine

The same steps on a small invented monorepo and the stored example model of this repository, which can be read without a key.
Run from Git Bash, from any folder; `SG` points at the tool.

```bash
SG=~/tools/specgraph/sg.py                                  # where sg.py is
mkdir -p ~/try-refs/library-specs && cd ~/try-refs
cp "$(dirname "$SG")/specmodel.example.json" library-specs/specmodel.json
mkdir -p shop && cd shop && git init -q
mkdir -p services/loans/src services/loans/tests libs/barcode web/src web/dist
echo '# specgraph: REQ-002'         > services/loans/src/loans.py
echo '# specgraph: REQ-002 REQ-003' > services/loans/tests/test_loans.py
echo '// specgraph: REQ-001'        > libs/barcode/scan.go
echo '// specgraph: REQ-001'        > libs/barcode/scan_test.go
echo '// specgraph: REQ-003'        > web/src/checkout.ts
echo '// specgraph: REQ-003'        > web/src/checkout.test.ts
echo '// specgraph: REQ-999'        > web/dist/bundle.js
```

Fixed folders: the Go and TypeScript tests count as code.

```bash
echo '{"model": "../library-specs/specmodel.json", "paths": ["services", "libs", "web"],
       "tests": ["services/loans/tests"], "exclude": ["web/dist/**"]}' > specgraph-refs.json
python "$SG" refs                   # 7 reference(s): 2 in tests, 5 in code
python "$SG" refs REQ-001           # libs/barcode/scan.go:1  code, libs/barcode/scan_test.go:1  code
python "$SG" refs --check           # ok: bundle.js is excluded, so REQ-999 is not read
```

Patterns: the same files, now 4 references in tests.

```bash
echo '{"model": "../library-specs/specmodel.json", "paths": ["services", "libs", "web"],
       "tests": ["**/tests/**", "**/*_test.go", "**/*.test.ts"], "exclude": ["**/dist/**"]}' > specgraph-refs.json
python "$SG" refs REQ-001           # libs/barcode/scan_test.go:1  test
echo '// specgraph: REQ-077' >> libs/barcode/scan.go
python "$SG" refs --check; echo "exit $?"   # 'REQ-077' names no element in the model ... exit 1
```

To try a code rule you need a model you can change: build your own copy of the example with your key loaded in `ssh-agent`
(you become its administrator), point the settings at it and add a rule at level `gate`:

```bash
python "$(dirname "$SG")/sample/build_example.py" ~/try-refs/library-git
sed -i 's#../library-specs/specmodel.json#../library-git/specmodel.json#' specgraph-refs.json
sed -i '/REQ-077/d' libs/barcode/scan.go
python "$SG" --file ../library-git/specmodel.json apply '[{"op": "config.put", "args": {"kind": "coverageRules",
  "value": {"description": "An implemented requirement is named in tests", "stereotype": "REQ",
            "statuses": ["implemented"], "cover": "test", "level": "gate"}}}]'
python "$SG" refs --check; echo "exit $?"   # ok, exit 0: REQ-001 is named in scan_test.go, a test by pattern
```

With the fixed-folder settings instead, `scan_test.go` is code, and the same check fails:

```bash
echo '{"model": "../library-git/specmodel.json", "paths": ["services", "libs", "web"],
       "tests": ["services/loans/tests"], "exclude": ["web/dist/**"]}' > specgraph-refs.json
python "$SG" refs --check; echo "exit $?"   # REQ-001 is named in no test, as coverage rule '...' requires ... exit 1
```

Delete `~/try-refs` when done.

## Templates

A template packages a way of working: types, statuses, link types, report rules and folders, with a worked example or a glossary
(ADR-048). Five come with the tool: `ibis` (a contested decision argued with options and arguments), `sdk` (terminology of SDKs
and runtimes on embedded and PC systems, and open design questions), `business`, `economics` and `knowledge`. They are learning
material of general knowledge; see `templates/README.md` for how their content was written and checked.

```
python sg.py template list                              # the bundled templates
python sg.py template preview ibis                      # all of it, in the read-only viewer; no key, changes nothing
python sg.py template show ibis                         # parts, rules, and how its types meet your model
python sg.py template import ibis --dry-run             # the operations an import would apply; changes nothing
python sg.py template import ibis --parts schema,example --rules ibis-option-responds-to-question
```

An import is **one signed change** with the same checks as any other (validation, locks, identity, gates), stamped
`template.import <id>`, so you can review and revert it like any commit. By default it takes the parts `schema` and `content`
and no rule, and puts everything into a new top-level folder named after the template (`--into` names another folder).

- A type, status or link type your model already has is **reused, never overwritten**; the report says how the two differ.
  When your key means something else, import the template's entry under another key: `--map open=todo`
  (`--map statuses.open=todo` when the key is in more than one kind).
- Glossary terms come in as *Proposed*: adapt the wording and approve them.
- Rules come in only when named with `--rules`, always at level report. `show` and `--dry-run` say how many violations each
  would report after the import.
- A bundled id wins over a file of the same name in the current folder; to use such a file, give its path (`./ibis`).

Any JSON file in the template format can be previewed and imported by its path; it is checked in full first, and a wrong one is
refused with all its problems. The format, and how to write a template: [docs/TEMPLATES.md](TEMPLATES.md).

Each bundled template gathers its diagrams in a folder `Diagrams`: the diagram of its worked example (part `example`) and
a concept map of each glossary section (part `content`). A concept map joins terms with `relates to` links whose label is
the relation; read each link from the upper term to the lower one. The folder comes with whichever part brings a diagram.

## Example model

`specmodel.example.json` is a complete model to look at: 26 elements of 11 types (B-REQ, U-REQ,
FEAT, REQ, ADR, TEMPORAL-ADR, CONSTRAINT, RISK, ISSUE, TEST-E2E, TEST-INT), 26 links, three
diagrams, one locked folder and one coverage rule ("an approved requirement is verified by a test", only where
*verification* is *Test* or not set; REQ-001 fails it on purpose, see *Check*).

**Read it** without any key. Open the file in a text editor, or query it:

```
python sg.py --file specmodel.example.json search offline
python sg.py --file specmodel.example.json trace ADR-001
python sg.py --file specmodel.example.json matrix REQ ADR
python sg.py --file specmodel.example.json validate
```

**Look at it** in the editor with `serve --read-only`. **Change it** in a copy of your own, because the stored file is signed
by a throwaway key: the same content in a new folder, with you as its administrator. Load your
SSH key first (Setup, step 2).

```
python sample/build_example.py /tmp/example
python sg.py --file /tmp/example/specmodel.json serve
```

Use any empty folder outside this repository (Windows cmd: `%TEMP%\example`). Nothing you do
there touches the repository. `sample/build_sample.py` builds a second, smaller demo the same way
(it is the one the browser tests use).

The stored file comes from `sample/build_example.py`; a test checks that the file still matches the script.

## Tests

```
python -m pytest tests            # needs pytest; browser tests also need playwright + Chrome, else they skip
                                  # (Windows: set CHROME to the full path of chrome.exe)
```

The tests use your real `ssh-keygen` and `ssh-agent` (both ship with Git). They start a private agent
of their own, load three throwaway keys into it and stop it afterwards; your own agent and keys are not touched.
Without them the signing tests are skipped.
