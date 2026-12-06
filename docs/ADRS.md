# Architecture Decision Records

Status of all ADRs: **decided by the implementer, awaiting human review.** The owner chose
"build now, review after", so high- and medium-stakes ADRs below were implemented before approval.
Each says what changing it later would cost.

## Ambiguities found in the requirements, and the reading taken

| # | Point | Reading taken |
|---|---|---|
| 1 | REQ-INT-01 "every change SHALL go through the tool" — a file in git can always be edited | Outside changes cannot be prevented, only **detected and blocked from commit**; see ADR-003 |
| 2 | REQ-LCK-01 "without the lock owner's key" | Every change is signed with the author's SSH key; a change to locked content is accepted only when signed by the owner |
| 3 | May an administrator edit locked content? | No. Anyone may **unlock** (REQ-LCK-02, ADR-022); the unlock is itself a stamped change |
| 4 | Which lock protects a link (links have no folder)? | The lock on its **source** element's folder. Since ADR-022 a new link *to* locked content is also refused, except for the lock owner |
| 5 | Can an element appear twice on one diagram? | No, once per diagram |
| 6 | Can elements live at the top level? | No, every element and diagram is in a folder; only folders can be top-level |
| 7 | Direction of traceability / "downstream" (REQ-TRC-04) | A link reads "source *type* target"; source depends on target. Impact of X = everything that reaches X |
| 8 | REQ-CFG-01 "ordinary user" vs. integrity | Any registered user may change configuration; only administrators change users |
| 9 | REQ-ELM-04 unique labels vs. parallel work | Generated labels come from the id (ADR-023), so parallel branches do not clash. Uniqueness is enforced on entry; a hand-typed duplicate from two branches is reported after the merge for a person to fix |
| 10 | REQ-STO-04 "what changed, when, by whom" when several changes are made before one commit | Git commit granularity. The stamp names the last change; the commit diff shows all of them |

---

## ADR-001 — One canonical JSON file, items keyed by id  · stakes: high
**Context.** REQ-STO-01..04, REQ-ELM-02/05, REQ-LNK-02.
**Options.** (a) arrays of items; (b) objects keyed by id; (c) JSON Lines.
**Decision.** (b). Collections `folders`, `elements`, `links`, `diagrams` are objects keyed by UUID.
Diagrams hold layout only and refer to elements by id. Serialization is canonical (sorted keys,
one value per line, LF).
**Consequences.** Identical bytes for an unchanged model; one changed field is one changed line;
adding an item never shifts other lines, which is what makes merges clean. Order in the file is
by id, not by meaning — people read it through the tool, agents by key. Changing this later means
a format migration (`formatVersion` exists for that).

## ADR-002 — Local Python web server + plain-JavaScript browser UI  · stakes: high · amended by ADR-029
**Context.** REQ-USE-01..04; owner constraints: start from a Python script, nothing non-Python to
install, no licence risk.
**Options.** (a) tkinter desktop app; (b) Python + pip GUI/web framework; (c) Python standard-library
HTTP server serving hand-written HTML/CSS/JS with SVG diagrams.
**Decision.** (c). `http.server` on 127.0.0.1; three static files; no library, no bundler.
**Consequences.** Zero installs and zero third-party licences. The diagram editor is about 900 lines of
JavaScript we own. Logic that matters (operations, validation, locks, search, trace) lives in Python
and is shared by UI, CLI and hooks. The UI redraws whole panels on each change — simple, fine for
hundreds of elements per diagram, not tuned for thousands.

## ADR-003 — Identity = existing SSH keys; every change carries a signed stamp  · stakes: high · amended by ADR-040
**Context.** REQ-INT-01/02/05, REQ-USR-01/02. Python's standard library has no public-key signatures.
**Options.** (a) hash only, no signature; (b) per-user shared secret (HMAC); (c) `cryptography` pip
package; (d) `ssh-keygen -Y sign/verify`, which ships with Git.
**Decision.** (d). A user is a name, a role and SSH public keys, stored in the model. The tool finds
your key in ssh-agent (ADR-021), maps it to a user, and after each change writes a stamp `{id, user, at, tool, toolVersion,
op, prev, contentHash}` signed with your key. Private keys never enter the tool.
**What this proves.**
- The committed content is byte-for-byte what a tool run stamped (hash), so *any* edit made afterwards
  outside the tool — accidental or deliberate — is detected.
- The stamp was produced by someone holding a private key registered for the named user. For
  committed history the key list is taken from the **previous** commit, so nobody can add themselves
  and sign in one step.
**What this does not prove.**
- Only the last stamp before each commit is kept; intermediate changes between two commits are not
  individually provable (git shows their combined diff).
- It does not prove the official tool was used. A registered user can sign anything with their own
  key; what they cannot do is break lock or user rules unnoticed, because those are re-checked from
  the diff by everyone's hooks and by `audit`.
- `at` and `toolVersion` are self-reported. The first commit of a model is trusted as-is (bootstrap).
- It does not stop history rewriting or force-pushes; protect the branch on the git server for that.
- A merge that silently drops one side's change while every item still equals one parent is not flagged.
- A stolen administrator key defeats it.
**Consequences.** No passwords, no new accounts. Needs `ssh-keygen` on the machine (present with Git
on Linux, macOS and Git for Windows). Passphrase-protected keys must be in `ssh-agent`.

## ADR-004 — Model-aware three-way merge; conflicts stay in the file for a person  · stakes: high · amended by ADR-031
**Context.** REQ-STO-06, REQ-ELM-03, REQ-LCK-06. A text merge of one JSON file conflicts constantly
(at least on the stamp).
**Options.** (a) rely on git's text merge; (b) file per item (forbidden by REQ-STO-02); (c) custom
merge driver.
**Decision.** (c). `install-hooks` registers a git merge driver. It merges per item and per field.
Same value changed differently on both sides (including delete-vs-edit and two people locking the
same folder) is a conflict: our value stays, both values are recorded under `conflicts`, git reports
the conflict, and the editor offers *Keep mine / Take theirs*. The merged file gets a `merge` stamp
with both parents. `resolve` does the same from git's index if the driver was not installed.
**Consequences.** Parallel work merges without loss; nothing is resolved silently. Problems that only
exist after merging (two elements with the same label, a link to a deleted element) are reported by
validation and block the commit until fixed. The driver must be installed per clone (one command).

## ADR-005 — Locks live in the model and are enforced on the diff  · stakes: high
**Context.** REQ-LCK-01..06.
**Options.** (a) UI-only locks; (b) lock files; (c) lock stored on the folder, rule checked on the
difference between two model states.
**Decision.** (c). One function compares "before" and "after" and rejects any changed item whose
folder (or an ancestor) is locked by someone else. It runs when an operation is applied, in the
pre-commit hook (staged vs. HEAD), and in `audit` (each commit vs. its parents). So the rule holds
even if the UI or the tool is bypassed. Unlock: anyone (ADR-022). A lock cannot be taken over
or inside someone else's lock.
**Concurrency.** A lock exists for others once they pull it. Two people locking the same folder on
two clones is a merge conflict (ADR-004). Edits made elsewhere before the lock arrived merge in
normally: they were legitimate when made.
**Consequences.** Locks are advisory in real time (no server) but enforced at commit and provable in
history. Deleting an element is refused if that would alter a locked diagram or a link owned by a
locked element.

## ADR-006 — Local checks: git hooks plus an after-the-fact audit  · stakes: medium · amended by ADR-025 and ADR-038
**Context.** REQ-CHK-01..03.
**Decision.** `install-hooks` writes `pre-commit` (`check --staged`) and `pre-push` (`audit`), and
never overwrites a foreign hook without `--force`. `audit` replays the same checks for every commit
touching the model and exits non-zero on findings; anyone can run it.
**Consequences.** Hooks can be skipped (`--no-verify`); the audit finds it afterwards. Audit time
grows with history length (one signature check per commit).

## ADR-007 — Configuration entries have stable keys; retire instead of delete  · stakes: medium
**Context.** REQ-CFG-01/06/07.
**Decision.** Data stores the entry key (`REQ`, `approved`); the label is display only. Keys are
generated from the first label and never change. In-use entries cannot be deleted, only retired.
A stereotype change that would invalidate existing elements (dropping a used field or status) is refused.
**Consequences.** After renaming a label the key may look unrelated to it; that is cosmetic.

## ADR-008 — Traceability semantics  · stakes: medium
**Decision.** Links are directed; traceability follows links whose type is traceable (default yes),
over the model only. "Traces to" follows source→target; "traced from" the reverse, and is used as the
impact view. Coverage rules are optional, none by default, reported as warnings.
**Consequences.** Teams must draw links in the "depends on / derives from" direction for impact to
read correctly. The default link types are named accordingly.

## ADR-009 — Branch rule  · stakes: medium · **replaced by ADR-024**
**Decision.** `settings.branch` (default `docs/specifications`) is stored in the model. On another
branch the tool refuses changes and the pre-commit check refuses model commits. Empty value disables it.
**Consequences.** Merging the specification branch into `main` is unaffected (no model change is made there).

## ADR-010 — Ids and labels  · stakes: low
UUID v4 for every item: unique across branches without coordination. Optional label, generated from the
stereotype's prefix and the id (ADR-023), editable, unique on entry.

## ADR-011 — Not overwriting outside changes  · stakes: low
The tool keeps no model in memory between requests. Each change re-reads the file under a short file
lock and compares the stamp id the caller last saw; on mismatch the change is refused and the UI
reloads. The UI also polls every 3 s and reloads after a `git pull`.

## ADR-012 — Link routing  · stakes: low
Straight, automatic (orthogonal, chosen from the relative position of the two boxes; no obstacle
avoidance) and user-defined (bend points). Type default plus per-diagram override. Automatic
diagram layout is out of scope; positions are plain numbers so a layouter can be added.

