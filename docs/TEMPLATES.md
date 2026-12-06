# Templates

A template packages a way of working: element types, statuses, link types, coverage rules, folders, and optionally a
worked example and a glossary (ADR-048). It is one JSON file, read and checked in full before anything uses it. A
template is untrusted input: a file that does not pass the check is refused with the list of its problems, never used
in part.

The templates shipped with the tool are in `templates/` (`<id>.template.json`). A template can also be any file given
by its path. A bundled id wins over a file of the same name in the current folder; give such a file by its path (`./ibis`).

## Commands

```
sg.py template list              # the bundled templates: id, name, kind, description, parts
sg.py template show <id | path>  # header, parts, rules, and how each configuration entry meets the model
```

`template show` reads the model (`--file`, or `SPECGRAPH_FILE`, or `specmodel.json`) only to compare. Each
configuration entry of the template is reported as `new` (the model does not have the key), `same` (the model has it
with the same definition; `retired` is not compared) or `differs: a, b` (the model has the key with other values of
those properties). Without a model only the template is shown. Neither command changes anything.

A template that is refused gives exit code 2 and its problems (at most 30 are listed).

`template show` also gives, for each coverage rule of the template, the number of violations it would report after an
import of the default parts with every rule of the template (`violationsAfterImport`).

## Preview

```
sg.py template preview <id | path> [--port N] [--no-browser]
```

Opens the whole template, every part and every rule, in the read-only viewer (`serve --read-only`, ADR-042), so you can
look at its types, folders, example and diagrams before importing anything. The template is imported into an empty
model in a temporary folder outside the repository: a model with no users and no stamp, holding only what the template
defines. The viewer refuses every change, and says that it shows a preview. Nothing of it reaches your model. Stopping
the viewer with Ctrl+C removes the temporary folder; a viewer that is killed leaves it in the system's temporary
folder (`specgraph-preview-…`), where it can be deleted. Needs no key.

## Import

```
sg.py template import <id | path> [--parts schema,content] [--rules KEY,...] [--into FOLDER] [--map KEY=OTHER]... [--dry-run]
```

The chosen parts are turned into one batch of the ordinary operations (`config.put`, `folder.create`, `element.create`,
`link.create`, `diagram.create`, `diagram.update`, `diagram.place`, `diagram.link`) and applied as **one signed change**,
with the same checks as any other change: validation, folder locks, identity, gate rules. If anything is refused, nothing
is written. The stamp's operation is `template.import <id>`, so `history` and the git log show where the change came from;
to take an import back, revert its commit.

- `--parts`: the parts to import, separated by commas. Default `schema` and `content`, those of them the template has.
- `--rules`: the coverage rules to import, by key. Default none, whatever parts are chosen. A rule comes in at level
  `report`.
- `--into`: the folder to import into, by id or by its path of names (`Learning/Methods`). Default a new top-level folder
  named after the template. Importing the same template twice gives a second, separate tree.
- `--map KEY=OTHER`: import the template's entry `KEY` under the key `OTHER`; when the model already has `OTHER`, that
  entry is used instead. Write `kind.KEY=OTHER` (`statuses.open=todo`) when the template has `KEY` in more than one kind.
  Every reference to `KEY` in the template follows the map.
- `--dry-run`: print the operations and the report, change nothing. Needs no key. The labels in its list of violations
  are those of a trial run; the real import gives other ids.

**Configuration.** A key the model lacks is created under that key (`config.put` with `new: true`). A key the model has
is reused as it is and **never overwritten**; the report says `reused`, or `reused, differs: …` with the properties that
differ. Read those and use `--map` when the model's entry means something else.

**Items.** Every folder, element, link and diagram gets a new id, and every element a new label; local ids never reach
the model. An element whose type or status is not in the model after the configuration step (its part was not chosen)
is left out, and so is a link whose type or end is left out; the report lists them under `leftOut`. A folder comes in
when its own part is chosen, or when anything chosen lies in it (with its parent folders), so one folder `Diagrams` can
hold the diagrams of several parts.

