# Model file format (version 4)

One UTF-8 JSON file, `specmodel.json`. Readable without the tool; **written only by the tool**.

Serialization is canonical: keys sorted, one value per line, 1-space indent, LF, final newline.
An unchanged model always serializes to identical bytes, and one changed field is one changed
line (plus the stamp block).

```
{
 "format": "specgraph-model", "formatVersion": 4,
 "settings":  { },               // nothing is kept here now; an old "branch" entry is ignored (ADR-024)
 "config":    { "stereotypes": {...}, "statuses": {...}, "linkTypes": {...}, "coverageRules": {...} },
 "users":     { "<name>": { "role": "admin" | "user", "keys": ["ssh-ed25519 AAAA..."] } },
 "folders":   { "<id>": { "name", "parent": "<folder id>" | null, "lock": null | { "owner", "reason", "at" }, "order"? } },
 "elements":  { "<id>": { "stereotype", "topic", "notes", "status", "label", "folder", "fields": {...},
                        "modified": { "at", "by" }, "order"? } },
 "links":     { "<id>": { "type", "source": "<element id>", "target": "<element id>", "label" } },
 "diagrams":  { "<id>": { "name", "folder", "nodes": {...}, "links": {...}, "inner"?, "color"?, "order"? } },
 "conflicts": [ ... ],            // only present after a merge with conflicts
 "stamp":     { ... }             // identifies the last change
}
```

Templates (ADR-048) have their own format, `specgraph-template`, described in `docs/TEMPLATES.md`; importing one writes
an ordinary change to the model and needs no new field.

## Identity of things

- Every folder, element, link and diagram is stored under its **id**, a random UUID
  (e.g. `0ee71cd1-...`) generated on creation. Ids never change and all references use them.
- `label` on an element is the optional short human name; unique when not empty. Generated as the type's `labelPrefix` plus the first 8 characters of the id (`REQ-3d6e7863`, ADR-023); editable. A change of stereotype replaces it by the generated label of the new type (ADR-026).
- `stereotype`, `status` and link `type` hold the **key** of a configuration entry
  (`"REQ"`, `"approved"`, `"implements"`), never its display label, so labels can be renamed.

## Elements, links, diagrams

- An element exists once. `folder` says where it lives in the tree. `fields` holds the custom
  fields its stereotype defines (`config.stereotypes.<key>.fields`), e.g. `{"priority": "Must"}`.
- `modified` says who last changed the element record and when (`at`: UTC time, `by`: user name).
  The tool sets it on every change to the element; moving it on a diagram is not such a change.
  It is never blank in a version-2 file (validation error otherwise).
- A link is directed `source → target` and belongs to the model, not to a diagram.
  Read it as "source *type* target": `ADR-3d6e7863 implements REQ-a41c09f2`.
- A diagram only stores layout:
  - `nodes`: `{ "<element id>": { "x", "y", "w", "h" } }` — which elements are shown and where.
  - `links`: `{ "<link id>": { "routing"?: "straight"|"auto"|"custom", "points"?: [[x,y],...], "hidden"?: true } }`
    — per-diagram overrides only. A link is drawn on a diagram whenever both its ends are on it,
    unless hidden there.
  - `inner` (optional, absent when empty; from 0.5.0, ADR-041): `{ "<diagram id>": { "x", "y", "w", "h" } }` — other
    diagrams shown as boxes. A diagram is never in its own `inner`. A box whose diagram is missing is not drawn and gives
    a warning. Tools before 0.5.0 keep the entry and ignore it.
  - `color` (optional, from 0.5.0, ADR-043): `#rrggbb`, the colour of its box on other diagrams; absent = the default.

## Order of the explorer

`order` on a folder, diagram or element is an optional whole number (ADR-024). The tree shows the
sub-folders of a folder, then its diagrams, then its elements; each group is sorted by `order`, and
items without one follow, sorted by name. It is set with `folder.order` and removed when the item
moves to another folder. It carries no meaning besides the place in the tree: it does not change an
element's `modified`, and a merge keeps our value without a conflict.

## Configuration

Keys of stereotypes, statuses, link types and fields start with a letter and contain letters, digits, `_` and `-`
(at most 40 characters), for example `B-REQ`.

