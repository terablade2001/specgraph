# Plan 0.9.0: coverage rules covered by code or tests, and gates

Design: ADR-047, approved by the owner on 2026-12-05. This file is the order of work; the ADR is the decision.
Branch: `13-Coverage_rules__gates_and_code_coverage`.

Each phase ends with a review by the owner before the next one starts. Model changes are ops files in the git-ignored
`evals/build/`, applied by the owner with their key. The model is never read or edited directly (ADR-039).

## Status

| Phase | State |
|---|---|
| 0. ADR-047 | done, approved 2026-12-05 |
| 1. Format 4 and code rules | done (commit 924d2c8; resizable dialogs 4ff4aea) |
| 2. Gates | done (commit 4064129) |
| 2b. Test patterns in `specgraph-refs.json` (ADR-047 §10) | done, owner's request 2026-12-06 |
| 3. Release preparation | done |

## Phase 1: format 4 and code rules

Tests first, in a new `tests/test_gates.py` (TEST-GATES), each test with its marker line.

1. **Format 4** (`__init__.py`, `ops.upgrade`, `model.py`): `FORMAT_VERSION = 4`, readable 1 to 4. The upgrade gives every
   coverage rule without them `cover: "link"` and `level: "report"`.
   Tests: upgrade from 3; a merge of a version-3 and a version-4 side gives no conflict for the upgrade; a reader that knows
   only 1 to 3 refuses version 4.
2. **The two fields** (`validate.check_config_value`, `ops.config.put`): `cover` in `link | test | code | marker`, `level` in
   `report | gate`; `linkType`, `direction`, `other` required for `link` and absent otherwise. `coverage_violations` skips code
   rules.
3. **Code rules in `refs`** (`refs.py`, `cli.cmd_refs`): a full scan lists elements a code rule applies to with no marker of the
   required kind. `report`: listed, exit code unchanged. `gate`: findings, `--check` exits 1. `--staged` ignores code rules.
   Tests on the two-repository fixture of `test_refs.py`.
4. **Index schema 8** (`index.py`): `config_coverage_rules.cover`, `.level`; `coverage_violations.level`; DOC rows.
5. **Editor rule form** (`web/app.js`): *Covered by* and *Level*; the link fields only for `cover: link`.
6. **This project's model** (ops file): REQ-TRC-07, REQ-REF-08, REQ-STO-09, ADR-047, TEST-GATES, links, AI labels; the code rule
   *"An implemented requirement is named in tests"* (REQ, `implemented`, `cover: test`, field filter
   `verification: [Test, null]`). **Owner decides** its level and the levels of the six existing rules (proposed: the two rules
   on implemented requirements become gates once phase 2 exists; until then everything stays `report`).
7. Done when: the full test suite passes, `refs --check` passes on this repository, `validate` gives 0 errors and 0 warnings.

## Phase 2: gates

1. **Gate check** (`rules.check_change`): refuse a change whose result has a gate violation (rule, element) that no state before
   it has. Message names the element and rule; for a new or stricter gate, list the violators (10, then "+N more"), and say
   "add the new link first".
2. **Administrators only**: create, change or delete a rule that is a gate before or after the change.
3. Hooks and `audit` get it through `check_change`; the merge commit that adds a violation fails `check --staged`.
4. **Editor**: shows the refusal; Check marks gate violations.
5. Model (ops file): REQ-TRC-08, REQ-CHK-09, RISK-15; the levels the owner chose.
6. Tests: each refused change (status, link delete, field, type, element delete) and the order that fixes it; an unrelated
   change is allowed; turning a gate on with violators is refused; relaxing is allowed; non-administrators refused; a batch is
   checked at its end; `--no-verify` caught by pre-push and `audit`.

## Phase 3: release preparation

Security review (0.9.0, test count, file hashes); GUIDE's *Settings* (test patterns, a monorepo example, who writes the
file); the model's REQ-REF-04 and ADR-047 notes (test patterns, §10); README, GUIDE, FORMAT (version 4 and "Older versions"), AGENTS, CLAUDE.md,
REQUIREMENTS, REQUIREMENTS-COVERAGE; CHANGELOG 0.9.0 starting with *upgrade everyone on a model together, CI and code
repositories that run `refs` included*; `VERSION = "0.9.0"`; PR and release texts.

## Out of scope

Models from a Git ref (phase D), rules counting markers per test function, a gate in `refs --check --staged`.
