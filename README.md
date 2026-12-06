# specgraph

**Specifications as a graph, in one file, in your Git repository.**

Requirements, decisions, risks, tests – any types you define – with typed links between them. People edit them in a
graphical editor in the browser. AI agents read them with queries and change them with commands. Every change is signed,
and the history is Git.

> **specgraph is a requirements and traceability model. It is not a task or agent orchestrator.** It holds what must be true,
> why, and how that is checked. It does not plan work, run agents or call a language model.

- Needs only **Python**, `git` and `ssh-keygen`. No packages, no server, no database, no account.
- Everything stays on your machine. MIT licence.

**New here?** The flier [SpecGraph_flier.pdf](SpecGraph_flier.pdf) shows what it is and what it is for in twelve pages of
pictures, a five-minute read. Its pictures show version 0.10.0.

> **Version 0.11.0**, an early version: it works for its author, on Windows with
> Python 3.13. Linux and macOS should work but are not checked. Nobody independent has reviewed the signing and the
> security: see [Good to know](#good-to-know).

![The editor: folder tree, a diagram that leads from code, decision and test through a requirement to the business goal, and the properties of the selected element](docs/img/editor-diagram.png)

## Try it in two minutes

You need Python and Git. No SSH key and no account: this only looks.

```
git clone https://github.com/terablade2001/specgraph.git
cd specgraph
pip install uv
python -m uv venv --python 3.13 .venv
```

Activate the environment, in every new terminal:

| Windows | Linux, macOS, Git Bash on Windows |
|---|---|
| `.venv\Scripts\activate` | `source .venv/bin/activate` (Git Bash: `source .venv/Scripts/activate`) |

Open the model that specgraph keeps of itself:

```
python sg.py --file specgraph-model.json serve --read-only
```

Your browser opens. Start with the diagrams in the folder *Start here*: double-click one. Ctrl+C in the terminal stops it.

## What you can do

**See how things hang together.** A link belongs to the model, so it appears on every diagram that shows both ends. *Trace* on an
element shows what it leads to and what depends on it, across the whole model.

![Trace of a requirement: the feature, need and goal it serves, and the decisions, code and tests that depend on it](docs/img/editor-trace.png)

**Find things.** Search results are grouped by type, and everything on the diagram that was not found fades.

![Search for "merge": results in groups per type, the other elements on the diagram are transparent](docs/img/editor-search.png)

**Check what is missing.** The matrix sets any two types against each other. Coverage rules, such as "every approved requirement
has a test", report gaps under *Check*. A rule can be limited by a field, for example to requirements whose *verification* is
*Test*.

![Matrix of features against user requirements](docs/img/editor-matrix.png)

Also: your own types, statuses and fields; diagrams on diagrams; folder locks; undo; merging of parallel work, item by item;
history of every element in words. All of it is in the [user guide](docs/GUIDE.md).

## Start your own model

Changes are signed with your SSH key, so it must be loaded in `ssh-agent` (one key only). In the folder of your repository, in a
terminal with the environment active (Windows: Git Bash):

```
eval "$(ssh-agent -s)"
ssh-add
python sg.py init
python sg.py install-hooks
git add specmodel.json .gitattributes
git commit -m "Start the model"
python sg.py serve
```

`init` starts with types for software: business, user and system requirements, features, decisions, tests and more.
For anything else (notes, documents, a mind map) use `init --minimal`: three plain types and three link types, to rename or extend.

Copy `sg.py` and the folder `specgraph/` into your repository first, or stay in this one to play. Others run `install-hooks` once
and send you their **public** key; you add them under *Users*. No key yet, or a message you don't understand:
[setup in the user guide](docs/GUIDE.md#setup-once-per-person-about-two-minutes).

## Learn from templates

specgraph comes with five templates: worked examples of how to model a method or a field, written as learning material
of general, publicly known knowledge. Look at one in the browser before you decide anything. Nothing reaches your model,
and no key is needed:

```
python sg.py template preview ibis
```

| Template | The case it shows | Preview |
|---|---|---|
| `ibis` | **IBIS**: a contested decision argued in the open. A question, the options that respond to it, arguments for and against each, the requirements they rest on, and the ADR that decides. Example: *how to store recorded times* (local time, UTC, or local time with its offset) | `python sg.py template preview ibis` |
| `sdk` | **SDK terminology**: about 145 general terms of SDKs and runtimes on microcontrollers, microprocessors and PCs with accelerators, in twelve sections (API layering, memory, dataflow graphs, concurrency, hardware, versions, errors, performance, testing …), each with a concept map, and twelve open design questions | `python sg.py template preview sdk` |
| `business` | **Business**: goals, stakeholders, capabilities, value propositions, processes, KPIs and business rules, traced to business requirements. Example: *answering customer requests*; a glossary of strategy and business terms | `python sg.py template preview business` |
| `economics` | **Economics**: costs, benefits, budgets, resources and assumptions on options and decisions. Example: *buy or build a tool for a manual task*; a glossary of cost, value-over-time and estimation terms | `python sg.py template preview economics` |
| `knowledge` | **Knowledge**: claims, the sources they come from, verifications, hypotheses and lessons learned, and the decisions that rely on them. Example: *should a cache be added*; a glossary of evidence and reasoning terms | `python sg.py template preview knowledge` |

Start with the folder **Diagrams** of each template: double-click a diagram to open it. *Example: …* shows a worked
example that uses every type and link of the template. *Concept map: …* shows how the terms of one glossary section relate;
read each link from the upper term to the lower one ("Mutex *prevents* Race condition"). Ctrl+C in the terminal stops the
viewer and deletes its temporary copy.

To read a template as text, or to add it to your model as one signed change that you can revert like any commit:

```
python sg.py template list                                   # the five templates
python sg.py template show ibis                              # parts, rules, and what clashes with your model
python sg.py template import ibis --parts schema,example --dry-run   # what an import would do; changes nothing
python sg.py template import ibis --parts schema,example     # types, statuses, links and the worked example
```

An import never overwrites a type or status your model already has; it reports the differences. Rules come in only when
you name them with `--rules`, always as reports, never as gates. Details: [docs/TEMPLATES.md](docs/TEMPLATES.md). How the
content was written and checked: [templates/README.md](templates/README.md).

## From specifications to code

Write in a test or in code which specification it serves, with the marker `specgraph:` and one or more labels:

```python
def test_refund_needs_a_reason():
    # specgraph: REQ-PAY-04 REQ-PAY-05
```

Any language works: a comment, a docstring or `<!-- specgraph: ADR-012 -->`. Text without the marker is never read. Then:

```
python sg.py --file <model> refs --code <code folder>            # how many references, to how many elements
python sg.py --file <model> refs --code <code folder> REQ-PAY-04 # where one element is mentioned
python sg.py --file <model> refs --code <code folder> --check    # exit 1 on a label that names no element,
                                                                  # or a rejected or deprecated one
```

The model and the code may live in different branches, folders or repositories: give the model as a path, for example a checkout
of your specifications branch. A small `specgraph-refs.json` in the code folder saves the options; `install-hooks --code` then
checks the staged files on every commit. specgraph never fetches: a label that is missing may just mean that your copy of the model
is older than the code, and the message says which model it used. Details: [user guide](docs/GUIDE.md#references-from-code).

The other way round, a coverage rule can require that elements are named in code: *"an implemented requirement is named in
tests"*. A full `refs` lists the elements that no marker names. A rule at level `gate` makes `refs --check` fail on them, and a gate
on links refuses any change to the model that breaks it; only an administrator sets one. See
[coverage rules](docs/GUIDE.md#coverage-rules).

## Working with AI agents

Agents ask the model through `sg.py` and never open the file: that is exact, cheap on tokens, and works at 10 000 elements. They
change it only with `sg.py apply`, which checks and signs like the editor. Tell them so, for example in your `CLAUDE.md`:

```
Specifications are in specmodel.json. Never open or edit that file. Read it with sg.py (sql, search, show,
trace, impact; AI labels when `sg.py ai status` shows some) and change it with sg.py apply,
as docs/AGENTS.md of specgraph says.
```

Then ask in plain words, for example on this project's own model:

| You ask | The agent uses |
|---|---|
| What breaks if we change REQ-STO-06? | `impact`, `trace` |
| Which tests check REQ-STO-06? | `refs REQ-STO-06` |
| Which approved requirements have no test? | `sql` (coverage, links) |
| Explain everything about protecting people from losing work | AI labels, then `show` |
| Do any decisions about locking contradict each other? | AI labels, links, notes |
| Add a requirement for X and link it to its feature | `apply` |

### The AI layer: labels that find by meaning

Words differ: "confirmation before deleting", "undo" and "atomic writes" are all about not losing work. The AI layer is an
**optional** second file, `specmodel.ai.json`, in which an agent notes the meaning of each element:

1. **Vocabulary** – a short list of concepts, each with a definition ("Data loss protection: not losing work by accident …").
2. **Labels** – 0 to 3 concepts per element.
3. **Findings** – an agent reviews the specs concept by concept and reports duplicates, contradictions and gaps. You decide.

*Labels find, specs answer*: they lead the agent to the right elements, and it then reads those. specgraph itself never calls a
language model; you start the agent you like. On a test model of 1 000 elements, agents found 87% of the elements of a
subject with labels, and 37% without ([measurements](evals/results/LABELS-EVAL.md)).

**See it in the editor.** The tab *AI Layer* shows the labels, rules and findings of an element. A click on a concept lists its
elements, and everything else on the diagram fades.

![The AI Layer tab: the labels of a requirement with their definitions, and the elements of the concept "Merge conflict" below the diagram](docs/img/editor-ai.png)

**What to run, and when.** These are rules of thumb, not measurements.

| | When | How often | Say to your agent |
|---|---|---|---|
| **Build the vocabulary** | The model has its main subjects, from about 50–100 elements. Smaller models rarely need it | Once | "Build the AI vocabulary with `sg.py ai todo --vocab`" |
| **Check the vocabulary** | A new subject came in, agents find no fitting concept, or one concept fits almost everything | Before a release, or when the model grew by about a quarter | "Check whether the AI vocabulary still fits" |
| **Label** | `sg.py ai status` shows `unlabelled` or `stale` above 0 | After a batch of changes, before you merge the branch | "Label what is new or stale with `sg.py ai todo`" |
| **Review the specs** | Labels are up to date | Before a release, or after big changes | "Review the specs with `sg.py ai review`" |

- A label pass only asks for new and changed elements, so it is small. Changing a concept makes its labels stale: change the
  vocabulary rarely, and before labelling.
- Use a strong model for the vocabulary and reviews. A cheaper one is enough for labels.
- Cost: about 470K tokens for the first pass over 1 000 elements, afterwards only the changes.
- The agent writes a file of operations; you read it and apply it with your key: `sg.py ai apply --ops-file FILE --model NAME`. The
  vocabulary and findings need an administrator. Then commit the two `*.ai.*` files.

Everything in detail, for you and your agent: [docs/AGENTS.md](docs/AGENTS.md).

## Good to know

- **Made with AI.** Claude (Anthropic) wrote much of the code and documentation. The maintainer directs and reviews the work but
  cannot guarantee to have understood or verified every line. Claude's own account: [AI-Disclaimer.md](AI-Disclaimer.md).
  "As is", without warranty ([LICENSE](LICENSE)).
- **For people who trust each other.** Signatures and hooks show accidents and changes made outside the tool. Someone who may push
  can also change the tool or the history: protect the branch if you need more. What the signatures prove and do not
  prove: ADR-003 in [docs/ADRS.md](docs/ADRS.md).
- **Security.** The editor listens only on your machine, needs a one-time token and never runs content of a model. The tool never
  reads a private key. The [security review](docs/SECURITY-REVIEW.md) covers 0.10.0.
- **Repositories you do not trust.** `serve --read-only` starts no program that such a repository names. Other commands start
  none of the known ones, but Git itself obeys the settings in its `.git` folder: do not work in an unpacked or shared one
  you do not trust. A clone made by you is fine.
- **Hooks can be skipped.** Run `python sg.py audit --all` now and then; it checks the whole history.
- **Never edit the model file by hand.** If it happens: `git checkout -- specmodel.json`, or `python sg.py adopt` to take
  responsibility for the change.

## Where to read on

| | |
|---|---|
| [docs/GUIDE.md](docs/GUIDE.md) | User guide: setup, editor, branches, checks, several models |
| [docs/AGENTS.md](docs/AGENTS.md) | For AI agents: reading, changing, labelling, reviewing |
| [docs/FORMAT.md](docs/FORMAT.md) | The file format |
| [docs/TEMPLATES.md](docs/TEMPLATES.md) | Templates: preview, import, the template format |
| [templates/README.md](templates/README.md) | The bundled templates and how their content was checked |
| [docs/ADRS.md](docs/ADRS.md) | Decisions and their reasons |
| [CHANGELOG.md](CHANGELOG.md) | What changed |
| `specgraph-model.json` | specgraph's own specifications, with diagrams and AI labels |
| `specmodel.example.json` | A small example: a library app, 26 elements |