**Report.** `config` (what happened to each entry), `created` (counts), `leftOut`, `into`, `violations` (what the
imported rules report after the import) and, after a real import, `folder` (the id of the new top-level folder). A dry
run adds `rulesOffered`: the violations each rule of the template would report after the import.

## Format

The outline of a template (shortened: the configuration it needs is left out, so this one would be refused; the
template `demo()` in `tests/test_templates.py` is complete):

```json
{
  "format": "specgraph-template",
  "template": {
    "id": "demo",
    "name": "Demo",
    "description": "A question and its options.",
    "kind": "pattern",
    "parts": {"schema": "Types, statuses and link types.", "rules": "One rule.", "example": "A worked example."},
    "howTo": "When and how to use it."
  },
  "config": {"stereotypes": {}, "statuses": {}, "linkTypes": {}, "coverageRules": {}},
  "folders": {"f-ex": {"name": "Demo example", "parent": null}},
  "elements": {"q1": {"stereotype": "QUESTION", "topic": "Which way?", "status": "open", "folder": "f-ex"}},
  "links": {"l1": {"type": "option_for", "source": "o1", "target": "q1"}},
  "diagrams": {"d1": {"name": "Demo", "folder": "f-ex", "nodes": {"q1": {"x": 20, "y": 20, "w": 200, "h": 80}}}},
  "partOf": {"f-ex": "example", "q1": "example", "l1": "example", "d1": "example"}
}
```

**Header** (`template`):

| Key | Rule |
|---|---|
| `id` | lowercase letters, digits and `-`, starting with a letter, at most 40. A bundled template's file is `<id>.template.json` |
| `name` | text, not empty, at most 200 characters |
| `description` | text, at most 2,000 characters |
| `kind` | `pattern`, `knowledge` or `pattern and knowledge` |
| `parts` | at least one part: a lowercase name and its description (at most 500 characters) |
| `howTo` | optional text, at most 20,000 characters |

**Configuration** (`config`) holds the same four kinds as a model's configuration, with the same rules
(docs/FORMAT.md). A template defines every type, status and link type it uses. Its coverage rules are covered by a
link (`cover` `link`) and are at level `report`: a template never brings a gate.

**Items** (`folders`, `elements`, `links`, `diagrams`) have the keys of a model's items, under short local ids: letters,
digits, `_` and `-`, at most 64, each used once across all collections. A local id is only a name inside the file; an
import gives every item a new id. Not allowed, because the import sets them: an element's `modified` and `label`, a
folder's `lock`. Not allowed at the top: `users`, `stamp`, `conflicts`, `settings`, `formatVersion`. Optional keys
take the model's empty value: `notes` "", `fields` {}, a link's `label` "", a diagram's `links` {}.

**Parts** (`partOf`) say which part each piece belongs to, so a user can import only some parts. A key of `partOf`
is a local id or a configuration entry written `kind.KEY` (`stereotypes.QUESTION`). Not named: configuration entries
are in part `schema`, coverage rules in part `rules`, items in part `content`. Coverage rules are always in part
`rules`. Every part used must be declared in the header and every declared part must hold something. A diagram's
boxes and inner boxes are in the same part as the diagram. A folder may hold items of several parts: it is imported with
any of them.

**The check.** Besides the rules above, the template is checked as a model: it is turned into a model with its local
ids, no users and no stamp, and every error of `sg.py validate` (unknown types, statuses a type does not allow, links
a link type does not allow, missing folders, wrong field values, ...) is a problem of the template.

## Writing a template

- Put the configuration in part `schema`, the rules in part `rules`, a worked example in its own part and a glossary
  in another, so each can be imported alone.
- Show how the items connect: a diagram of the worked example, and concept maps of a glossary, gathered in one folder
  `Diagrams`.
- A key the default configuration also has (`proposed`, `approved`, `refines`, ...) should have the default
  definition, so that it reads `same` against a model made with the defaults.
- Choose keys that say what they are (`QUESTION`, `option_for`): a key that already exists in a model with another
  meaning shows as `differs`.

