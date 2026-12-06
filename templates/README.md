# Templates

Worked examples of how to model a method or a field with specgraph, to import into a model or only to look at (ADR-048).
They are learning material: general, publicly known knowledge, written for specgraph in plain words.

| File | Template | Parts |
|---|---|---|
| `ibis.template.json` | IBIS: questions, options and arguments, with a worked example | schema, rules, example |
| `sdk.template.json` | SDK terminology for software on heterogeneous embedded and PC systems, and open design questions | schema, content, questions |
| `business.template.json` | Business: goals, stakeholders, capabilities and measures, with a worked example and a glossary | schema, rules, content, example |
| `economics.template.json` | Economics: costs, benefits, budgets and assumptions, with a worked example and a glossary | schema, rules, content, example |
| `knowledge.template.json` | Knowledge: claims, sources, verifications and lessons, with a worked example and a glossary | schema, rules, content, example |

Each template gathers its diagrams in a folder **Diagrams**: the diagram of its worked example, and a concept map of each
glossary section, read from the upper term to the lower one.

```
python sg.py template preview <id>     # look at all of it in the read-only viewer; changes nothing, needs no key
python sg.py template show <id>        # parts, rules, and how its types meet your model
python sg.py template import <id>      # add the chosen parts to your model as one signed change
```

How to use them, and the format of a template: [docs/TEMPLATES.md](../docs/TEMPLATES.md).

## The content

- **What it is.** Definitions of generally known terms of software design, business, economics and reasoning, one or two
  sentences each, and textbook examples. It is meant to help people learn specgraph, and to learn or check common
  vocabulary of these fields; it is not authoritative. Adapt the wording to your project before you approve a term.
- **Who wrote it.** Claude (model Opus 5.5), an AI model made by Anthropic, wrote every text of these templates for specgraph in
  December 2026, from general knowledge, in its own wording. It names no product and describes none. Examples are general
  situations that name no organisation, project or person; their numbers are illustrative.
- **Names.** Methods and standards are named only to identify them: IBIS, MISRA C, PERT, OKR, SWOT, Net Promoter Score, Business
  Model Canvas, Brooks's law, semantic versioning. These names and any trademarks among them belong to their owners and are
  used for reference only; no endorsement is implied.
- **How it was checked.** Claude read every shipped template in full and records what it checked, what it found and what that
  does not prove in [CONTENT-REVIEW.md](CONTENT-REVIEW.md), with the hash of each file it covers.
- **Licence.** MIT, like the rest of the project.

## Changing a template

The templates are built by `build_templates.py` (standard library only) and stored; never edit a `.template.json` by hand. The
glossaries and questions are in `src/*.md`, one item per line (`- **Term**: definition.`), with the relations of each section's
concept map (`> Term | relation | Other term`); the types, statuses, link types, rules and worked examples are in the
script, which also lays out the diagrams. Definitions shared by several templates, and keys that the default configuration also has, are written
once there, so they are identical everywhere.

```
python templates/build_templates.py           # write the templates
python templates/build_templates.py --check   # exit 1 when a stored template is out of date (a test runs this)
```

A changed template needs a new content review before a release.
