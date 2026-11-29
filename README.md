# specgraph

A graph of specifications: elements of any type you define (requirements, decisions,
rules, risks, tests, ideas, …) and typed links between them. The whole model is
**one JSON file in your Git repository** (`specmodel.json`). People edit it in a
graphical editor in the browser; AI agents read it through read-only
commands and change it through a command.

- Runs with **Python only** (3.8+, tested on 3.13; standard library). No pip packages, no Node, no build step, no hosted server, no database: the editor is a page served by a small program on your own machine.
- Uses two programs you already have with Git: `git` and `ssh-keygen`.
- No third-party code is bundled. Test-only extras: `pytest`, and optionally `playwright`.
- MIT licensed.

**Status: version 0.5.0 (merged, not released; the last release is 0.4.0), an early version.** It works for the author's own use, and the file format
and commands may still change. It has been run on Windows (Git Bash) with Python 3.13 only; Linux,
macOS and older Python versions are expected to work but have not been checked. The signing and
integrity checks have not been reviewed by anyone independent: read ADR-003 in `docs/ADRS.md` for
what they do and do not prove before you rely on them.

## What it looks like

The pictures show the example model in this repository (`specmodel.example.json`): a small
library app, from the business goal down to the tests. To open it yourself, see
[Example model](#example-model).

**Diagrams.** Folder tree on the left, diagram in the middle, properties of the selected
element on the right. Each type has its own colour, shape and fields; the status is shown
on the element. A link belongs to the model, so it appears on every diagram that shows both ends.

![Editor with a diagram: business requirement, user requirement, feature, requirements, decisions, tests and a risk](docs/img/editor-diagram.png)

**Traceability.** *Trace* on an element lists what it leads to and what depends on it, over
the whole model and not only the open diagram. Here: a decision, the requirement it
implements, and up to the business goal.

![Trace panel below a diagram of decisions, requirements and risks](docs/img/editor-trace.png)

**Matrix.** Any two types against each other, for the link types you tick. The empty rows
are requirements that no decision implements yet.

![Traceability matrix of requirements against decisions](docs/img/editor-matrix.png)

## AI-assisted development

This project was developed with the help of AI models (Claude, by Anthropic), which
wrote much of the code and documentation. The maintainer directs and reviews the work
but cannot guarantee that he has understood or verified every line. The software is
provided "as is", without warranty of any kind (see `LICENSE`). Review it before you
rely on it, especially the signing and integrity checks (ADR-003 in `docs/ADRS.md`).

The AI model's own account of its part and of what it checked is in `AI-Disclaimer.md`.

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

Then commit and push as usual. Git history is the history of the model; *History* on an
element shows it in words ("status Proposed → Validated, by bob, 2026-11-13").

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
| `git commit` (hook) | `sg.py check --staged`: valid model, intact stamp, known signer, locks respected |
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
whom you do not trust, protect the branch on the git server and review their changes; see `docs/SECURITY-REVIEW.md`.

An old finding that is already on the remote no longer blocks a push; `sg.py audit` still reports it.
Hooks installed by version 0.2 or older check the whole history on every push: run `python sg.py install-hooks`
once to update them.

## For AI agents

Agents must read the model through the tool, not by opening the file (ADR-039): a read-only SQLite copy with
`sg.py sql "SELECT ..."` (kept in `.specgraph/`, never committed; `sg.py sql --schema` lists the tables), the commands
`search`, `show`, `trace`, `impact`, `matrix`, and the AI labels when there are any. They change it only with
`sg.py apply`. Details: `docs/AGENTS.md`. The tool cannot stop an agent from opening a file, so tell your agents. Put this
into the instructions of your project (for example `CLAUDE.md`):

```
Specifications are in specmodel.json. Never open or edit that file. Read it with sg.py (sql, search, show,
trace, impact; AI labels when `sg.py ai status` shows some) and change it with sg.py apply,
as docs/AGENTS.md of specgraph says.
```

**AI labels (optional, ADR-034 to ADR-037).** A project can have an agent label every element with concepts from a
controlled vocabulary (`specmodel.ai.json`, `sg.py ai …`), and have it review the specs concept by concept for
duplicates, gaps and missing links. Nothing requires it; without labels everything works the same.
Labels pay off when people ask "everything about X" on a large model and the specs word X in many ways. On a
1 000-element test model, agents found 87% of such elements with labels against 37% without (`evals/results/LABELS-EVAL.md`).
They cost tokens: a first pass about 470K at 1 000 elements (roughly ten times more at 10 000), a vocabulary revision
with relabelling about 130K, and only changed elements afterwards. How to run a pass: `docs/AGENTS.md`.

## Example model

`specmodel.example.json` is a complete model to look at: 26 elements of 11 types (B-REQ, U-REQ,
FEAT, REQ, ADR, TEMPORAL-ADR, CONSTRAINT, RISK, ISSUE, TEST-E2E, TEST-INT), 26 links, three
diagrams, one locked folder, an added link type ("verifies") and one coverage rule
("an approved requirement is verified by a test", which REQ-001 fails on purpose; see *Check*).

**Read it** without any key. Open the file in a text editor, or query it:

```
python sg.py --file specmodel.example.json search offline
python sg.py --file specmodel.example.json trace ADR-001
python sg.py --file specmodel.example.json matrix REQ ADR
python sg.py --file specmodel.example.json validate
```

**Play with it** in the editor. The stored file is signed by a throwaway key, and the editor
only opens a model for a registered user, so it will not open that file for you. Build your
own copy instead: the same content in a new folder, with you as its administrator. Load your
SSH key first (Setup, step 2).

```
python sample/build_example.py /tmp/example
python sg.py --file /tmp/example/specmodel.json serve
```

Use any empty folder outside this repository (Windows cmd: `%TEMP%\example`). Nothing you do
there touches the repository. `sample/build_sample.py` builds a second, smaller demo the same way
(it is the one the browser tests use).

The stored file and the pictures above come from `sample/build_example.py`; a test checks that
the file still matches the script.

## Tests

```
python -m pytest tests            # needs pytest; browser tests also need playwright + Chrome, else they skip
                                  # (Windows: set CHROME to the full path of chrome.exe)
```

The tests use your real `ssh-keygen` and `ssh-agent` (both ship with Git). They start a private agent
of their own, load three throwaway keys into it and stop it afterwards; your own agent and keys are not touched.
Without them the signing tests are skipped.

## Safety notes

- The editor server binds to `127.0.0.1`, requires a random per-run token on every request,
  rejects foreign `Host` headers and serves four fixed files. It never executes model content.
- The tool never reads a private key or a passphrase: signing is done by `ssh-keygen` through `ssh-agent`.
- What the integrity mechanism does and does not prove: `docs/ADRS.md`, ADR-003.
- A security review of version 0.4.0, with its findings and limits, is in `docs/SECURITY-REVIEW.md`. It does not cover
  the changes of 0.5.0.
- Hooks run on each machine and can be skipped, and the pre-push hook checks only new commits, so run
  `python sg.py audit` (whole history) now and then, for example in CI.
- Found a security problem? Report it through the repository's *Security* tab on GitHub
  ("Report a vulnerability") if it is enabled, otherwise open an issue without the details
  and ask for a private contact.