- `stereotypes.<KEY>`: `label, description, fill, border, icon, shape (rect|rounded|hexagon|ellipse), labelPrefix,
  statuses (list of status keys or null = all), fields, retired`.
  `fields.<key>`: `{ label, type: string|text|number|boolean|enum|date, options? }`.
- `statuses.<key>`: `label, description, color, symbol, order, retired`.
- `linkTypes.<key>`: `label, description, lineStyle (solid|dashed|dotted), color, sourceArrow, targetArrow
  (none|open|triangle|hollow-triangle|diamond|hollow-diamond), showLabel, routing, traceable
  (optional, missing = true), sources, targets (lists of stereotype keys or null = any), retired`.
- `coverageRules.<key>`: `description, stereotype, statuses, cover, level, linkType?, direction?, other?, fields?` (ADR-047).
  `cover`: `link` (a link in the model), `test` (a marker in a test), `code` (a marker in code that is not a test) or `marker`
  (either). `linkType`, `direction (incoming|outgoing)` and `other` are required for `cover: link` and absent otherwise. `level`:
  `report` (a warning, or a gap listed by `refs`) or `gate` (a change that adds a violation of a link rule is refused; a gap of a
  code rule fails `refs --check`). Only an administrator creates, changes or deletes a rule that is a gate before or after the
  change. Rules covered by markers are checked only by a full `sg.py refs`, never by `validate`.
  `fields` (optional, ADR-045): `{ "<field key>": [values] }`; the rule applies only to elements whose value of each named
  field is in its list (all fields must match). Only enum and boolean fields of the rule's type; values are their options
  (`true`/`false`) or `null` for a field that is not set. Missing or `{}`: no filter. Readers before 0.7.0 ignore the key
  and check the rule on every element of the type.
- `retired: true` entries still display on existing items but cannot be used for new ones.
- `description` (stereotypes, statuses, link types; ADR-033): free text, at most 2 000 characters, `""` when nobody
  wrote one. It says what the type means in this project, for people and agents. The tool stores and shows it and
  never interprets it. Coverage rules have their own `description` (the rule in words, at most 500 characters).

## Traceability

Follow links whose type has `traceable` not `false`, over the whole model (diagrams are irrelevant).
"X traces to Y" = a path of links from X to Y. "Impact of Y" = everything with a path to Y.

## Locks

`folders.<id>.lock = { owner, reason, at }` locks that folder, all sub-folders and all elements and
diagrams in them. A link is protected together with its **source** element. A lock means "someone works
here": only its owner changes the content or creates a link to an element in it (ADR-022), and anyone may
remove the lock. Locked items may still be read, searched, traced and placed on other diagrams.

## Stamp

```
"stamp": { "id", "user", "at", "tool", "toolVersion", "op", "prev": [stamp ids],
           "contentHash": "sha256:<hash of the file without the stamp>", "sig": "<SSH signature>" }
```

`sig` is an OpenSSH signature (namespace `specgraph`) by one of `users.<user>.keys` over the stamp
without `sig`. If the content does not hash to `contentHash`, the file was edited outside the tool.

## Conflicts

After a merge where both sides changed the same value: `conflicts` is a list of
`{ path: [...], base, ours, theirs }` with each side as `{ present, value }`. Our value stays in
place until a person chooses. A model with conflicts fails validation and cannot be committed.

## Older versions

Version 3 had no `cover` and `level` on coverage rules. The tool (0.9.0 and later) still reads such a file; the first change
through the tool (or a merge) writes it back as version 4 and gives every rule without them `cover: "link"` and
`level: "report"`, so nothing changes in behaviour. A merge of a version-3 and a version-4 side is valid: the upgrade is not a
conflict. A tool before 0.9.0 refuses a version-4 file ("unsupported formatVersion"), so upgrade everyone working on a model
together, CI and code repositories that run `refs` included.

Version 2 had no `description` on stereotypes, statuses and link types. The tool still reads such a file; the first
change through the tool (or a merge) writes it back as version 3 and adds `description: ""` where it is missing.
A tool before 0.4.0 refuses a version-3 file ("unsupported formatVersion").

## Version 1 files

Version 1 had no `modified`. The tool still reads such a file. The first change made through the
tool writes it back as version 2 and gives every element without `modified` the user and time of
the stamp that was in force. A copy of the tool from before this change refuses a version-2 file ("unsupported formatVersion").