## ADR-013 — Licence  · stakes: low
MIT (owner's choice). No third-party source is included; runtime needs only Python, git and OpenSSH.

## ADR-014 — Deliberately not built  · stakes: low
Status transition rules (MAY in REQ-CFG-03), and everything listed under "Not in scope" in `CLAUDE.md`. Amended by ADR-032 (2026-11-22): a derived index outside git is allowed; generated files kept in the repository are still not built.

## ADR-015 — Keeping the future open  · stakes: low
- Generators and indexes: stereotypes, typed links and stable ids let a generator read the file as is.
- MCP server: can wrap `query.py` (read) and `Store.apply` (write) without touching them.
- Importers: an importer only has to emit operations.
- Baselines: a git tag is a snapshot; `audit.check_version`/`history.describe` already compare two versions.

---

# Added 2026-11-15 — accepted, implemented

## ADR-016 — Every element carries who last changed it and when  · stakes: high (format change)
**Context.** Owner request: each element has a date and a non-blank author, traceable in git.
**Options.** (a) derive both from git history only (nothing stored; blank until committed);
(b) store `created` and `modified`; (c) store `modified: {at, by}` only.
**Decision.** (c). `elements.<id>.modified = { "at": ISO time, "by": user name }`. It is set in one
place, `ops.apply_ops`, for every element whose record differs after a batch, so no operation can
forget it and an unchanged element keeps its bytes. `by` is the signing user (ADR-003), so it is
never blank. Diagram layout does not touch it (layout is not part of the element).
`formatVersion` becomes 2. A version-1 file is still read; the first change through the tool
upgrades it and gives elements without `modified` the user and time of the stamp in force (the last
person who signed the model containing them). Validation requires `modified` in version 2.
**Merge.** Two people editing different fields of one element would now always collide on
`modified`; the merge driver takes the later `at` instead of reporting a conflict.
**Lock rule.** Adding `modified` to an element that had none is not counted as a change to it
(otherwise the upgrade would be blocked by other people's locks).
**Consequences.** Every element change adds two changed lines to the diff. `modified` is
self-reported like the stamp's `at`; it is not checked against the stamp user (an undo and a merge
legitimately keep someone else's name). Older tool versions refuse a version-2 file.

## ADR-017 — Undo in the editor: N snapshots in the server's memory  · stakes: medium
**Context.** Owner request: configurable N steps of undo (example: element removed from a diagram).
**Options.** (a) inverse operation per operation (about 35 inverses to write and keep correct);
(b) undo log stored in the model or a side file; (c) the editor server keeps the last N model
states in memory and writes the previous one back as a new stamped change.
**Decision.** (c). `Store.undo()` restores the state before the last change made in this editor
session, through the normal path: integrity check, lock/user rules on the difference, new stamp
(`op: "undo"`), save. It is refused, and the undo list emptied, when the file was changed by
anything else in between (CLI, agent, `git pull`). N comes from `serve --undo N` or
`SPECGRAPH_UNDO` (default 20; 0 turns it off). Editor: Undo button and Ctrl+Z.
**Consequences.** Works for every operation with no per-operation code. The list is lost when the
server stops; after a commit, git is the undo. No redo. CLI and agents have no undo (they have git).
Memory: N copies of the model.

## ADR-018 — Deleted elements are recorded in a second file  · stakes: medium
**Context.** Owner request: a separate file that keeps deleted elements and their latest commit.
REQ-STO-02 forbids a file per element; this is one file per model.
**Options.** (a) one JSON object keyed by element id; (b) JSON Lines, one line per event,
append-only, merged by git with `merge=union`.
**Decision.** (b), file `specmodel.deleted.jsonl` next to the model. Each line is one JSON object:
`{"event": "deleted", "id", "at", "by", "lastCommit", "element": {...}, "links": {...},
"folderPath"}`. `lastCommit` is the last commit that changed the model file while it still held the
element (null if the element was never committed); `git show <lastCommit>:specmodel.json` shows it.
When a deleted element comes back (undo, or a merge conflict settled the other way) a line
`{"event": "restored", "id", "at", "by"}` is appended. The tool only ever appends; it never reads
the file to decide anything. `Store.apply`, `undo` and `adopt` write it; the pre-commit check
refuses a commit that removes an element without a matching line in the staged file.
`install-hooks` adds the `merge=union` rule to `.gitattributes`.
**Consequences.** Two branches deleting different elements never conflict in this file. The file is
not signed: it is a convenience index, the proof stays in git history. Deleted links alone (without
their element) are not recorded.

## ADR-019 — Deleting from the model always needs a confirmation  · stakes: low
The editor asks before every delete from the model (element, link, diagram, folder, configuration
entry, user). The server refuses an `element.delete` that does not carry `confirmed: true`, the same
way the CLI needs `--yes`, so the rule does not live in `app.js` alone. Removing an element from one
diagram is not a delete from the model: no pop-up, and Undo brings it back.
The id line in the properties panel gets a copy button (clipboard API; works on 127.0.0.1).

## ADR-020 — Initial element types and the association link  · stakes: low
**Context.** Owner request (2026-11-15): the starting configuration of a new model should offer these
element types: ADR, REQ, NAMESPACE, RISK, ISSUE, B-REQ, U-REQ, CONSTRAINT, TEMPORAL-ADR, FEAT, TEST-E2E,
TEST-INT, ASSET, DOC, and an "association" link type. BRULE is no longer a default type.
**Decision.** `defaults.py` defines them, each with its own colour, icon and label prefix. Keys may now
contain `-` (`validate.KEY`), which the names need. `association` is a solid, arrowless, labelled link
that is not traceable. No link type limits which stereotypes it may connect, and no stereotype limits its statuses
(owner decision: no built-in restrictions; a user adds limits in the configuration, `sources` and `targets` on a
link type, `statuses` on a stereotype). Fields: priority and owner on REQ, B-REQ, U-REQ; owner on ISSUE, CONSTRAINT, FEAT and the
tests; owner on both ADR kinds (a decision date was removed by ADR-029); severity and likelihood on RISK.
**Consequences.** Only models created after this change get the new defaults; an existing
`specmodel.json` keeps its own configuration and is changed through `config.put`. A tool older than
this change rejects a model that uses a hyphenated key. Everything here is editable in the tool.

## ADR-021 — Identity comes from ssh-agent; the editor proves it before it opens  · stakes: high
**Context.** Owner report (2026-11-15): after `ssh-add -D` the editor still opened and worked as
administrator, because identity was read from the public key (a plain file) and the tool signed with the
private key file itself, asking for the passphrase in the terminal. Owner decision: use `ssh-agent` only,
no pointing at key files.
**Decision.** The tool never reads a private key and never asks for a passphrase. It lists the agent's keys
(`ssh-add -L`) and acts with its one key (see below); signing is `ssh-keygen -Y sign` with the
public key, which makes ssh-keygen sign through the agent. `serve` first signs a random challenge and verifies it
(`Store.prove_identity()`); failure stops start-up. Exactly one key must be loaded: with none or with several the
tool refuses and never picks one (owner decision), so there is no way to act under a key by accident. `init`
registers that one key. There is no key path, no `SPECGRAPH_KEY`, no git-config or `~/.ssh` lookup, and no test
stand-in for `ssh-keygen`; tests choose a key through the `Store(key=...)` argument or by loading just one key.
**Consequences.** An empty or unreachable agent locks the tool, as intended. Windows users run it from Git Bash or
start the OpenSSH agent service. While a key is loaded, any program of the same user can ask the agent to sign
(as with Git). A key without a passphrase is still only as safe as its file. The tests run a private agent;
the Windows named-pipe agent is not tested.

## ADR-022 — A lock marks work in progress; anyone may unlock after a confirmation  · stakes: high
**Context.** Owner decisions (2026-11-15): a lock is temporary and means "someone is working here in
isolation, before releasing to the others"; it is an indicator, not ownership. If the person who set it
is gone (left the company, forgot), the others must be able to clear it.
**Decision.**
1. While a folder is locked, only the lock owner changes it, as before, and now only the owner may
   create a link *to* an element in it (or point an existing link at one). Everyone else is refused by the
   same difference check (`rules.check_change`: tool, commit hook, audit). Viewing and placing the element on
   other diagrams stay possible.
2. Anyone may remove a lock, not only the owner or an administrator. The CLI (`--yes`) and the editor (a
   dialog naming the owner, reason and date) ask for a confirmation when the lock is someone else's; unlocking
   one's own lock needs none. `Store.foreign_unlocks` finds such operations. The unlock is a stamped change, so
   history shows who cleared whose lock and when.
3. Taking over a lock is still not possible: unlock first, then lock.
**Consequences.** Links into locked content cannot be added by others, so traceability to a folder under
work resumes after the unlock. Links made before the lock stay, and the owner can still change the meaning
of the content: the tool does not flag such links as stale (a possible later feature). The lock only protects
others once they have pulled it, so lock, then commit and push. There is no expiry; clearing a forgotten lock
is a deliberate act. Replaces REQ-LCK-04 as written (linking to locked content) and the "owner or
administrator" part of REQ-LCK-02.

## ADR-023 — Generated labels are the type prefix plus the first 8 id characters  · stakes: medium · amended by ADR-026
**Context.** Owner decision (2026-11-15): sequential labels (`REQ-014`, highest number plus one) clash when two
branches create elements in parallel, and a number is reused after a delete, so an old reference in a document can
point at something else. A short form of the id works like a short git hash. Four characters were rejected as too
easy to confuse. Eight make a reference to one item almost certain, which also helps reports written by agents.
**Decision.** `ops._auto_label` returns `<labelPrefix>-<first 8 hex characters of the id>`, for example
`REQ-3d6e7863`. If that label is already in use, characters are added one by one until it is unique. An empty
prefix gives no label. Nothing is counted or stored. Labels stay editable and unique on entry. Existing labels are
not changed; the demo model keeps its hand-typed `REQ-001` style labels.
**Consequences.** No clashes between branches and no reuse after deletes, since an id is never issued twice. The
label is not memorable and shows no order. Two 8-character prefixes in the same model are about a 1% chance in
10,000 elements; the longer label then keeps them apart. `sg.py show`, search and the editor already accept an id
prefix, so a label or the plain 8 characters both find the item.

## ADR-024 — No branch rule; the explorer has a stored order  · stakes: medium · **approved by the owner 2026-11-16**
**Context.** Owner decision (2026-11-16), version 0.2.0. (a) The tool must run on any branch, not only on
`docs/specifications`. (b) People want to put the items of the explorer in their own order by dragging; until now the
tree was sorted by name. (c) Folders are opened and closed together with their sub-folders, and the panes of the
editor are resized by dragging the lines between them.
**Decision.**
1. The branch rule of ADR-009 is removed, not made optional: the tool, the commit check and the editor no longer
   look at the branch. The operation `settings.put` is gone and a new model has an empty `settings`. A
   `settings.branch` written by version 0.1 is left in the file and ignored, so no migration is needed. Teams that
   want changes on one branch only protect it on the git server.
2. Folders, diagrams and elements may carry an optional whole number `order`. The explorer shows the sub-folders,
   then the diagrams, then the elements of a folder, each group by `order`, and the items without one after them by
   name. The new operation `folder.order {id, kind, ids}` numbers the items of one kind in one folder (`ops.py`,
   listed ids first). Moving an item to another folder removes its `order`; the editor sends the move and the new
   order as one batch when an item is dropped between two items of another folder.
3. `order` is a place in the tree, not content: it does not set an element's `modified` (ADR-016), and when two
   branches order the same items the merge keeps ours without recording a conflict (one question per item would
   be noise). Lock rules apply: the content of a folder locked by someone else cannot be reordered. A folder's own
   `order` belongs to its parent, so a locked folder can be placed among its siblings by anyone who may change the
   parent (`rules.check_change`).
4. Which folders are open and how wide the panes are is not model data. The open folders live in the page; the
   pane sizes are kept in the browser's `localStorage` and are lost with it. Nothing is written to the file.
**Consequences.** Nothing stops a change on the wrong branch any more. `order` is an optional key, so the format
version stays 2 and version 0.1 still reads the file (it ignores the order and still enforces an old
`settings.branch`). The first reorder in a folder numbers all items of that kind there, which touches several
lines of the file. An order chosen on the other branch can be lost in a merge; drag again. Items of different
kinds cannot be mixed in the tree.

## ADR-025 — The pre-push hook checks only the commits being pushed  · stakes: medium · **approved by the owner 2026-11-21**
**Context.** Owner request (2026-11-21), version 0.3.0. The pre-push hook of ADR-006 audits the whole history on
every push. One old finding then blocks every later push, and the user is pushed towards `--no-verify`, which
skips the check for the new commits too.
**Decision.**
1. The pre-push hook reads the refs git hands it on stdin and audits only the commits that the remote does not have
   yet: for each pushed ref, `<local sha> --not <remote sha> --remotes=<remote>`. A deleted ref is skipped. A new
   branch is checked from where it leaves what the remote already has. Findings in these commits block the push,
   as before.
2. `sg.py audit` run by hand still checks the whole history of `HEAD` and reports every finding. A new form
   `sg.py audit <from> <to>` checks only the commits from `<from>` to `<to>`, both included. `--rev` and `--since`
   stay for scripts.
3. Hooks installed by an older version keep auditing the whole history until `sg.py install-hooks` is run again;
   it replaces its own hooks without `--force`.
**Consequences.** A push no longer re-checks old commits, so an old finding is no longer reported on every push:
it is seen only when someone runs `sg.py audit`. Pushing a branch that is not on the remote yet checks all its
commits that are not on any branch of that remote.

## ADR-026 — Changing an element's type gives it a new generated label  · stakes: medium · **approved by the owner 2026-11-21**
**Context.** Owner request (2026-11-21). After a type change (ADR to REQ) the label still shows the old prefix
(`ADR-3d6e7863`), which reads as the wrong type. ADR-023 said existing labels are never changed.
**Decision.** When `element.update` changes the stereotype and the call does not pass a `label`, the label is
replaced by a new generated one for the new type (`ops._auto_label`, ADR-023), for example `REQ-3d6e7863`. This
applies to every old label, also a hand-typed one such as `ADR-001`. A new type with an empty prefix gives no
label. A `label` passed in the same call wins. ADR-023 is amended: labels are not changed, except on a type change.
**Consequences.** The label always matches the type after a type change. A reference to the old label in a
document, commit message or report no longer finds the element; the id prefix still does. Hand-typed labels are
lost on a type change; type the label again if it is still wanted.

## ADR-027 — Editor: multi-selection, alignment and a snap grid  · stakes: low · **approved by the owner 2026-11-21**
Ctrl+click adds or removes a node of a diagram from the selection; Shift+drag on the empty canvas selects every node
touching the rectangle. A selection moves as one: its nodes and the bend points of links between them move
together, links to other nodes follow while dragging, and the result is one `diagram.layout` batch (one undo
step). Alignment lines the selected nodes up with the last selected node (the set of alignments is in ADR-028). The grid size and the snap switch are view state kept in the browser (like the pane
sizes, ADR-024); nothing is stored in the model. Everyone starts with the same default: a 20-pixel grid, snap on. Snapping puts the top-left corner of a node on the grid when it is created or moved (in a group move: the dragged
node; the others keep their distance to it) and the lower-right corner when it is resized. Alignment is not snapped:
the edges or centres must line up exactly. While snapping is on, the grid is shown as dots in place of the plain background dots; it is not exported.

## ADR-028 — Editor: an overview of the diagram and six alignments in a submenu  · stakes: low
Owner request (2026-11-21). **Overview:** a small map of the whole open diagram at the bottom right of the canvas,
with a box for the part in view. A click there centres the view on that point; dragging the box moves the view. It
scales to fit the diagram and the view together, keeps that scale while dragging, draws nodes in their type colours
and links as straight lines, and is not exported. An *Overview* switch in the diagram tools hides it; the browser
keeps that choice (view state, like the grid). It covers a corner of the canvas: pan or hide it to reach what is
under it. **Alignment** replaces the two centre alignments of ADR-027 with six, in a submenu Align ▸ Horizontal
(left, center, right: Ctrl+Shift+1/2/3, same x of an edge or the centre) and Align ▸ Vertical (top, center, bottom:
Alt+Shift+1/2/3, same y). This swaps the meaning of the earlier names: *vertical center* (Alt+Shift+2) now lines
centres up in one row, *horizontal center* (Ctrl+Shift+2) in one column. The menu helper gains submenus
(`[label, [items]]`), opened on hover and to the left near the right edge of the window.
**Export and zoom** (owner request, same day): *Export SVG* and *Export PNG* move into an *Export* menu, which also
copies the diagram to the clipboard as a PNG image (Clipboard API; the editor's 127.0.0.1 address counts as a secure
origin). A PNG is drawn at twice the size, less when that would pass the browsers' canvas limits (16000 pixels a side,
64 million pixels in all), so a very large diagram is scaled down instead of failing. *Fit* and the wheel zoom out to
2% instead of 20%: text is unreadable there, but the whole diagram fits; nothing else depends on the zoom. The snap
dots are not drawn when they would be closer than 4 screen pixels.

## ADR-029 — No decision date field; notes mark, Shift+click and a tab icon  · stakes: low
Owner decisions (2026-11-21). **Decision date:** the default ADR and TEMPORAL-ADR types no longer have a typed
`decisionDate` field. Every element already records its last change (`modified`, ADR-016), and a date that matters
for a decision goes into its notes. Only new models are affected; an existing model keeps the field and its values
until someone deletes the field under Configure → Stereotypes. The example model is rebuilt without it.
**Notes mark:** an element whose notes are not blank shows a scroll badge (📜 in a blue circle) at the top right of its box (left of
the lock badge when both are shown) and a 📜 in the tree; the tooltip shows the first 300 characters of the notes. The badge
is part of the drawing, so it is also exported. **Shift+click** on a node adds or removes it like Ctrl+click; a Shift
press that moves more than 3 pixels is a rectangle selection, as before. **Tab icon:** `web/favicon.svg`, a page with a
small graph on it (the owner's pick of four designs), served as one more file of the fixed static list (`server.STATIC`); `/favicon.ico` still answers
204 for browsers that ask for it.

## ADR-030 — Auto size: whole text visible, always landscape  · stakes: low
Owner request (2026-11-21). **Rule** (`app.js`, `fitSize`): fonts never change. The width of a node is a minimum
(190 for a new one); it grows when the top line («type» and label), the status pill or the longest word of the
topic would not fit. The topic is wrapped at that width and the height is just enough for all its lines, the top line
and the pill (an ellipse needs more, its text area is smaller). The box is always landscape: width / height above
1.2, never equal; when the text would need a portrait box the width grows instead, in grid steps when snapping
(10 pixels otherwise), and both sides end on the grid. **When:** with *Auto size* on (diagram tools, kept by the
browser like *Snap*, on by default) a node is fitted when it is placed, when the element's topic, label or type
changes (on every diagram it is on, in the same change as the edit, so one undo step; diagrams in a folder locked by
someone else are left alone, since their change would refuse the whole edit), and while its width is dragged (the
height follows; dragging the height alone does nothing). *Fit to text* in the context menu fits one node or a
selection whatever the switch says. With the switch off, sizes are manual and any shape is allowed. **Limit:**
text is measured in the browser, so a change made with `sg.py apply` or by an agent is not fitted; *Fit to text*
fixes that later. For a type change the editor measures the label the server will generate (ADR-026).
**Additions (same day):** the label ends left of the lock and notes badges, and the fitted width leaves them that room.
Switching *Auto size* on fits the selected nodes at once. Ctrl+A selects every node of the open diagram; the tree
shows the selected elements grey-green and the last selected (the alignment reference) blue, each with a bar at the left.
**One selection for explorer and diagram:** Ctrl+click and Shift+click on an element row add or remove it, as on the
diagram (Shift does not select a range). The explorer shows every selected element; the diagram works on those that are
on it, and the last of those is its alignment reference. Dragging a selected row takes all selected elements: into a
folder, before or after an element (as a block, in tree order), or onto the diagram (those not yet on it, in rows of
four from the drop point, fitted when Auto size is on). Each drop is one change. *Fit* keeps
the corner of the overview free: it fits the diagram beside or above the overview, whichever gives the larger picture.

## ADR-031 — A merge refuses a side that was edited outside the tool  · stakes: medium · **approved by the owner 2026-11-21**
**Context.** Security review of 0.3.0 (`docs/SECURITY-REVIEW.md`, point 1). The merge driver and `resolve` merged two
versions without looking at their stamps and signed the result under the person merging. A model edited by hand on
another branch was carried in without a warning; the merged file and the merge commit then looked intact, and only a
full `sg.py audit` still showed the hand edit at its own commit. Since ADR-025 the pre-push hook no longer re-checks
commits the remote already has, so such an edit could go unnoticed for a long time.
**Options.** (a) leave it and tell people to run `audit`; (b) warn and merge anyway; (c) refuse the merge when either
side fails the integrity check; (d) run the full commit check (rules against the merge base) on each side.
**Decision.** (c). Before merging, the driver and `resolve` check our and their version the way the editor checks
the working file (`stamp.check_integrity`): the content must match its stamp, and the stamp must be signed by a key
of the named user in that version's own user list. If either fails, nothing is written, the driver exits with an
error, and git reports the model file as conflicted with our version left in place. The message names the side and
tells the user to `git merge --abort` and have that branch repaired (its author runs `sg.py adopt` there, which
re-checks the rules against that branch's last commit, or restores the file from git). The merge base is not
checked: it is already part of both histories. (d) was rejected: the driver sees three file versions, not the
commits between them, so it cannot tell whose change is whose.
**Consequences.** The common case (a hand edit that kept the old stamp) can no longer be merged in silently. A
forger who adds their own key to their side and signs with it still passes this check, as with the working file;
the commit hook and `audit` catch that, because they verify against the previous commit's user list (ADR-003).
Merges of versions written by the tool are unchanged.

---

# Added 2026-11-22 — for 0.4.0, approved by the owner

Plan and reasons: `docs/PLAN-0.4-AI-LAYER.md`. Measurements: `evals/results/BASELINE.md`.

## ADR-032 — A derived SQLite index and a read-only `sql` command for agents  · stakes: high · **approved by the owner 2026-11-22**
**Context.** Agents read the model as JSON, or through `search`/`show`/`trace`/`impact`/`matrix`/`validate`. The
baseline (Sonnet, 2026-11-22) answers every question one of these commands covers, at every size. Questions without
a command (elements without links, links into locked folders, near-duplicates, counts over the whole model) cost
90–145K tokens at 1 000 elements and fail at 10 000 (mean F1 0.85), where `validate` and `search ""` print more than
an agent can read and agents fall back to forbidden workarounds. A 10K-element model is about 7 MB, roughly 2M
tokens: reading the file is no longer an option. `CLAUDE.md` lists "index generation" as not in scope; ADR-015 kept
the door open for an index that reads the file as it is.
**Options.** (a) more query commands, one per kind of question; (b) a digest file of the model; (c) an MCP server;
(d) a graph database; (e) a derived SQLite database (Python's `sqlite3`, standard library) plus one command that runs
a read-only query and caps its output; (f) embeddings.
**Decision.** (e).
1. **What it is.** `<model folder>/.specgraph/<model file name>.db`, built from the model file by `specgraph/index.py`.
   It is derived and disposable: never committed (the tool writes `.specgraph/.gitignore` with `*`), never edited,
   never read to decide anything a change depends on, and never a source of truth. Deleting it loses nothing.
2. **When it is built.** `sg.py index` builds it. `sg.py sql` rebuilds it first when it is stale. Stale = the sha256
   of the model file's bytes, the index schema version or the tool version differs from what the index records. No
   rebuild after `apply`, and the editor server never builds it.
3. **How.** One transaction into a temporary file in `.specgraph/`, then `os.replace` over the old one (retried
   briefly on Windows while a reader holds it). Readers never see a half-built index.
4. **Content.** Elements (summary), their notes and custom fields, links, folders with paths and effective locks,
   diagrams and which elements they show, users and roles, the configuration (stereotypes, statuses, link types,
   fields, coverage rules, with their descriptions, ADR-033), coverage violations computed by
   `validate.coverage_violations`, a full-text index (FTS5) when the Python build has one, and a table describing
   every column. Deleted elements are not indexed (ADR-018: the log is not read to decide anything). Logic stays in
   Python: folder paths, effective locks and coverage come from the existing code, not from SQL re-implementations.
5. **`sg.py sql "<query>"`.** Opens the index read-only three ways: URI `mode=ro`, `PRAGMA query_only`, and an
   authorizer that allows reading only (no `ATTACH`, no writes, no schema change, no pragma that writes); extension
   loading stays off; a time limit stops a runaway query. Output is capped, says how many rows were left out, and
   is text or `--json`. The caps are configurable (owner, 2026-11-22): `--limit N` (rows) and `--width N`
   (characters a cell) per call, `SPECGRAPH_SQL_LIMIT` and `SPECGRAPH_SQL_WIDTH` for the environment, defaults 50
   and 200 (like `--undo` / `SPECGRAPH_UNDO`). 0 means no cap.
   `sg.py sql --schema` prints the tables and what each column means, from the index itself.
6. **Integrity.** The index is built even when the model's stamp does not match (reading is allowed today too);
   it records that and `sql` prints a warning line.
7. The existing query commands stay as they are. No other new query command: one is added only when the
   evaluations show agents repeatedly getting the same query wrong.
**Consequences.** One new standard-library dependency (`sqlite3`, part of CPython). An extra folder `.specgraph/`
next to the model, outside git. The model file stays the only source of truth; the write path (`Store.apply`) does
not change. A Python build without FTS5 still builds the index, without full-text search (`LIKE` still works). Agents
must write SQL; `docs/AGENTS.md` gets a short guide. `CLAUDE.md` "Not in scope" changes from "index generation" to
"generated documents or files kept in the repository" (the derived index is allowed). ADR-014 is amended accordingly.

## ADR-033 — Every stereotype, status and link type has a description; format version 3  · stakes: high (format change) · **approved by the owner 2026-11-22**
**Context.** An agent knows the keys of a model (`REQ`, `approved`, `implements`) but not what they mean in this
project. Owner decision (2026-11-22): a free-text description per type, always present, empty when nobody wrote one.
Coverage rules already have `description` (max 500 characters).
**Decision.**
1. `config.stereotypes.<K>`, `config.statuses.<K>` and `config.linkTypes.<K>` get `description`: text, at most 2 000
   characters, required in format 3, `""` when empty. The tool stores it and shows it; it never interprets it.
2. `formatVersion` becomes 3. A version-1 or -2 file is still read; the first change through the tool (and a merge)
   upgrades it in `ops.upgrade`, adding `description: ""` where it is missing. `config.put` sets `""` on a new entry
   without one. Tools before 0.4.0 refuse a version-3 file ("unsupported formatVersion"), as with ADR-016.
3. The default configuration (ADR-020) ships short generic descriptions for its stereotypes, statuses and link types
   (owner decision, 2026-11-22). Existing models keep `""` until someone writes one.
4. Editor: one *Description* text area in the configuration dialog for the three kinds; shown as the tooltip of a
   type in the explorer.
5. No glossary feature (owner decision, 2026-11-22). A project that wants one models it with its own stereotype and
   says so in that stereotype's description.
**Consequences.** Every model written by 0.4.0 needs 0.4.0 or later: everyone working on one repository upgrades
together (CHANGELOG and README say so). The upgrade adds one line per stereotype, status and link type, once. The
merge of a version-2 and a version-3 side upgrades the result. Descriptions are part of the model: signed, merged per
entry like the rest of the configuration, and changeable by any user (REQ-CFG-01).

---

# Added 2026-11-22 — Layer 2 of 0.4.x (AI labels), approved by the owner

Gate decision and reasons: `docs/PLAN-0.4-AI-LAYER.md` (Phase 6, §5 Q3–Q11). Measurements: `evals/results/INDEX.md`.

## ADR-034 — AI labels: a controlled vocabulary and per-element labels in a second, signed file  · stakes: high (new file, new write path) · **approved by the owner 2026-11-22**
**Context.** With the index (ADR-032) agents answer structural questions at any size. What remains is retrieval by
meaning: an agent finds what it has words for. At 1 000 and 10 000 elements, 3 of 11 missed concept elements were
true meaning misses ("a resident downloads all data held about them" is never called personal data), and finding
requirements that say the same thing in other words (Q11) is not a query at all. The owner decided (2026-11-22) to
build AI labels: a controlled vocabulary of concepts that an agent assigns to elements once, so later agents filter
exactly (`WHERE label = 'personal-data'`) instead of re-reading text. Principles kept from the draft plan: the model
stays the human-owned source of truth; labels find, specs answer; labels are AI-owned metadata (people ask an agent,
they do not edit labels by hand); specgraph never calls a language model and stays standard-library only.
**Options.** (a) labels inside `specmodel.json` (every relabelling would be a model change, signed, locked, merged
and shown as a spec change); (b) an unsigned side file (anyone could change the admin-only vocabulary unnoticed);
(c) a second file next to the model, written only by the tool and signed like the model; (d) embeddings (heavy
dependencies, weak for exact filtering; rejected in the draft plan).
**Decision.** (c).
1. **Files.** `<model base>.ai.json` next to the model (`specmodel.ai.json`) and `<model base>.ai.log.jsonl`. Both
   tracked in git; both `linguist-generated` (`install-hooks` adds the attributes). Canonical serialization as the
   model (sorted keys, LF). The tool creates the AI file on the first AI operation; without it everything works as
   in 0.4.0.
2. **Content of the AI file.** `format: "specgraph-ai"`, `formatVersion: 1`, `vocabVersion` (whole number, raised by
   every vocabulary change), `promptVersion` (of the prompt text the tool ships), and:
   - `vocabulary`: `{<label key>: {label, definition, parent?, retired?, changed}}`. Keys follow the configuration
     key rule; `definition` one line, at most 300 characters; `parent` an existing key (two levels at most);
     `changed` = the `vocabVersion` at which the entry was added or its meaning last changed. Target 100–200
     entries; retired entries stay so old labels can be read.
   - `labels`: `{<elementHash>: {v: <vocabVersion>, labels: [keys], by: <user>, model: <text>, elements: [ids]}}`.
     `model` is the name of the language model the agent reports; it is recorded, not checked. `elements` (added in
     implementation, Phase 7) lists the elements labelled with that content, so an element whose content changed
     still shows its last labels, as stale.
   - `rules`: `{<id>: {element, label, kind: "never" | "always", reason, by, at}}`: people's corrections ("never
     label REQ-12 security"), applied by every later labelling.
   - `stamp`: the same mechanism as the model (`stamp.make_stamp` / `check_integrity`), verified against the user
     list of the model file. The signer must be a registered user of the model.
   Findings and dismissed findings (Phase 11) are added by an amendment of this ADR when that phase is designed.
3. **Element hash** (owner, Q5). `elementHash` = sha256 of the canonical JSON of `{stereotype, topic, notes,
   fields}`. Status, folder, label, links, `modified` and `order` are left out: they do not change what an element is
   about, so a status change or a move keeps its labels. Elements with the same content share an entry (labels are a
   cache keyed by content). A label entry is **current** for an element when its hash matches and every label in it
   is active and unchanged since the entry was made (`changed <= v`); otherwise the element's labels are **stale**.
   So a vocabulary change makes stale only the elements carrying a label it retired, merged, split or redefined.
   Adding a label makes nothing stale; to apply a new label to elements already labelled, an administrator asks for
   a pass over them (`ai todo --label-new` lists the elements an agent should reconsider, by full-text match on the
   new label's words, or `--all`).
4. **One write path:** `sg.py ai apply '<ops>'`, mirroring `apply`: load both files, check integrity, apply the
   operations, check who may change what on the difference of the two AI file states (one function, shared by the
   tool, the commit hook and the audit), sign, save, append to the log. Operations:
   - `ai.label.set {element, hash, labels, reason?, confidence?}` — any registered user (agents run as a user).
     Refused when `hash` is not the element's current hash, a label is not an active vocabulary key, or a rule
     forbids it; an `always` rule adds its label. Same labels again → no change (idempotent).
   - `ai.vocab.add/update/retire/merge/split` and `ai.rule.set/delete` — **administrators only** (owner, Q3). Each
     vocabulary change raises `vocabVersion` and sets `changed` on the entries it touches; a merge or split
     rewrites nothing in `labels`, it only makes the entries carrying the old keys stale.
   - `ai.gc` — administrators: drop label entries whose hash no current element has.
   AI operations do not touch spec content, so folder locks (ADR-022) do not apply to them.
5. **The log** `specmodel.ai.log.jsonl`: one line per operation (who, when, which, reason, confidence, model, a run
   summary). Append-only, `merge=union`, not signed, never read by the tool to decide anything (like ADR-018).
6. **Work packets for agents** (the tool prepares, the agent thinks, the tool checks):
   - `sg.py ai todo [--limit N]`: JSON with the prompt text, the active vocabulary, the rules, and the elements whose
     labels are stale or missing (label, type, topic, notes, fields, hash), each with up to 10 neighbours over
     traceable links, 1 hop, given **light**: label, type, topic and their current labels only (owner, Q6, adjusted
     for cost). Default `--limit 1000` elements (about 25K tokens of synthetic text), because the fixed cost of an
     agent run (about 55K tokens in Claude Code) dominates small packets.
   - `sg.py ai todo --vocab`: for building or revising the vocabulary when no agent can read every element (owner,
     Q10): counts per type and folder, the existing vocabulary with label counts, and samples of topics per folder
     and type, capped. The agent proposes `ai.vocab.*` operations; only an administrator can apply them.
   - `sg.py ai status`: counts of current, stale and unlabelled elements, vocabulary size and version.
   `docs/AGENTS.md` describes a labelling pass. Which models to use is the user's choice (owner, 2026-11-22): the
   guide recommends a cheaper model for routine labelling and a stronger one for vocabulary work and reviews, and
   names the assumption made for this project's evaluations (Sonnet for labelling, Opus as the stronger model),
   to be changed if the cost is too high. The tool records the model name; it does not choose it.
7. **Index** (ADR-032 amended): the freshness key adds the sha256 of the AI file; new tables `ai_vocabulary(key,
   label, definition, parent, retired)` and `ai_labels(element, label, stale)`, one row per element and label,
   `stale = 1` when the entry is not current; `columns_doc` describes them. The log is not indexed. Labels are never
   used by validation, coverage, locks or any decision of the tool.
8. **Checks.** `sg.py check --staged`, the pre-commit hook and `audit` also check a staged or committed AI file: the
   stamp matches, the signer is a registered user of the model, and vocabulary and rules changed only by an
   administrator. Putting AI changes in their own commits is documented advice, not enforced (owner, Q7).
**Consequences.** One more tracked file, about 100 bytes per labelled element (about 1 MB at 10 000 elements) and a
log that grows with every pass; `ai.gc` and `linguist-generated` keep it manageable. Cost is borne by whoever runs
the agent: a first pass reads every element once (about 240K tokens of text at 10 000 synthetic elements; real notes
are usually longer), plus about 55K per agent run; afterwards only changed elements and their neighbours are
relabelled. A person without an AI agent loses nothing: their edits only make labels stale. Older tools ignore the
AI file. Labels can be wrong; they are a retrieval aid, and the agent guide tells agents to combine them with
full-text search and links.

## ADR-035 — Merging the AI file  · stakes: high · **approved by the owner 2026-11-22** · amended by ADR-038
**Context.** The AI file (ADR-034) lives in git and is changed on every branch where someone labels; vocabulary and
rules change rarely and only by administrators. A plain text merge would conflict on every parallel labelling pass.
There is no branch rule (ADR-024), so "main's vocabulary wins" from the draft plan is not available (owner, Q3).
**Options.** (a) text merge; (b) always keep one side; (c) a merge driver that treats labels as a cache and the
vocabulary as configuration.
**Decision.** (c), `merge=specgraph-ai` in `.gitattributes` (`install-hooks` adds it), with `sg.py ai resolve` for a
merge that ran without the driver.
1. Each side must pass the integrity check of ADR-031 (stamp matches, signed by a registered user of that side's
   model); otherwise nothing is written and the file is left conflicted with a message naming the side.
2. `labels`: union per element hash. Same hash on both sides with different entries: the entry with the higher `v`
   wins; equal `v` → the entry is dropped (the element becomes stale and is labelled again later). Never a conflict.
3. `vocabulary` and `rules`: three-way per key against the base. A key changed on one side takes that side. A key
   changed on both sides differently takes the side with the higher `vocabVersion`; with equal versions it is a
   **conflict**: the driver keeps ours for that key, lists the conflict and exits non-zero, and an administrator
   settles it with `ai.vocab.update` before committing.
4. `vocabVersion` of the result: the higher of the two when only one side changed the vocabulary; one more than the
   higher when both did. Each vocabulary entry keeps the `changed` of the side it came from, so only labels that
   touch a changed entry become stale.
5. The merged file is signed by the person merging, as the model's merge driver does. The log merges with
   `merge=union`.
**Consequences.** Parallel labelling never needs a person. Administrators changing the same vocabulary key on two
branches with the same version is the only conflict. After a merge with vocabulary changes on both sides, the next
`ai todo` relabels the affected elements. The merge driver for the model (ADR-031) is unchanged.

## ADR-036 — Findings: an agent reviews the specs through the labels  · stakes: medium · **approved by the owner 2026-11-22**
**Context.** ADR-034 left findings for the review phase. Labels group elements by concept across folders, so an
agent can read one concept's elements together and spot problems the folder tree hides: requirements that say the
same thing, a concept with requirements but no tests, contradicting statements, the same thing named three ways, an
element that sits apart from its neighbours. Labels derive from the specs, so a finding that only cites labels would
be circular; and a finding nobody acts on must not come back on every run.
**Options.** (a) print findings only, keep nothing; (b) store them in the AI file, signed and checked; (c) write them
into the model as ISSUE elements.
**Decision.** (b). The model is never changed by a review; (c) would turn an agent's opinion into spec content.
1. **Packet:** `sg.py ai review [--label KEY] [--limit N] --out FILE`: per concept (all, or one), its elements with
   type, status, folder path, topic, notes and fields, the traceable links among them and light links outward, the
   open findings and dismissed signatures for those elements, and a prompt. Concepts are taken largest first; `--limit`
   caps elements per packet (default 300).
2. **Findings in the AI file:** `findings: {<id>: {kind, elements: [ids], hashes: [element hashes when found],
   evidence: [{element, quote}], suggestion, ops?, by, at, model}}` and `dismissed: {<signature>: {kind, elements,
   reason, by, at}}`. Kinds: `missing-link`, `gap`, `contradiction`, `duplicate`, `terminology`, `misplaced`.
   `ops` is an optional `sg.py apply` batch a person may run; the tool never runs it.
3. **Checks on `ai.finding.add`:** every listed element exists; at least one quote per listed element, each quote at
   least 12 characters and found (case and spacing ignored) in that element's topic, notes or field values — evidence
   from the specs, not from labels; two or more elements for `missing-link`, `duplicate` and `contradiction`; refused
   when the signature (kind + sorted element ids) was dismissed, or an open finding has the same signature.
4. **Lifecycle:** `ai.finding.dismiss {id, reason}` moves it to `dismissed` (never raised again);
   `ai.finding.close {id, note?}` removes a finding that was acted on (the log keeps it). A finding whose elements'
   hashes changed is shown as stale (possibly already fixed).
5. **Who:** `ai.finding.*` operations are administrators only, so findings and dismissals enter git only through an
   administrator (draft plan: "anyone runs locally, only the maintainer commits"). Anyone can run `ai review` and
   read or act on what the agent reports.
6. **Index:** `ai_findings(id, kind, suggestion, stale)` and `ai_finding_elements(finding, element, quote)`;
   `columns_doc` describes them.
7. **Merge** (ADR-035 extended): `findings` and `dismissed` three-way per key like `rules`; a finding dismissed on
   one branch and kept on the other ends dismissed.
**Consequences.** The AI file grows with open findings; closing and dismissing keep it small, the log keeps history.
Reviews cost tokens per concept, so they are run on request, not on every change. Findings are advice: nothing in the
tool reads them to decide anything.

## ADR-037 — AI labels stay optional; the guide tells agents to use them when present  · stakes: medium · **approved by the owner 2026-11-23**
**Context.** Phase 12 (`evals/results/LABELS-EVAL.md`): on the 1 000-element model, agents with labels found 87% of the
concept elements that never use the concept's words (33 of 38, steady between runs), against 37% without (14 of 38,
spread from 0 to 100% per concept); mean F1 on concept questions 0.95–0.97 against 0.84–0.86. Near-duplicates and all
structural questions do not need labels. Labels cost tokens: ~470K for a first pass at 1 000 elements (vocabulary
with Opus, labels with Sonnet), ~3.4M estimated at 10 000, ~130K per vocabulary revision; answering costs ~5K more
per concept question. Remaining errors are judgement about the question, not retrieval.
**Options.** (a) labels on by default: `init` creates an AI file and the guide makes labelling part of every change;
(b) optional: a project decides to label, the tool and guide support it, and agents use labels when the index has
them; (c) drop Layer 2.
**Decision.** (b).
1. The tool never requires an AI file; everything works without one (as tested since Phase 7).
2. `docs/AGENTS.md` keeps telling agents to read `ai_vocabulary` and use `ai_labels` together with full-text search
   when the index has labels, and how to run labelling, revision and review passes.
3. `README.md` says when labels pay off: large models, searches by meaning across folders, people asking "everything
   about X"; and what they cost, with the measured numbers.
4. Labelling is run on request (or by a project's own automation), never by the tool or its hooks; stale labels never
   block a change.
**Consequences.** Projects that do not label lose nothing. Projects that do get stable concept search at a one-off
cost and a small upkeep. The decision is revisited if a measurement on a real model, or at 10 000 elements, shows a
different balance.

---

# Added 2026-11-29 — approved by the owner

## ADR-038 — The hooks check every model listed in .gitattributes  · stakes: medium · **approved by the owner 2026-11-29**
**Context.** `install-hooks` writes one model path into `pre-commit`, `pre-push` and the AI merge driver. Running it
for a second model of the same repository replaces the first, without a message. Tried 2026-11-29: after installing
for model A and then B, a hand edit of A was committed without a finding. A user cannot choose the model per commit
either, and should not have to: a commit must be checked for every model it changes. Merging the model files already
works for several models, because that driver gets its files from git.
**Options.** (a) leave it and document "one model per repository"; (b) one hook line per model, kept in each clone
(a clone where someone forgot one model does not check it); (c) recognise models by content, checking every JSON file
whose `format` is `specgraph-model` (this would also check stored examples and test models, which are signed by
throwaway keys and fail when rebuilt); (d) the list that already exists: the lines `<path> … merge=specgraph` that
`install-hooks` writes to the repository's `.gitattributes`, committed and the same for everyone.
**Decision.** (d).
1. **Which models.** A model is *listed* when the `.gitattributes` in the root of the repository has a line for its
   path with `merge=specgraph`. `install-hooks` adds the line for the model of the call (`--file`), as today, and
   leaves the others. Lines are read as exact paths. `install-hooks` refuses a model path (inside the repository) with
   a space, a wildcard or a quote character, because git would not read its line as that path. Files that are not
   listed (stored examples, playgrounds) are not checked, unless named with `--file`.
2. **Commit.** `sg.py check --staged` covers every model listed in the staged `.gitattributes` or in the one of `HEAD`,
   plus the one of an explicit `--file`, and runs today's check on each: model, deleted-elements log and AI file. It is
   silent about a listed model that the commit does not change or that does not exist. Findings name the model; one
   finding blocks the commit.
3. **A line cannot be removed while its model is tracked.** A commit that removes the line of a model, while the model
   file stays in git, is a finding. To stop checking a model, remove the file from git in the same commit
   (`git rm --cached` keeps it on disk). A merge commit is compared with each parent: a line either parent has must
   stay.
4. **Push.** `sg.py audit --push` reads the list in every pushed commit that changes `.gitattributes`, in its parents
   and at the pushed tips, adds the model of an explicit `--file`, and audits each of these models over the pushed
   commits (ADR-025). The rule of point 3 is checked there too, so it also holds when the commit hook
   was skipped or missing.
5. **By hand.** `sg.py check` (without `--staged`) and `sg.py audit` stay about one model. `sg.py audit --all` covers
   every model that was listed in any commit of the audited range, and the rule of point 3.
6. **Hooks of older versions need no new installation.** They call `check --staged` and `audit --push` with one
   `--file`; the new tool checks all listed models in these calls anyway. Hooks keep this form, which also works with
   an older copy of the tool on another branch.
7. **AI merge driver.** Installed as `ai merge-driver %O %A %B %P`, without a model path; the model is the listed one
   whose AI file is `%P`. An old driver setting (no `%P`) cannot say which file is merged and is always refused: git
   reports a conflict, and the message says to run `install-hooks` (owner decision: force it here, not for the hooks).
8. **Not changed.** File format, stamps, locks, identity, the checks themselves, and which model a command opens.
**Consequences.** Nobody chooses models per commit, and a second model is protected as soon as its line is committed.
Wherever hooks of any version are installed and run the tool of this version, all listed models are checked. Not
covered, as today: a clone without hooks, a commit with `--no-verify` (the pre-push check then finds it, and a full
`audit --all` later), and hooks that run an older copy of the tool outside the repository. Renaming a model file means
removing one and listing another: it starts a new history, as today. A push costs one history walk per listed model.
Links between models stay impossible.
**Amends** ADR-006 (what the hooks run) and ADR-035 (how the driver finds the users).
**Requirement.** REQ-CHK-06. **Tests first:** two models, a hand edit of either is blocked at commit and at push; a
removed line is blocked at commit, at push (commit hook skipped) and in a merge, and allowed when the file leaves git;
listed, hand-edited and unlisted within one push is blocked; an unlisted model and a listed but missing one are
ignored; deleted-elements log and AI file of the second model are checked; hooks in the old form check all models; AI
labels of two models merge, each with its own users; the old driver form is refused;
paths git cannot list are refused; `audit --all`.

## ADR-039 — Agents must read a model through the tool  · stakes: low · **approved by the owner 2026-11-29**
**Context.** The guides named opening the JSON file first and the index (ADR-032) second. An agent (Haiku) asked to
explain `specgraph-model.json` read the JSON file and used neither the index nor `ai status`; it followed the guide.
Owner decision (2026-11-29): the AI layer was made to be used; the guidance is mandatory, and skipping it is a
violation.
**Options.** (a) leave both ways equal; (b) make reading through the tool mandatory in the guides; (c) also block
opening the file with a hook of one agent product; (d) make the file unreadable without the tool.
**Decision.** (b).
1. Agents read a model only through `sg.py` (`sql`, `search`, `show`, `trace`, `impact`, `matrix`, `history`,
   `validate`, `ai …`), whatever its size. They start with `sql --schema` and `ai status`.
2. Labels stay optional for a project (ADR-037). When a model has labels, using them for questions about a topic is
   mandatory for agents; they remain an aid, and the specs answer.
3. Opening the file is allowed only when the tool cannot read it or a person asks for the raw file, and the agent says so.
4. The rule is in `docs/AGENTS.md`, in `CLAUDE.md` (a hard rule here) and in `README.md`, with text for other projects.
**Consequences.** The rule can be broken: a file can always be opened, and nothing detects it. (c) covers one product
and can be bypassed with a shell; it can be added in a project without changing the tool. (d) would give up plain JSON
(REQ-STO-01). REQ-STO-08 is reworded.

## ADR-040 — A model that was removed continues when it is added again  · stakes: medium · **approved by the owner 2026-11-29**
**Context.** Security review of 0.4.0, point 19 (`docs/SECURITY-REVIEW.md`). The first version of a model is trusted as it
is, because nothing earlier says who its users are (ADR-003). The checks call a version the first one when no parent
commit has the file. So removing the file in one commit and adding one of the same name in a later commit starts over:
an unregistered person can add a model with themselves as administrator, and commit check, push check and `audit`
accept it with a note. Tried on 0.3.1 and 0.4.0. A parent version that cannot be read has the same effect. Anyone who may push
can do this. The same happens by accident: someone deletes the file, runs `init` again under the same name, and the earlier
users, locks and elements are gone with a note only. The owner weighs the accident higher than the impostor: the tool is
meant for trusted people on a protected repository.
**Options.** (a) leave it and tell people to read the notes; (b) refuse every re-added model; (c) allow removing a model
only for administrators (a removed file carries no signature, so this cannot be checked); (d) compare a re-added model
with its last earlier version.
**Decision.** (d).
1. **Last earlier version.** When no parent commit has a readable version of the model file at this path, the checks take the
   most recent readable version of the same path in the history behind that commit (all sides of merges). Only when there is
   none is it the first version, trusted as it is (ADR-003).
2. **What is checked.** The re-added version is checked against the earlier one like any change: signed by a user of the
   earlier version, users changed only by an administrator of it, folder locks of others respected. The deleted-elements
   log is not required, since the whole model was removed in a commit of its own.
3. **Where.** `check --staged` (also when a merge has it on the other side only), `audit` in all its forms, and the push
   check. `adopt` uses the same earlier users, so it refuses where the commit would be refused. `init` refuses for anyone
   but an administrator of the earlier version, also before anything is committed, and names the command that brings the
   earlier model back; for such an administrator it warns. The commit prints how many elements of the earlier version are
   missing.
   A model that was ever listed in `.gitattributes` and is in git must have its line (ADR-038): without it, a model added
   again would not be checked at all. Commit, push and `audit --all` check this.
4. **AI file.** Its signer and administrators are checked against the users of the earlier model version in the same way.
5. **Message.** A refused re-added model says which earlier commit it is compared with, and that a new model needs a new file
   name or an administrator of the earlier one.
6. **Not changed.** Removing a model stays possible for everyone who may commit. File format, stamps, merge and editor are
   not changed. A new name starts a new history, as today.
**Consequences.** The user list can no longer be replaced by removing the file. Someone who wants to start over under the
same name needs the key of an administrator of the earlier version, or uses another name; if all those keys are lost, only
another name is left. Old histories in which this happened without such a key are now reported by `audit`. In a shallow
clone the earlier version may be missing, and the model then counts as the first version, with the note as today. One
more git call per commit and for each version without a parent version. **What this does not stop** (as before, ADR-003): a
merge of an unrelated history, or of a branch from before the first version, that brings its own first version of the file;
committing an older version again that an administrator signed (`git revert` must work); rewriting history; a model under
a new name; anyone who may push and changes the tool itself. Whoever lets people work on a repository whom they do not
trust must protect the branch and review the changes there.
**Amends** ADR-003 (when a version is the first one) and ADR-038 (a line that is missing).
**Requirement.** REQ-INT-06. **Tests first:** removed and re-added by an unregistered user: refused at commit, at push (in
one push and in two) and by `audit`; by an ordinary user who makes themselves administrator: refused; by an
administrator of the earlier version, also as a fresh model: accepted; locks of others are respected; removed on one
side of a merge and re-added on the other; an unreadable version in between; a removed model's AI file re-added; `adopt`
refused; a new name and a truly first version still start as today.

## ADR-041 — A diagram can show other diagrams as boxes  · stakes: medium · **approved by the owner 2026-11-29**
**Context.** Owner request for 0.5.0: dropping a diagram from the explorer on an open diagram puts a box there; a click
selects that diagram in the explorer, a double-click opens it. A diagram stores layout only: `nodes`, keyed by element id.
**Options.** (a) boxes in `nodes` next to the elements: every reader of `nodes` (validation, index, search, 0.4.0) takes
a key for an element, so this needs format 4; (b) an optional entry of its own per diagram, without a new format; (c) the
same with format 4; (d) a stereotype for diagrams, so that a diagram is also an element: a second name and place for one
thing.
**Decision.** (b).
1. **Data.** `diagrams.<id>.inner = { "<diagram id>": { "x", "y", "w", "h" } }`, absent when empty, like `order` (ADR-024).
   A diagram is shown at most once on another one and never on itself. Two diagrams may show each other: a box only opens
   the other diagram, nothing is drawn inside it.
2. **Layout only.** A box has no links, status or labels of its own and plays no part in search, traceability, coverage or
   the AI labels. Links stay between elements.
3. **Operations.** `diagram.place`, `diagram.layout` and `diagram.remove` take `inner` (a diagram id) instead of `element`;
   exactly one of the two. No new operation.
4. **Deleting** a diagram also removes its boxes, and the confirmation says on how many diagrams it is shown. Locks work as
   for elements: the diagram that holds the box counts as changed, so it is refused when that one is locked by someone else.
5. **A box of a missing diagram** (0.4.0 deleted it, or a merge) is a warning, is not drawn, and is removed with
   `diagram.remove` (a button in Check). It does not block a commit. A malformed box is an error.
6. **Editor.** The box looks different from elements (a tab with the diagram's icon, name and folder; neutral colours). It
   can be moved, resized, selected together with elements, aligned and removed, and appears in the overview and in
   exported images. The properties of a diagram list the diagrams that show it.
7. **Index.** New table `diagram_diagrams (diagram, inner_diagram)`; the index version goes up and the index is rebuilt.
**Consequences.** Format stays 3 and 0.4.0 keeps working on the same model: it does not draw the boxes, but keeps them when
it changes or merges the file. Deleting a diagram with 0.4.0 can leave boxes behind (point 5). Agents can see in
the index which diagram leads to which.
**Requirement.** REQ-DGM-16. **Tests first:** place, move, resize and remove a box; itself, twice, a missing diagram, both
arguments or none: refused; deleting removes the boxes and undo brings them back; locks; a missing diagram warns and can be
removed; a malformed box is an error; boxes placed on both sides merge; a model without boxes keeps identical bytes; 0.4.0
keeps the boxes; index table; in the browser: drop, click, double-click, selection rectangle, export.

## ADR-042 — Viewing without a key, a save light, shortcuts, and search results in groups  · stakes: medium (amends ADR-021) · **approved by the owner 2026-11-30**
**Context.** Owner requests for 0.5.0 (2026-11-29). Since changes are sent one after the other (REQ-USE-14), the owner sees no
need for saving in the background (REQ-USE-18), but wants to see when work is not on disk yet. Looking at a model, for
example `specgraph-model.json`, needs a registered key today, although the file is plain JSON that anyone can read.
**Options** for viewing: (a) as today, a key is required; (b) `serve --read-only`, started on purpose; (c) `serve` falls back to
viewing when the key is missing. (c) would hide a forgotten `ssh-add`: today the message says what to do.
**Decision.** (b), and the editor functions of points 2 to 5.
1. **`serve --read-only`.** Opens any readable model, also outside git, without asking `ssh-agent` and without proving an
   identity. The server itself refuses every change (the editor's switch alone would not be enough); no file is written.
   In the editor *Read-only* is ticked and cannot be unticked, and the top bar says *viewing* instead of a user name. A
   plain `serve` without a key stays refused, and its message names `--read-only`. Signatures are still checked, with the
   public keys in the model; where `ssh-keygen` is missing, the editor says that they could not be checked.
   Everything else of the server stays: `127.0.0.1`, token, Host check, fixed files.
2. **Save light.** A small dot at the bottom right of the window with one word. Green *Saved*: everything is in the model file.
   Red *Not saved*: a change is waiting or being written, a text in the properties was typed but not left yet, or the tool does
   not answer. Pointing at it says which, what to do, and that saved is not committed. No sound, blinking, pop-up or
   message. Hidden in read-only mode. While a change waits or a text is not left yet, closing the window asks the browser's
   own question (Leave / Stay); not when the tool does not answer, since waiting would not help then.
3. **Shortcuts.** Ctrl+~ (the key left of 1, with or without Shift, on any keyboard layout): full screen on and off. Ctrl+1: show
   or hide the left pane, Ctrl+2: the right one; the browser remembers both. The line of a hidden pane stays and brings it
   back with the mouse. Full screen starts without both; there the same keys show them on demand, and leaving it
   restores what was shown before (owner, 2026-11-30). They also work while typing and are named in
   the tooltips. Ctrl+1 and Ctrl+2 then no longer switch browser tabs while the editor has the keyboard.
4. **Ending a search.** A red *×* right behind the search text, shown only while a search is active, and Esc in the search field: empties the
   search and its filters, closes the results and ends the fading. An empty search without filters does the same, instead
   of listing every element.
5. **Results in groups.** One group per type, with its number of results, closed at first (open when there is only one). *Sort
   by* name, date changed or user, ascending or descending, within each group; the browser remembers the choice.
**Consequences.** Anyone who has the file can look at it in the editor; they could read it before. `whoami`, `apply`, hooks and
audit do not change. File format and operations do not change. Saving in the background (REQ-USE-18) is withdrawn.
**Amends** ADR-021: the editor needs a key for changing, not for viewing. REQ-USE-05 and REQ-USE-06 are reworded.
**Requirements.** REQ-USE-19 (viewing without a key), REQ-USE-20 (save light), REQ-USE-21 (shortcuts), REQ-SRC-07 (ending a search),
REQ-SRC-08 (groups). **Tests first:** without agent, with an empty agent and with an unregistered key: `--read-only` opens, every
POST is refused and the file keeps its bytes; plain `serve` is still refused; a hand-edited model is shown with its
warning; outside git; the switch cannot be unticked, also with a changed browser setting; light red while a slowed change is
written, green after, red for typed text and for a stopped server, hidden in read-only mode, question on closing only with
something to lose; each shortcut on and off, also in a text field, and Ctrl+Shift+1 still aligns; ×, Esc and an empty search; groups,
counts, all six orders, kept after a reload.

## ADR-043 — Diagrams: grid paper with a colour, and found by a search  · stakes: low · **owner's request and choice 2026-11-30**
**Context.** Owner: the box of a diagram looked like a folder and should look like design paper, green at first, in a colour that
can be changed; and diagrams should be found like other items. Six drawings were shown; the owner chose "folded grid paper
with a drawing mark". Links to and between diagrams were considered and dropped for now by the owner: they would need format 4
and would give drawings a meaning in traceability.
**Decision.**
1. **Colour.** Optional `diagrams.<id>.color` (`#rrggbb`), absent = the default green; set with `diagram.update` (`null` removes
   it) and in the properties. Lines, fold, grid and text are derived from it. Like `inner` and `order` it needs no new format:
   0.4.0 keeps it and ignores it.
2. **Box.** Grid paper with a folded corner, a small drawing and the name on a light plate, so it is readable on any colour.
3. **Search.** The editor and `sg.py search` also return diagrams, by name and id, after the elements, as entries with
   `"kind": "diagram"` and the diagrams that show them. Entries of elements do not change. A filter by type, status or *unused*
   leaves diagrams out; `@diagram` as the type returns only them. In the editor they are the last group; a found box is
   not faded.
**Consequences.** A script that reads `sg.py search` without a filter must expect entries with `kind`.
**Requirements.** REQ-DGM-17 (colour), REQ-SRC-09 (search).

## ADR-044 — The editor shows the AI layer, read-only, in a tab beside the properties  · stakes: medium · **approved by the owner 2026-11-30**
**Context.** Owner request for 0.6.0 (2026-11-30). Labels, vocabulary, rules and findings (ADR-034, ADR-036) are visible only through
`sg.py`. People sign them but cannot look at them beside the elements, so wrong ones go unnoticed (RISK-9). The editor and its
server do not read the AI file at all today.
**Options.** Where: (a) a section in the properties; (b) a second tab beside them; (c) a window of its own. (a) mixes AI-made content with
the specifications and makes the properties longer; (c) hides the element it is about. How the page gets the data: (d) with
`/api/state`, always; (e) a read call of its own, only while the tab is open; (f) from the SQLite index. (d) costs everyone who
never opens the tab; (f) writes a file, which `serve --read-only` must not do. What can be done: (g) only looking; (h) also
changing. (h) needs signing, administrator rights and undo for a second file: each such function is a decision of its own.
**Decision.** (b), (e), (g).
1. **Tabs.** *Properties* (default) and *AI Layer* at the top of the right pane. The AI tab exists only when the model has an AI file; it
   appears and disappears when the file does. The chosen tab stays while other items are selected and is remembered by the
   browser; like the pane sizes it is no model data. The tab says that its content is made by AI and is not a specification.
2. **An element is selected.** Its state: *up to date*, *stale* with every reason that applies (the text changed; a concept changed or
   was retired; a rule is not met), or *not labelled*. Then each label: name, definition, the concept above it and the
   narrower ones; who signed the labels and which AI model made them. Then the rules on the element (always or never, concept,
   reason, author, date) and the open findings that name it: kind, the quoted text, the other elements (a click selects them),
   suggestion, author, date, AI model, and *possibly already fixed* when an element of it changed since. Not shown: the
   reasons of labels and their dates, which are only in the log (REQ-AIL-08: the tool never reads it to decide; most labels
   have no reason), and dismissed findings.
3. **Other selections.** Nothing selected: totals (labelled, stale, not labelled, open findings), and the active concepts as a tree, each with
   its number of elements. Link, folder, diagram: one line that they have no labels, and the same totals and concepts (found while
   building: opening a diagram selects it, so nothing is selected only rarely).
4. **Finding by concept.** A click on a concept lists its elements, those of its narrower concepts included, as a search: groups, sorting and
   fading as in ADR-042. It replaces the current search, names the concept, and ends with the red × or Esc. The same elements as
   `v_concepts` in `sg.py sql`; those with stale labels are included and marked.
5. **Server.** One read call `/api/ai` and a `concept` argument of `/api/search`; no writing call. Everything is computed in `ai.py`
   with the functions the agents' commands use (`element_labels`, `concept_tree`, `finding_stale`), so the editor and `sg.py`
   cannot disagree. Read again only when the AI file or the model changed; `/api/head` reports both. Nothing is written,
   also no index.
6. **A bad AI file.** Not readable (conflict markers, not JSON, newer format): the tab shows the message and what to do, nothing else. Readable, but
   the stamp does not fit: a warning above the content. The rest of the editor works as without the file. All its text is
   untrusted and drawn as plain text; long words do not stop the page (security review, 23).
**Consequences.** Nothing decides by labels (REQ-AIL-05 stays): the tab shows, and a search by concept lists. File formats, operations,
`sg.py`, hooks and audit do not change. Works in `serve --read-only`. The server reads one more file. Changing labels, vocabulary,
rules or findings in the editor, and labels of folders, diagrams and links, are not part of it.
**Requirements.** REQ-AIL-11 (the editor shows the AI layer of an element), REQ-AIL-12 (finding by concept in the editor), REQ-AIL-13 (a bad or
missing AI file does not disturb the editor). **Tests first:** no tab without the file, appears with it, also while the editor is open;
each state and each reason for stale, equal to `sg.py ai todo`; labels, rules and findings of an element, equal to the file; a
retired concept; links, folders and diagrams; totals equal to `sg.py ai status`; elements of a concept with narrower ones equal to
`v_concepts`; end of a concept search; the tab stays when the selection changes and after a reload; text typed in the properties
is saved when the tab is switched; conflict markers, not JSON, wrong types inside, hand-edited, very long words, HTML in a definition;
every byte of both files unchanged after viewing, with and without `--read-only`; no call to `/api/ai` while the tab is closed;
10 000 elements with labels: at most 1 second to open the tab, 0.2 seconds to select another element.

## ADR-045 — Defaults for verification, `init --minimal`, and coverage rules filtered by field  · stakes: medium · **approved by the owner 2026-12-05**
**Context.** Owner's plan for 0.7.0 (2026-12-02, phases A and B). New models have no way to say how a requirement is proven
or how a business goal is measured. The default configuration is a software methodology, which does not fit people who
use specgraph for knowledge, documents or mind maps. A coverage rule applies to every element of its type and status: in
this project's own model, *"An implemented requirement is verified by tests"* also hits REQ-INT-05, which is proven by reading a
document. A rule that warns where it should not trains people to ignore warnings.
**Options.** Defaults: (a) change the default configuration of new models; (b) presets chosen at `init`. (b) needs a preset
format and a loader; the owner decided against presets (plan, principle 2). Blank start: (c) `init --minimal`; (d) move the
software types out of plain `init`. (d) changes what everyone gets; kept for later, if (c) is not enough. Filter: (e) a filter
on field values in the rule; (f) more types (REQ-TESTED, REQ-DOC). (f) splits one kind of element by how it is checked.
Values a filter may name: (g) any field type; (h) enum and boolean fields only. Free text and numbers would need matching rules of
their own (case, ranges, dates). A field that is not set: (i) never matches; (j) matches only when the filter lists `null`.
With (i), forgetting to set the field turns the rule off for that element without a word; with (j) the rule says it.
**Decision.** (a), (c), (e), (h), (j).
1. **Default configuration of new models** (`defaults.py`):
   - Link type `verifies`: "The test (source) proves that the target is met." Dashed, open arrow, traceable, from `TEST-E2E`
     and `TEST-INT`, to any type. The same entry as the example model.
   - `REQ` field `verification`, enum *Test, Analysis, Inspection, Demonstration*: how we know the requirement is met.
   - `B-REQ` field `successCriterion`, text: how we know the business goal was reached (a measure or an observable outcome).
   - No coverage rule is added. An existing model does not change: its configuration is in the file (as with ADR-033).
2. **`init --minimal`**: types `ITEM` (anything; rename it or add your own), `NAMESPACE` (grouping) and `DOC` (external
   document); link types `refines` and `trace` (traceable) and `relates_to` (not traceable); the six default statuses; no
   fields, no coverage rules. Everything is editable as usual. Plain `init` is unchanged apart from point 1.
3. **Coverage rule key `fields`** (optional): `{"verification": ["Test", null]}`. The rule applies only to elements whose value
   of each named field is in its list; several fields: all must match. `null` in a list means *not set*. Absent or `{}`: no
   filter, as today. Each key must be an enum or boolean field of the rule's type, and each value one of its options (`true`/`false`
   for boolean) or `null`; otherwise `config.put` is refused.
4. **A field or option a rule uses cannot disappear.** `config.put` already refuses to remove a field or an enum option while an
   element holds it (answer to the plan's question 6: refused, "element X uses a field this change would break"). The same refusal now
   names a coverage rule that uses it. Changing a rule's type is refused while its filter names fields the new type lacks.
5. **No format change; version stays 3.** Readers accept unknown keys, `config.put` and the merge keep them. A tool older than
   0.7.0 ignores the filter and checks the rule on every element: more warnings, nothing refused, nothing lost. (A gate,
   phase C, is different: an older tool would ignore it. Its ADR decides about the format version.)
6. **Index.** `config_coverage_rules` gains the column `fields` (JSON, NULL = no filter); `coverage_violations` honours it. Index
   schema version 6; old indexes are rebuilt by themselves.
7. **Editor.** The coverage rule dialog gains *only where*: the enum and boolean fields of the chosen type, each with a box per
   value and one for *not set*. None ticked: no filter on that field.
**Consequences.** New users get a place for how each requirement is proven; non-software users get a blank start; rules can
be aimed. `sample/build_example.py` stops adding its own `verifies` (it is now a default; adding it again would make a
second one), sets `verification` on its REQs and `successCriterion` on its B-REQ, and `specmodel.example.json` is built again.
Tests that add a `verifies` link type to a default model are adjusted. Not part of it: gates (phase C), presets, filters on text,
number or date fields.
**This project's model.** The REQ type gets `verification`, the B-REQ type `successCriterion`. Every REQ with a `verifies` link gets
*Test*, REQ-INT-05 *Inspection*; the two deprecated REQs stay unset. *"An implemented requirement is verified by tests"* gets the
filter `verification: [Test, null]`, *"An implemented requirement has its namespace"* `verification: [Test, Demonstration, null]`, so a new
REQ without the field is still checked, and REQ-INT-05's two warnings go. The success criteria of B-REQ-1 to 3 are drafted for the
owner to change or approve.
**Requirements.** REQ-CFG-10 (new models get `verifies`, `verification` and `successCriterion`), REQ-CFG-11 (`init --minimal` gives a
blank start), REQ-TRC-06 (a coverage rule can be limited by field values). **Tests first:** a new model has the link type and both
fields; an existing model is unchanged by the new version; `init --minimal` has exactly 3 types, 3 link types, the six statuses and no
rules, and works with `--user`; a filter matches, misses, `null` for a missing field, AND of two fields, boolean; a filter on a
text field, an unknown field or a wrong value is refused; removing an option or field a rule uses is refused and names the rule;
changing the rule's type is refused; the index column and its violations equal `validate`; the editor shows and saves the filter;
a rule with `fields` read through the code path of an older reader (unknown key kept by `config.put` and the merge).

## ADR-046 — `sg.py refs`: labels written in code and tests, checked against a model given apart  · stakes: medium · **approved by the owner 2026-12-05**
**Context.** Owner's plan (2026-12-02, phase E). The model says what is wanted and, since 0.7.0, how each requirement is
proven, but nothing connects it to the code: a test can disappear, a requirement can be deprecated while code still claims
it, and nobody is told. In the owner's real setup the model and the code do not share a checkout: the model lives on its own
branch and folder, the code is developed elsewhere, and an agent may have no network. This project's own tests also hold
label-shaped fixture data (`REQ-002`, `TEST-E2E`, `CON-001`) that are not labels of this model.
**Options.** Where the check runs: (a) on the model side (`validate`, `check`); (b) on the code side, with the model given.
The model side never sees the code, so (a) cannot work for separate checkouts. What counts as a reference: (c) any text shaped
like a label (prefix from the model's types); (d) only labels after a fixed marker. (c) reports fixture data and ordinary
text as unknown labels (RISK-NOISE in the plan), needs longest-prefix matching (`B-REQ-1` holds `REQ-1`) and an ignore
mechanism; (d) has none of that and works in any language. Marker: (e) `spec:`; (f) `specgraph:`. `spec: str` is ordinary
Python, so (e) would find markers that are not; (f) is unambiguous and says which tool reads it. Model source: (g) a path;
(h) a path or a Git ref (`<ref>:<path>`, phase D). (h) needs a second way of loading and a cache keyed by commit; deferred
with phase D. Generated coverage document (`--coverage-md`): kept out, a generated file in the repository is out of scope
(CLAUDE.md) and `sql` answers the same question. `--json`: kept out, `sql` on the table below covers it.
**Decision.** (b), (d), (f), (g).
1. **The marker.** A reference is the text `specgraph:` followed, on the same line, by one or more labels separated by spaces or
   commas: `# specgraph: REQ-CFG-10 REQ-TRC-06`, or in a docstring, a `//` or a `<!-- -->` comment. Reading stops at the first
   character that cannot be in a label (letters, digits, `-`, `_`, `.`), so `"""specgraph: REQ-CFG-10"""` works. A word starts
   with a letter or digit (so `-->` ends the list) and loses a trailing `.` or `-`. Each word must be
   the label or the full id of an element. One marker per line. Labels with spaces or commas cannot be written there; use the id.
   No language is parsed: a marker counts wherever it is in a scanned file.
2. **Commands** (read-only; never write the model):
   - `sg.py --file <model> refs --code <dir>`: one summary: files scanned, markers, elements mentioned (in tests, in code),
     findings, and the model used.
   - `refs <label | id>`: file:line and test or code, for one element.
   - `refs --check`: findings only; exit 1 when there is one. `refs --check --staged`: only the staged files of the code
     repository, read from the Git index (`git show :path`), not from disk.
   - Exit 2 for usage errors, a missing code tree, or a model whose stamp is **broken** (code is not checked against an
     untrusted model). A stamp that cannot be checked (no `ssh-keygen`) is reported as by other read commands, without failing.
3. **Findings** (all are errors): a word after the marker that names no element; a marker with no labels; a reference to an
   element whose status is `rejected` or `deprecated`. The output names the model used once, in its last line: its path and, when
   it is in Git, the commit and date, and whether it has uncommitted changes. An unknown label says: *"names no element in the
   model: write the specification first, or the model copy is older than the code."* It suggests no command (the caller may not
   be allowed to fetch).
4. **Settings live with the code**: `specgraph-refs.json` in the code root (or in `--code`), every key optional, flags override it:
   `{"model": "<path, relative to this file>", "paths": ["src"], "tests": ["tests"], "exclude": ["**/generated/**"]}`.
   `paths` default `["."]`, `tests` `["tests"]`; a file under a `tests` path is a test reference, any other is code. Model order: `--file`, then this
   file, then `SPECGRAPH_FILE`, then the default. Without `--code` and without the file, `refs` stops with a usage error, so a
   project that does not use it notices nothing.
5. **Scanning limits.** Standard library only (`os.walk`, `fnmatch`, `re`). Only the configured paths; links are never followed;
   hidden folders (`.git`, `.venv`), `__pycache__` and `node_modules` are always skipped; files with a NUL byte in the first
   8 KB or over 1 MB are skipped and counted. No network and no Git network operation, in any form: Git is used only for
   `diff --cached`, `show :path`, `rev-parse`, `log -1` and `status --porcelain`.
6. **Output is small** (ADR-032): the same caps as `sql` (`--limit`, `--width`, `SPECGRAPH_SQL_LIMIT`/`_WIDTH`, default 50 lines of 200
   characters, 0 = no cap) for `--check` and `refs <label>`, with a last line *"+N more: sg.py sql on code_refs"*. The exit code
   counts all findings, not only those printed.
7. **Index.** A full `refs` (not `--staged`) writes the table `code_refs(element, label, file, line, kind)` (kind `test` or
   `code`; element NULL for an unknown label) and one row in `code_refs_source(code_dir, commit, scanned_at)`, so `sql` can answer
   *"which implemented REQ is mentioned in no test"*. Derived, never a source of truth; a rebuild of the index for a changed model
   empties it until `refs` runs again. Index schema version 7.
8. **`install-hooks --code`** installs, in a code repository, a pre-commit hook that runs `refs --check --staged` with the
   repository's `specgraph-refs.json`; no merge drivers and no `.gitattributes` lines (there is no model there). In a repository
   that also holds a model, the same hook keeps its `check --staged` line and gains the refs line. The model's own hooks never run
   `refs`.
9. **No format change** (version 3): nothing is added to the model; the settings file belongs to the code.
**Consequences.** A project can say in its code which specification each test or piece of code serves, and its commit hook stops
a reference to a missing, rejected or deprecated element. A renamed label leaves stale markers: `refs --check` finds them but
nothing prevents them (RISK-14). Not part of it: models from a Git ref (phase D), rules satisfied by references (phase F),
`--coverage-md`, `--json`, parsing of languages, rewriting code.
**This project's model and code.** An ops file first: the 33 `verifies` links without a label get the names of the test functions
that check their target. Then every test function gets `# specgraph: <labels>` as its first body line, generated from the `verifies`
link labels and the `test_xxxNN_` names and reviewed by hand; a test that serves no requirement gets none. `specgraph-refs.json`
at the root: model `specgraph-model.json`, paths `specgraph`, `sg.py`, `sample`, `tests`; tests `tests` (not `docs`, which quotes
markers in examples). This repository's pre-commit hook gains `refs --check --staged`. CON-TEST notes say it is now checked.
`docs/REQUIREMENTS-COVERAGE.md` stays as it is.
**Requirements.** New U-REQ-10 *As a developer I see which code and tests belong to a specification, and I am told when they
drift apart* (refines B-REQ-1); FEAT-REF *References from code and tests to the model* (refines U-REQ-10); REQ-REF-01 (`refs` finds
markers in a code tree given apart from the model), REQ-REF-02 (`--check` fails on an unknown, rejected or deprecated reference and
names the model used), REQ-REF-03 (`--staged` reads only staged files from the Git index), REQ-REF-04 (`specgraph-refs.json` and the
scanning limits), REQ-REF-05 (capped output; exit code counts everything), REQ-REF-06 (`code_refs` in the index with its source),
REQ-REF-07 (`install-hooks --code`); RISK-14 *a renamed label leaves stale references in code* (detected, not prevented); TEST-REFS
verifies the REQ-REF requirements; this ADR implements them. **Tests first,** on a fixture with the model and the code in **separate
Git repositories**: markers in Python, JS and Markdown; a docstring and comma-separated labels; an id instead of a label; fixture text
without a marker is ignored; unknown, rejected, deprecated and empty markers found, with the model's path, commit and date in the
message; `--staged` sees a staged change and not an unstaged one; `--code` and `specgraph-refs.json`, flags override it; excluded,
hidden, linked, binary and large files skipped; caps with the "+N more" line and an exit code counting all; `code_refs` and its
source row equal the scan; `refs` reads the model only through the store and the index, never with its own JSON parse; a broken
stamp gives exit 2; no network or Git network command is run (no remote configured); `install-hooks --code` alone and beside the
model hook; a time budget for a full scan of this repository.
## ADR-047 — Coverage rules: covered by code or tests, and gates  · stakes: high · **approved by the owner 2026-12-05**
**Context.** Owner's request (2026-12-05), phases C and F of the plan. Since 0.8.0 a marker in code must name a live element
(ADR-046), but nothing says that an element must be named in code: a requirement can be `implemented` with a `verifies` link
and no test anywhere. Coverage rules (REQ-TRC-05, -06) look only at links in the model, and they only warn: nothing stops a
change that breaks them, so a team cannot make one binding.
**Options.** Which elements need code: (a) a fixed rule, "the target of a `verifies` link"; (b) a kind of coverage rule. Statuses
and types are the project's own words (a minimal model has no `implemented`), so (a) would have to guess which status means
"built"; (b) reuses the type, status and field filters a rule already has. Where code rules are checked: (c) `validate` and
`check`; (d) a full `refs`. The model side never sees the code (ADR-046), so (d). Where a rule's force is set: (e) a command
option; (f) on each element; (g) on the rule. With (e) each person chooses for themselves, so nothing is binding; (f) has to be set
on every element; (g). What a gate refuses: (h) every change while the model breaks it; (i) a change that adds a violation. (h)
blocks unrelated work after a merge and blocks the fix itself when it takes two steps; (i) allows both, and refusing a gate that is
turned on while elements break it follows from (i) without a rule of its own. Who may change a gate: (j) anyone; (k) an
administrator. With (j) the person a gate stops can turn it off. Format version: (l) version 4 on the first change, as in 0.4.0;
(m) version 4 only once a gate or a code rule exists. (m) makes the version depend on the content: it changes later, without a
release, and the tool must write two versions. Owner's choice: (l).
**Decision.** (b), (d), (g), (i), (k), (l).
1. **Two fields on every coverage rule.** `cover`: `link` (today's rules), `test` (a marker in a test), `code` (a marker in code
   that is not a test) or `marker` (either). `level`: `report` (today's behaviour) or `gate`. `linkType`, `direction` and `other`
   belong to `cover: link` only and must be absent otherwise. `stereotype`, `statuses` and `fields` filter every kind.
2. **Link rules, `report`:** as today, a warning of `validate`. **Link rules, `gate`:** `rules.check_change` refuses a change whose
   result has a violation (rule, element) of a gate rule that the state before it does not have; for a merge, that none of its
   parents has. So the same check runs in the editor, `apply`, the pre-commit hook, the pre-push hook and `audit`. A batch is
   checked at its end. The message names the element and the rule; for a change that creates a gate or makes one stricter, it lists
   the elements that break it (at most 10, then "+N more"). A change that removes violations is always allowed, also while others
   remain.
3. **Fixes in the editor, one change at a time.** A link rule is satisfied by more links, never broken by one, so a fix can always be
   made in an order that works: add the new link first, then remove the old one or change the status or type. A refusal by a gate
   says so. Tests show that order for each refused change: a status change, a link delete, a field change, a type change and an
   element delete.
4. **Code rules** are checked only by a full `refs` (not `--staged`, which sees only staged files, and not `validate`, which never sees
   code). An element the rule applies to with no marker of the required kind is a gap; elements in a retired status
   (`rejected`, `deprecated`) are never gaps, since a marker naming one is itself a finding (ADR-046). `report`: the gaps are listed by `refs` and
   `refs --check`, and the exit code is not changed. `gate`: each gap is a finding and `refs --check` exits 1. The message names the
   element and the rule and says the code may be older than the model.
5. **Administrators only:** creating, changing or deleting a coverage rule that is a gate before or after the change (rules.py, so the
   hooks and the audit check it too).
6. **Format version 4.** The upgrade gives every rule without them `cover: "link"` and `level: "report"`, so nothing changes in
   behaviour. 0.9.0 reads versions 1 to 4 and writes version 4 on the first change. A tool before 0.9.0 refuses version 4
   ("unsupported formatVersion"), so it can neither bypass a gate nor drop the new fields. A merge of a version-3 and a version-4 side
   is valid: the upgrade is not a conflict, only real changes made on both sides are. Upgrade everyone on a model together, CI and
   code repositories that run `refs` included.
7. **Index schema 8:** `config_coverage_rules` gains `cover` and `level`; `coverage_violations` gains `level` and holds link rules only.
   The new table `coverage_scope(rule, element)` holds the elements each code rule applies to, so `sql` answers the gaps together
   with `code_refs`; `refs` prints them.
8. **Editor:** the rule form gains *Covered by* and *Level*; the link fields show only for `cover: link`. Check marks gate violations.
   Default configurations are unchanged (they hold no rules).
9. **Order of work.** Phase 1: format 4, both fields, code rules at both levels. Phase 2: gates on link rules, the administrator rule,
   the editor. Released together as 0.9.0.
10. **Tests by pattern** (owner's request 2026-12-06; changes ADR-046 §4). Code rules make the split between tests and code
    matter, and a folder prefix cannot describe a monorepo with a test folder per module, or tests beside the code (Go
    `*_test.go`, `*.test.ts`). An entry of `tests` in `specgraph-refs.json` that holds `*`, `?` or `[` is a pattern, matched like
    `exclude` (`**/tests/**`, `**/*_test.go`); any other entry is a folder, as before. Patterns must stay inside the code folder.
**Consequences.** A team can require that what is built is named in tests or code, and can make any rule binding. A gate can stop
urgent work; an administrator can relax it, and that change is recorded like any other (RISK-15). An old tool stops working on a
model as soon as anyone changes it with 0.9.0. Code rules are only as current as the last full `refs`. Not part of it: models from
a Git ref (phase D), rules that count markers per test function, a gate in `refs --check --staged`.
**This project's model.** A new code rule *"An implemented requirement is named in tests"* (REQ, `implemented`, `cover: test`, the same
field filter as the `verifies` rule). Proposed levels, for the owner to decide: the two rules on implemented requirements (`verifies`
and the new code rule) become gates, the four `refines` and `implements` rules stay reports.
**Requirements.** REQ-TRC-07 (a rule is covered by a link, a marker in tests, in code or either), REQ-TRC-08 (a rule's level; a gate refuses
a change that adds a violation and is changed only by an administrator), REQ-REF-08 (a full `refs` reports the gaps of code rules; a gate
fails `--check`), REQ-CHK-09 (the hooks and the audit refuse a commit that adds a gate violation), REQ-STO-09 (format version 4: upgrade,
refusal by older tools, merge of versions 3 and 4); RISK-15 *a gate stops urgent work*; TEST-GATES verifies them; this ADR implements them.
**Tests first:** each refused change and the order that fixes it; a change unrelated to an existing violation is allowed; turning a gate on
with violators is refused and lists them; relaxing is allowed; a non-administrator cannot create, change or delete a gate; a batch is
checked at its end; the hooks and `audit` refuse a commit that adds a gate violation, also one made with `--no-verify`; a merge creating a
violation fails `check --staged`; code rules at both levels on a fixture with the model and the code in separate repositories; `--staged`
ignores code rules; the upgrade from version 3 and the merge of versions 3 and 4; a version-4 file refused by a reader that knows only 1–3.

## ADR-048 — Domain templates, imported into a model as one signed change  · stakes: high · **approved by the owner 2026-12-06**
**Context.** Owner's request (2026-12-06). Every team starts by inventing its own types, statuses and links, and the tool offers
only two starts: the software default and `init --minimal` (ADR-045). Presets chosen at `init` were rejected (ADR-045, option b):
they change what everyone gets and fit only a new model. What is missing is a set of worked examples that show how to model a
method or a field with specgraph, and that people can import to learn the tool and to learn or check general knowledge with it:
types, statuses, link types and rules for a method (IBIS), glossaries of common fields, and an example of their use. The tool
must stay free of domain logic, and nothing may enter a model without a person choosing it.
**Options.**
Where domain knowledge lives: (a) in the tool's defaults; (b) in template files the tool reads like any other input. (a) is the
domain logic the tool avoids; (b).
How an import is written: (c) a new signed operation `template.import`; (d) the template turned into one batch of the existing
operations (`config.put`, `folder.create`, `element.create`, `link.create`, `diagram.place`, with `"$N"` for new ids), sent through
`Store.apply`. (c) duplicates validation, locks and remapping that the operations already do; with (d) the import is one stamp,
all or nothing, checked like any change by the hooks and `audit`, shown by `history`, and `--dry-run` simply prints the batch.
Where the provenance is kept: (e) a new folder field `origin`; (f) the stamp's operation name and the name of the imported folder.
(e) is a format change: one release after format 4, every user would have to upgrade again. (f) keeps format 4.
A configuration key that exists already: (g) a choice per clash, with namespaced copies; (h) reuse the existing entry, never
overwrite it, and report every difference; `--map KEY=OTHER` imports the template's entry under another key or onto another
existing one. (g) needs a dialog for every clash; with (h) the default is safe and the person still decides.
Preview: (i) a viewer of its own; (j) a temporary, unsigned model built from the template, opened with `serve --read-only`
(ADR-042), which refuses every change. (j).
Editor: (k) a template menu and an import wizard; (l) none in this task, the command line only. The wizard would be the largest
and riskiest part, and the command line covers people and agents. (l); a wizard can follow later.
**Decision.** (b), (d), (f), (h), (j), (l).
1. **Template files.** `templates/<id>.template.json`, format `specgraph-template`, described in `docs/TEMPLATES.md`. The same
   collections as a model (`config`, `folders`, `elements`, `links`, `diagrams`) with short local ids instead of UUIDs, a header
   (`id`, `name`, `description`, `kind`, `parts`, `howTo`) and `partOf`, which puts every entry in a part (`schema`, `rules`,
   `example`, `content`, or a part of the template's own). A template defines every type, status and link type it uses, so it
   imports into any model, a minimal one included. No version field: git keeps the history. Not allowed in a template:
   `users`, `stamp`, `modified`, `label`, `lock`, `conflicts`. Any path can be imported; the bundled ones by id. A template file
   is untrusted input: it is checked in full before anything is built, and its text is shown like any text of a model.
2. **Commands.** `template list` (the bundled templates), `template show <id|path>` (header, parts and their counts, rules, and
   what clashes with the current model), `template preview <id|path>` (§6), `template import <id|path>` with `--parts` (default
   `schema,content`), `--rules` (none by default, or a list of rule keys), `--into <folder>` (default: a new top-level folder named
   after the template), `--map KEY=OTHER`, and `--dry-run`. Read commands need no key; an import needs one, like `apply`.
3. **Import.** The template is read and checked (structure, local ids, keys, parts) before anything is built. The chosen parts are
   turned into one batch: configuration first (§4), then folders, elements, links, diagrams and their nodes, each with a new id.
   References between configuration entries (the statuses of a type, the ends of a link type, the types of a rule) follow the
   same keys and `--map`. Links whose ends were not chosen, and items of a type that was not imported, are left out and
   reported. The batch goes through
   `Store.apply`, so validation, locks, identity and the stamp are those of any change, and a failure writes nothing. The stamp's
   operation names the template (`template.import <id>`; `Store.apply` takes that name from its caller, where today it lists the
   operations). Importing the same template twice gives a second, separate tree.
4. **Configuration.** A key that the model lacks is created under that key: `config.put` gains a `key` for a new entry (today it
   derives the key from the label). A key that exists is reused as it is, never overwritten; differences in its definition are
   reported, so the person can `--map` it instead. Keys in a template that also exist in the default configuration (`ADR`, `RISK`,
   `proposed`, `approved` and others) are written exactly as the defaults define them, so in a default model they are reused
   without a difference. Who may import configuration follows today's rules: any registered user may change configuration; only
   gate rules are reserved to administrators (ADR-047), and a template holds none.
5. **Rules.** A template's coverage rules are link rules at level `report`. None is imported unless named in `--rules`, whatever
   parts are chosen. For each offered rule, `show` and `--dry-run` give the number of violations it would cause after the import.
   A template never adds a gate.
6. **Preview.** The template, all parts, is built into a temporary model file outside the repository (no user, no stamp), and
   opened with `serve --read-only`. The file is removed when the viewer stops. Nothing of it reaches the user's model.
7. **Bundled templates.** IBIS (a contested decision: a question, its options argued for and against requirements, the ADR that
   resolves it; one example diagram); SDK terminology (a glossary of generally known terms for developing SDKs and runtimes on
   heterogeneous systems, embedded MCUs and MPUs and PCs: API layering, data and memory, dataflow graphs, execution and
   concurrency, hardware backends, schemas and versioning, clients, validation, errors and observability, performance,
   testing and the design process; and the general decision questions such systems raise); Business (goals, stakeholders,
   capabilities, value propositions, processes, KPIs, business rules, traced to business requirements); Economics (costs,
   benefits, budgets, resources and assumptions on options and decisions); Knowledge (claims, sources, verifications,
   assumptions, hypotheses and lessons learned, and the decisions relying on them). Types shared
   by several templates (`QUESTION`, `TERM`, `ASSUMPTION`, and the shared statuses) are defined identically in each, so importing
   any of them in any order reuses them.
8. **Content.** The templates are learning examples for specgraph, written for it. They hold only generally known and widely
   accepted concepts, defined in original, plain wording; no text is taken from standards, books or websites, which are named
   only. A template describes a method or a field, never a product: no product being designed, and no named products (a
   neutral description is used instead, also for the sources in an example). Standards and methods are public knowledge and may
   be named to identify them (for example MISRA C, IBIS, OKR, PERT, Net Promoter Score, Business Model Canvas). Examples are
   general textbook situations that name no real organization, project, customer or person; their numbers are illustrative.
   `templates/README.md` says that such names are trademarks of their owners, used for reference only. Before the release,
   Claude reads every shipped template and writes `templates/CONTENT-REVIEW.md` in the form of `docs/SECURITY-REVIEW.md`: what
   was read, what was found, what it does not prove, and the hash of each file it covers.
9. **Glossaries are generated.** `templates/build_templates.py` (standard library only) builds the glossary templates from
   markdown sources in `templates/src/`. The generated files are stored outputs, like `specmodel.example.json`; a test builds them
   again and fails on any difference, and checks that every shared definition is identical across templates.
10. **No format change.** Models stay at format version 4 and need no upgrade; 0.9.0 can read a model that 0.10.0 changed by an
    import. The template format is separate and documented in `docs/TEMPLATES.md`.
**Consequences.** A team adds a method or a glossary in one reviewed commit, and can revert it the same way. The tool stays free of
domain logic; the knowledge is in files anyone can read, copy or write. A reused key with a different meaning is reported but not
prevented: the person reads the report or uses `--map`. An imported template is not tracked afterwards: updating or removing it
is a change like any other. The repository grows by the bundled templates and their sources. Not part of it: an import wizard in
the editor, updating or removing an imported template, exporting a folder as a template, remote catalogues.
**This project's model.** Requirements for the template format and its check, the import as one change, the preview, the reuse of
existing keys, the rules offered at level report, and the bundled templates; a risk *a reused key means something else in the
target model*; tests; this ADR implements them.
**Tests first:** a template with every kind of wrong content is refused with a clear message; reuse of identical and of different
existing keys, and `--map`; every reference remapped and no local id left in the model; a failure writes nothing; folder locks
respected; no rule unless chosen, and the violations shown equal those of `validate` after the import; `--dry-run` leaves the
model byte-identical; a second import gives a second tree; the preview cannot write; a hostile template is refused or shown as
plain text; each bundled template imports alone into a default model, a minimal model and a model built like the example
(`sample/build_example.py`), and all of them together, in two orders, give the same configuration; the generated templates match
their sources.

**Amendment, 2026-12-06 (owner's request and choices): diagrams.** The bundled templates show how their items connect.
1. Every bundled template gathers its diagrams in one top-level folder `Diagrams`.
2. Business, Economics and Knowledge get a part `example`, as IBIS has: a worked example that uses every type and link type
   of the template, and its diagram.
3. Every glossary section gets a concept map: its terms joined by links of the default type `relates_to`, whose label names
   the relation. New typed link types (*is a kind of*, *is part of*) were rejected: more schema to import. As `relates_to`
   draws no arrow, the generator lays a map out in rows so that every link goes from an upper term to a lower one; a map is
   read from top to bottom. The relations are written in the sources: `> Term | relation | Other term`.
4. Format: a folder may hold items of several parts. It is imported when its own part is chosen or when anything chosen
   lies in it, with its parent folders. One folder per part was rejected: two folders where one was asked for. A diagram's
   boxes stay in the diagram's part. No model format change.