## Bundled templates

| Id | Name | Parts |
|---|---|---|
| `ibis` | IBIS: questions, options and arguments | schema, rules, example |
| `sdk` | SDK terminology: software on heterogeneous embedded and PC systems | schema, content, questions |
| `business` | Business: goals, stakeholders, capabilities and measures | schema, rules, content, example |
| `economics` | Economics: costs, benefits, budgets and assumptions | schema, rules, content, example |
| `knowledge` | Knowledge: claims, sources, verifications and lessons | schema, rules, content, example |

**Diagrams.** Every bundled template gathers its diagrams in a top-level folder `Diagrams`. IBIS, Business, Economics and
Knowledge have a worked example that uses every type and link of the template, with its diagram. The four glossaries have
a concept map of each section (24 in all): its terms joined by `relates to` links whose label names the relation. A
concept map is read from the upper term to the lower one ("Customer *is a kind of* Stakeholder"), since `relates to`
draws no arrow. The concept maps come with part `content`, the example diagram with part `example`.

**IBIS** (Issue-Based Information System, Kunz and Rittel, 1970) argues a decision in the open. A *Question* is
answered by *Options* (`responds to`); *Arguments* `support` or `object to` an option and are `based on` the
requirements they rest on; an *ADR* `resolves` the question and `chooses` one option. The example asks how to store
recorded times (local time, UTC, or local time with its offset) and decides for UTC.

```
sg.py template preview ibis                                   # look at all of it first
sg.py template import ibis                                    # the types, statuses and link types only
sg.py template import ibis --parts schema,example --rules ibis-option-responds-to-question
```

**SDK terminology** is a glossary of about 145 generally known terms for SDKs and runtimes that run on microcontrollers,
microprocessors and PCs, often with accelerators, in twelve sections (API layering, data and memory, dataflow graphs,
execution and concurrency, hardware and backends, interfaces and versions, clients, validation, errors and
observability, performance, testing, design process), and a separate part `questions` with twelve open design questions
(type Question, the same as in IBIS).

**Business** models why an organisation does something: Goal, Stakeholder, Capability, Value proposition, Business
process, KPI (unit, baseline, target) and Business rule, with the default B-REQ. Links: serves, measures, matters to,
enables, governs. Rules: every business requirement serves a goal; every KPI measures a goal. Its example sets a goal
for answering customer requests, with its measure, the capability, process and rule behind it, and who it matters to.

**Economics** weighs options and decisions: Cost, Benefit and Budget (amount, unit, period), Resource and Assumption,
with Option (as in IBIS) and the default ADR. Links: cost of, benefit of, charged to, needs, relies on. Rules: every
cost and every benefit belongs to something. Its example weighs buying against building a tool for a manual task.

**Knowledge** records what a team believes and why: Claim, Source, Verification, Assumption, Hypothesis and Lesson
learned, with the default ADR. Links: comes from, checks, learned from, relies on. Rules: every claim comes from a
source; a validated claim has a verification. Its example decides whether to add a cache, from a hypothesis and a claim
that were checked, an assumption, two sources and a lesson.

The glossary terms (type Term) come in as Proposed: adapt the wording and approve them. A term that appears in several
glossaries has one definition. The four glossaries are written from markdown sources in `templates/src/`: an item is
`- **Term**: definition.`, a relation of the section's concept map is `> Term | relation | Other term`. Every term of a
section is in at least one relation; the generator lays each map out in rows so that every link goes downward.

The bundled templates are built by `templates/build_templates.py` (standard library only) and stored; a test builds
them again and fails on any difference. Definitions that several templates share, and keys that the default
configuration also has, are written once there, so they are identical everywhere and import as `same` into a model made
with the defaults. Each bundled template imports alone into a default model, a minimal model (`init --minimal`) and a
model like the stored example, and all of them together give the same configuration in any order. To change a bundled
template, change the script and run it:

```
python templates/build_templates.py           # write the templates
python templates/build_templates.py --check   # exit 1 when a stored template is out of date
```