## Deleted elements log

`specmodel.deleted.jsonl`, next to the model. One JSON object per line; the tool only appends.

```
{"event": "deleted", "id": "<element id>", "at", "by", "lastCommit": "<commit hash>" | null,
 "folderPath", "element": { the element as it was }, "links": { "<link id>": { its links } }}
{"event": "restored", "id": "<element id>", "at", "by"}
```

- `lastCommit` is the last commit that changed the model while it still contained the element;
  `git show <lastCommit>:specmodel.json` shows it. `null` = the element was never committed.
- `restored` is written when a deleted element comes back (undo, or a merge conflict settled so).
- Commit this file together with `specmodel.json`: the pre-commit check refuses a commit that
  removes an element without its line. `.gitattributes` merges it with `merge=union`, so two
  branches never conflict in it.
- It is not signed. It is an index for people; the proof is git history.

## The derived index (`.specgraph/`, ADR-032)

`sg.py sql` and `sg.py index` keep a read-only SQLite copy of the model in `.specgraph/<model file name>.db` next
to the model file, for example `.specgraph/specmodel.json.db`. It is **not part of the format**:

- It is derived from the model file only, rebuilt when the file's bytes, the index schema or the tool version
  change, and never read to decide a change. The model file stays the only source of truth.
- The tool writes `.specgraph/.gitignore` (`*`), so the folder is never committed. Deleting it loses nothing.
- Deleted elements are not in it. `sg.py sql --schema` lists its tables and what every column holds.

## AI labels (`specmodel.ai.json`, ADR-034)

An optional second file next to the model, written only by `sg.py ai apply`. Without it the tool works as before.

```
{ "format": "specgraph-ai", "formatVersion": 1, "vocabVersion": 3, "promptVersion": 1,
  "vocabulary": { "<key>": { "label", "definition", "parent"?, "retired"?, "replacedBy"?: [keys], "changed": 2 } },
  "labels":     { "<elementHash>": { "v": 3, "labels": [keys], "by": "<user>", "model": "<LLM name>",
                                     "elements": [ids] } },
  "rules":      { "<id>": { "element", "label", "kind": "never" | "always", "reason", "by", "at" } },
  "findings":   { "<id>": { "kind", "elements": [ids], "hashes": [...], "evidence": [{ "element", "quote" }],
                            "suggestion", "ops"?: [...], "by", "at", "model" } },
  "dismissed":  { "<kind>:<sorted ids>": { "kind", "elements", "reason", "by", "at" } },
  "stamp":      { ...as the model's, verified against the model's users... } }
```

- `elementHash` = sha256 of the compact sorted JSON of `{stereotype, topic, notes, fields}` of an element: a status
  change or a move keeps its labels.
- An element's labels are **current** when the entry for its hash exists, every label is active with
  `changed <= v`, and its rules hold; otherwise they are **stale** (shown, marked as possibly outdated).
- Vocabulary and rules change only by an administrator; any registered user sets labels. Every vocabulary batch
  raises `vocabVersion`; `changed` moves only when a concept is retired, merged, split or redefined.
- `specmodel.ai.log.jsonl`: one line per operation (who, when, which, reason, confidence, model), append-only,
  `merge=union`, never read by the tool to decide anything.
- Labels are a retrieval aid. Validation, coverage, locks and every other decision ignore them.
- `findings` (ADR-036): problems an AI review found in the specs, kinds `missing-link`, `gap`, `contradiction`,
  `duplicate`, `terminology`, `misplaced`. Each element named is quoted (12+ characters of its own text). A dismissed
  finding (same kind and elements) is never accepted again; a closed one is removed (the log keeps it). A finding is
  stale when an element's content hash changed since. Recorded, dismissed and closed by administrators only; the
  model is never changed by a review; `ops` is a suggestion for a person to run. Older AI files without these keys
  are read as empty.
- Merging (ADR-035, `merge=specgraph-ai` set by `install-hooks`): `labels` union per hash (same hash, different
  entries: the higher `v` wins, equal `v` drops the entry); `vocabulary` and `rules` three-way per key (both sides
  changed a key: the higher `vocabVersion` wins, equal is a conflict kept as ours and reported); `vocabVersion` = the
  higher, plus one when both sides changed the vocabulary differently. `sg.py ai resolve` after a merge without the
  driver.
