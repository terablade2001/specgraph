# Content review of the bundled templates

- **Reviewed by:** Claude (model Opus 5.5), an AI model made by Anthropic, at the request of the project owner.
- **Date:** 2026-12-06, for specgraph 0.10.0.
- **Covers:** the five templates in this folder, their sources in `src/` and `build_templates.py`, exactly as listed with their
  hashes at the end. A file whose hash differs is not covered.
- **Question asked:** is every text of the templates general, publicly known knowledge in original wording, free of any product,
  and correct as far as can be checked; and is anything in it copied or tied to a person, organisation or project?

## What this document is, and is not

- It says what was read, how it was checked and what was found.
- It is **not a legal opinion**, not a proof of origin and not an independent review. The same AI model wrote the templates and
  this review; no person with expertise in these fields has checked them.
- It cannot prove that a sentence matches no published text: a short definition of a common term can match someone else's
  wording by chance. No web search was made to look for matches.
- The definitions are short and general. They are a starting point for a team's own glossary, not an authority.

## Result

**Nothing was found that is not general knowledge, and no product is named or described.** Every text was written by Claude for
specgraph, from general knowledge, in its own wording, and was not copied from a standard, book, website or any other document.
The examples are general textbook situations: the IBIS example asks how to store recorded times, a question every system that
records events across time zones meets; the Business example sets a goal for answering customer requests; the Economics example
weighs buying against building a tool for a manual task; the Knowledge example decides whether to add a cache. No organisation,
project, customer or person is named. The only numbers are the year of IBIS, the steps of a method, the weights of the PERT
formula, a count of terms, and the amounts of the Business and Economics examples (a baseline and target in percent, costs,
benefits and a budget in hours and in euros, a number of people), which are marked as illustrative.

**Methods and standards are named only to identify them**, as public knowledge: IBIS (Werner Kunz and Horst Rittel, 1970),
MISRA C, PERT, OKR, SWOT, Net Promoter Score, Business Model Canvas, Brooks's law and semantic versioning. `README.md` in this
folder says that such names belong to their owners and are used for reference only.

**Facts that were checked** against what is generally known: IBIS was described by Kunz and Rittel in 1970; MISRA C is a coding
standard for C in safety-related systems; the PERT three-point formula weights the most likely value by 4 and divides by 6; the
Business Model Canvas has nine building blocks; Net Promoter Score asks how likely customers are to recommend; semantic
versioning is MAJOR.MINOR.PATCH with a major change breaking compatibility; Brooks's law says that adding people to a late
software project makes it later; UTC has no daylight saving time; a UTC offset does not identify a time zone. Each definition was
read for errors of fact; none was found after the corrections listed below.

## What was read

| Template | Elements | Words of text | Read |
|---|---|---|---|
| `ibis` | 15 (18 links, 1 diagram) | about 700 | all |
| `sdk` | 157: 145 terms, 12 questions (130 links, 12 diagrams) | about 3,630 | all |
| `business` | 56: 47 terms, 9 in the example (51 links, 5 diagrams) | about 1,600 | all |
| `economics` | 58: 45 terms, 13 in the example (54 links, 5 diagrams) | about 1,630 | all |
| `knowledge` | 55: 45 terms, 10 in the example (49 links, 5 diagrams) | about 1,530 | all |

Read in full: every name, description and how-to text of the templates, every type, status, link type and rule description,
every element's topic, notes and field values, every link label (the 253 relations of the concept maps), every folder and
diagram name, the four sources in `src/` and the generator. Three diagrams were looked at in the viewer; the layout of
the others is checked by tests only.

## How it was checked

1. **Reading.** Every text listed above was read in full, for errors of fact, for wording that could come from a known source,
   and for anything that names or describes a product, an organisation or a person. Each relation of a concept map was read
   as a sentence, from the upper term to the lower one, and checked against the definitions of both terms.
2. **Searches over the shipped files.** Every word starting with a capital letter was listed and read: apart from ordinary
   words and abbreviations of the fields (API, DMA, RTOS, KPI, NPV, …), the only names are the methods and standards above. No
   link, address, e-mail address or trademark sign occurs. Every number was listed (see *Result*).
3. **Consistency, by tests** (`tests/test_templates.py`): the stored templates are exactly what `build_templates.py` builds; a
   type, status or link type shared by several templates is defined identically in each; a term that appears in several
   glossaries has one definition; each template imports alone into a default, a minimal and an example model without errors, and
   all of them together give the same configuration in either order; each example satisfies its own rules and uses every type
   and link type of its template; every glossary term is on its section's concept map and in at least one relation, and every
   relation reads downward; no box of a diagram covers another.

## Found and corrected before the release

1. Two terms were defined in two glossaries with different words (*Trade-off* in SDK and Economics, *Bottleneck* in SDK and
   Business). Each now has one definition, and a test keeps it so.
2. *Assumption* was both a type and a glossary term in Economics, defined twice. The glossary term was removed there; the type
   and the Knowledge glossary keep it.
3. The SDK description gave a wrong number of terms; it was corrected to the real count.
4. Five relations of the concept maps were reworded. One was not true in general: *a hardware abstraction layer sits above
   the device drivers* holds in some systems, while in many embedded ones the drivers use the abstraction layer; it now says
   that the layer gives one interface to peripherals. The other four read badly as sentences or named the wrong term
   (*a plug-in extends the runtime*, where a plug-in is loaded by its host program through an interface).

## Reviewed files

10 files. Each hash is the git object id of the file; check one with `git hash-object <file>`.

| File | Git object id |
|---|---|
| `business.template.json` | `79382981812fe4087664e5fbb39d0209d2dd6e29` |
| `economics.template.json` | `c2c50fe4931d9ebb7d30259ebb796f25c4c0e501` |
| `ibis.template.json` | `8f56a46cd8435aa2ae7f9fff61a539338bc60fbe` |
| `knowledge.template.json` | `29bf965eb1440f74592eaa8c3a71bb28904ffa0c` |
| `sdk.template.json` | `bb698abbeb19aa8679c516df3cf461959230dc57` |
| `build_templates.py` | `a42e7e16ceb40881e8db618b1dde6f576763908f` |
| `src/business.md` | `2ed235236ac22a1b0ddd318c4b3b6661655e0257` |
| `src/economics.md` | `a72d6dd33d20a4bb7bad4b83797c7606634c3f07` |
| `src/knowledge.md` | `3038d81a7125202ece0337d44e1dac6aa8544eff` |
| `src/sdk.md` | `c24226350bb595c514ae6eb9e6426954671b4aff` |
