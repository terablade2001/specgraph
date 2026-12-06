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
records events across time zones meets. No organisation, project, customer or person is named; the only numbers are the year
of IBIS, the steps of a method, the weights of the PERT formula and a count of terms.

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
| `ibis` | 15 (and 18 links, one diagram) | about 670 | all |
| `sdk` | 157 (145 terms, 12 questions) | about 3,180 | all |
| `business` | 47 terms | about 1,240 | all |
| `economics` | 45 terms | about 1,230 | all |
| `knowledge` | 45 terms | about 1,150 | all |

Read in full: every name, description and how-to text of the templates, every type, status, link type and rule description,
every element's topic and notes, every folder name, the four sources in `src/` and the generator.

## How it was checked

1. **Reading.** Every text listed above was read in full, for errors of fact, for wording that could come from a known source,
   and for anything that names or describes a product, an organisation or a person.
2. **Searches over the shipped files.** Every word starting with a capital letter was listed and read: apart from ordinary
   words and abbreviations of the fields (API, DMA, RTOS, KPI, NPV, …), the only names are the methods and standards above. No
   link, address, e-mail address or trademark sign occurs. Every number was listed (see *Result*).
3. **Consistency, by tests** (`tests/test_templates.py`): the stored templates are exactly what `build_templates.py` builds; a
   type, status or link type shared by several templates is defined identically in each; a term that appears in several
   glossaries has one definition; each template imports alone into a default, a minimal and an example model without errors, and
   all of them together give the same configuration in either order; each example satisfies its own rules.

## Found and corrected before the release

1. Two terms were defined in two glossaries with different words (*Trade-off* in SDK and Economics, *Bottleneck* in SDK and
   Business). Each now has one definition, and a test keeps it so.
2. *Assumption* was both a type and a glossary term in Economics, defined twice. The glossary term was removed there; the type
   and the Knowledge glossary keep it.
3. The SDK description gave a wrong number of terms; it was corrected to the real count.

## Reviewed files

10 files. Each hash is the git object id of the file; check one with `git hash-object <file>`.

| File | Git object id |
|---|---|
| `business.template.json` | `9034aad6330142f500c73417cfcc91d8e34043fd` |
| `economics.template.json` | `9fce94d731fceac21c9db45971cf3d02f3aa9abf` |
| `ibis.template.json` | `33e591750e7c36099fadc2a1b29b12da1f247974` |
| `knowledge.template.json` | `cae20b1c230277d049f619abff1bae463ef70524` |
| `sdk.template.json` | `83c1b1c1581f86c1a72474ac1e02e88dcd4c5e41` |
| `build_templates.py` | `afdb03c2688cb75645cca018da554e90e2f3addd` |
| `src/business.md` | `e8f7aebf71ca4bbea5e48142923794c6bc40a62f` |
| `src/economics.md` | `abf503072de4097b6813fa43413355b66a98a8ae` |
| `src/knowledge.md` | `2752579da7e56c6bf82ee7d92dea220f3a2f4c37` |
| `src/sdk.md` | `857a9e43928c1418c0ece22eab126fd7220340e9` |
