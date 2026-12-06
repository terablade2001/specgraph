"""ADR-047: coverage rules covered by code or tests, and gates; format version 4.

Phase 1: format 4 (REQ-STO-09), the fields `cover` and `level` (REQ-TRC-07), and code rules checked by a full
`refs` (REQ-REF-08). The code fixtures come from test_refs.py: the model and the code are separate repositories.
"""
import json
import sqlite3

import pytest

from conftest import do
from specgraph import (FORMAT_VERSION, READABLE_VERSIONS, index as I, merge as MG, model as M, ops as O,
                       stamp as S, validate as V)
from specgraph.store import StoreError
from test_refs import MK, code, model, run, write   # noqa: F401 (fixtures)

LINK_RULE = {"description": "An approved requirement is implemented", "stereotype": "REQ", "statuses": ["approved"],
             "linkType": "implements", "direction": "incoming", "other": None}


def rule(ada, **value):
    return do(ada, "config.put", kind="coverageRules", value=value)


def code_rule(ada, cover="test", level="report", stereotype="REQ", statuses=("approved",), **extra):
    value = {"description": "%s %s named in %s" % (stereotype, "/".join(statuses), cover), "stereotype": stereotype,
             "statuses": list(statuses), "cover": cover, "level": level}
    value.update(extra)
    return rule(ada, **value)


# -- REQ-STO-09: format version 4 -----------------------------------------------------------------------------

def test_sto09_format_4_reads_versions_1_to_4():
    # specgraph: REQ-STO-09
    assert FORMAT_VERSION == 4 and READABLE_VERSIONS == (1, 2, 3, 4)


def test_sto09_version3_file_is_read_and_upgraded_on_first_change(ada, keys):
    # specgraph: REQ-STO-09
    key = rule(ada, **LINK_RULE)
    m = ada.load()
    for r in m["config"]["coverageRules"].values():
        r.pop("cover"), r.pop("level")
    m["formatVersion"] = 3
    S.make_stamp(m, "ada", keys["ada"], "0.8.0", [])
    M.save(ada.path, m)
    old = ada.load()
    assert old["formatVersion"] == 3 and not V.errors(old)                 # read and valid as it is
    do(ada, "folder.create", name="After the upgrade")
    m = ada.load()
    assert m["formatVersion"] == 4 and not V.errors(m)
    assert m["config"]["coverageRules"][key]["cover"] == "link"
    assert m["config"]["coverageRules"][key]["level"] == "report"


def test_sto09_upgrade_changes_no_behaviour(ada):
    # specgraph: REQ-STO-09
    rule(ada, **LINK_RULE)
    do(ada, "element.create", stereotype="REQ", folder=do(ada, "folder.create", name="F"), topic="t", status="approved")
    m = ada.load()
    before = V.coverage_violations(m)
    for r in m["config"]["coverageRules"].values():
        r.pop("cover"), r.pop("level")
    m["formatVersion"] = 3
    assert V.coverage_violations(m) == before and len(before) == 1
    O.upgrade(m, "ada", O.now_iso())
    assert V.coverage_violations(m) == before


def _cfg(version, **rules):
    return {"formatVersion": version, "config": {"stereotypes": {}, "statuses": {}, "linkTypes": {},
                                                 "coverageRules": dict(rules)}}


def test_sto09_merge_of_a_version3_and_a_version4_side_has_no_conflict():
    # specgraph: REQ-STO-09
    old = dict(LINK_RULE)
    base = _cfg(3, r1=dict(old))
    ours = _cfg(4, r1=dict(old, cover="link", level="report"))           # upgraded by 0.9.0, nothing else
    theirs = _cfg(3, r1=dict(old, description="Changed by 0.8.0"))      # a real change, made by the old tool
    merged, conflicts = MG.merge3(base, ours, theirs)
    assert conflicts == []
    assert merged["formatVersion"] == 4
    assert merged["config"]["coverageRules"]["r1"] == dict(old, description="Changed by 0.8.0", cover="link",
                                                           level="report")


def test_sto09_a_reader_of_versions_1_to_3_refuses_version_4(ada, monkeypatch):
    # specgraph: REQ-STO-09
    with open(ada.path, encoding="utf-8") as fh:
        text = fh.read()
    assert M.parse(text)["formatVersion"] == 4
    monkeypatch.setattr(M, "READABLE_VERSIONS", (1, 2, 3))              # what 0.8.0 knows
    with pytest.raises(M.ModelError, match="unsupported formatVersion 4"):
        M.parse(text)


# -- REQ-TRC-07: a rule is covered by a link, a marker in tests, in code or either -----------------------------

def test_trc07_a_new_rule_is_covered_by_a_link_and_reports(ada):
    # specgraph: REQ-TRC-07
    key = rule(ada, **LINK_RULE)
    r = ada.load()["config"]["coverageRules"][key]
    assert r["cover"] == "link" and r["level"] == "report"


@pytest.mark.parametrize("cover", ["test", "code", "marker"])
def test_trc07_a_code_rule_has_no_link_fields(ada, cover):
    # specgraph: REQ-TRC-07
    key = code_rule(ada, cover=cover)
    r = ada.load()["config"]["coverageRules"][key]
    assert r["cover"] == cover and not {"linkType", "direction", "other"} & set(r)
    link = rule(ada, **LINK_RULE)                                       # a link rule turned into a code rule
    do(ada, "config.put", kind="coverageRules", key=link, value={"cover": cover})
    r = ada.load()["config"]["coverageRules"][link]
    assert r["cover"] == cover and not {"linkType", "direction", "other"} & set(r) and not V.errors(ada.load())


@pytest.mark.parametrize("change, words", [
    ({"cover": "tests"}, "cover must be one of"), ({"level": "block"}, "level must be one of"),
    ({"cover": None}, "cover must be one of"), ({"level": None}, "level must be one of")])
def test_trc07_cover_and_level_are_checked(ada, change, words):
    # specgraph: REQ-TRC-07
    key = rule(ada, **LINK_RULE)
    with pytest.raises(StoreError, match=words):
        do(ada, "config.put", kind="coverageRules", key=key, value=change)


def test_trc07_a_link_rule_needs_its_link_fields_and_a_code_rule_has_none(ada):
    # specgraph: REQ-TRC-07
    key = code_rule(ada)
    with pytest.raises(StoreError, match="linkType must exist"):
        do(ada, "config.put", kind="coverageRules", key=key, value={"cover": "link"})
    m = ada.load()
    m["config"]["coverageRules"][key]["linkType"] = "implements"        # written outside the tool
    assert any("only for cover 'link'" in e["message"] for e in V.errors(m))
    m = ada.load()
    del m["config"]["coverageRules"][key]["cover"]                       # required in format 4
    assert any("cover must be one of" in e["message"] for e in V.errors(m))


def test_trc07_validate_never_checks_a_code_rule(ada):
    # specgraph: REQ-TRC-07
    code_rule(ada)
    do(ada, "element.create", stereotype="REQ", folder=do(ada, "folder.create", name="F"), topic="t", status="approved")
    m = ada.load()
    assert V.coverage_violations(m) == [] and not V.validate(m)


def test_trc07_index_has_cover_level_and_the_elements_of_code_rules(ada):
    # specgraph: REQ-TRC-07
    fid = do(ada, "folder.create", name="F")
    a = do(ada, "element.create", stereotype="REQ", folder=fid, topic="a", status="approved", label="REQ-X-1")
    do(ada, "element.create", stereotype="REQ", folder=fid, topic="b", status="proposed", label="REQ-X-2")
    do(ada, "element.create", stereotype="REQ", folder=fid, topic="c", status="deprecated", label="REQ-X-3")
    link = rule(ada, **LINK_RULE)
    code = code_rule(ada, cover="marker", level="gate", statuses=("approved", "deprecated"))
    info = I.ensure(ada.path)
    try:
        con = sqlite3.connect(info["path"])
        rows = dict((k, (c, l)) for k, c, l in con.execute("SELECT key, cover, level FROM config_coverage_rules"))
        scope = con.execute("SELECT rule, element FROM coverage_scope").fetchall()
        viol = con.execute("SELECT rule, level FROM coverage_violations").fetchall()
        con.close()
    finally:
        I.release(info)
    assert rows == {link: ("link", "report"), code: ("marker", "gate")}
    assert scope == [(code, a)]                       # a retired element never needs a marker (it may not have one)
    assert viol == [(link, "report")]


# -- REQ-REF-08: a full `refs` reports the gaps of code rules; a gate fails --check ------------------------------

@pytest.fixture
def gaps(ada, model, code):
    """REQ-A-04 is approved and named nowhere; B-REQ-2 only in code; B-REQ-1 in a test and in code; REQ-A-01 in tests
    and in docs (code: not under a tests path)."""
    folder = ada.load()["elements"][model["ids"]["REQ-A-01"]]["folder"]
    for label, st in (("REQ-A-04", "REQ"), ("B-REQ-2", "B-REQ")):
        model["ids"][label] = do(ada, "element.create", stereotype=st, folder=folder, topic="Topic of " + label,
                                 label=label, status="approved")
    write(code, "src/only_code.py", "# %s B-REQ-2\n" % MK)
    return model


def test_ref08_a_report_rule_lists_its_gaps_and_does_not_fail(ada, gaps, run):
    # specgraph: REQ-REF-08
    code_rule(ada, cover="test", level="report", description="An approved requirement is named in tests")
    rc, out, _ = run()
    assert rc == 0 and "1 gap(s) of coverage rules" in out
    rc, out, _ = run("--check")
    assert rc == 0
    gap = [l for l in out.splitlines() if "REQ-A-04" in l]
    assert len(gap) == 1 and "named in no test" in gap[0] and "An approved requirement is named in tests" in gap[0]
    assert "report" in gap[0] and "REQ-A-01" not in out


def test_ref08_a_gate_rule_fails_the_check(ada, gaps, run):
    # specgraph: REQ-REF-08
    code_rule(ada, cover="test", level="gate")
    rc, out, _ = run("--check")
    assert rc == 1
    gap = [l for l in out.splitlines() if "REQ-A-04" in l][0]
    assert "named in no test" in gap and "older than the model" in gap
    assert "1 finding(s)" in out


@pytest.mark.parametrize("cover, missing", [("test", ["B-REQ-2"]), ("code", []), ("marker", [])])
def test_ref08_tests_code_or_either(ada, gaps, run, cover, missing):
    # specgraph: REQ-REF-08
    code_rule(ada, cover=cover, level="gate", stereotype="B-REQ")
    rc, out, _ = run("--check")
    assert rc == (1 if missing else 0)
    assert ("B-REQ-2" in out) == bool(missing) and "B-REQ-1" not in out


def test_ref08_a_new_marker_closes_the_gap(ada, gaps, run, code):
    # specgraph: REQ-REF-08
    code_rule(ada, cover="code", level="gate")
    rc, out, _ = run("--check")
    assert rc == 1 and "REQ-A-04 is named in no code" in out and "REQ-A-01" not in out   # docs/notes.md is code
    write(code, "src/a.py", "# %s REQ-A-04\n" % MK)
    rc, out, _ = run("--check")
    assert rc == 0 and out.strip().endswith("ok"), out


def test_ref08_staged_ignores_code_rules(ada, gaps, run, code):
    # specgraph: REQ-REF-08
    code_rule(ada, cover="test", level="gate")
    write(code, "src/new.py", "# %s REQ-A-01\n" % MK)
    from conftest import git
    git(code, "add", "src/new.py")
    rc, out, _ = run("--check", "--staged")
    assert rc == 0 and "REQ-A-04" not in out


def test_ref08_sql_answers_the_gaps_after_a_full_refs(ada, gaps, run):
    # specgraph: REQ-REF-08
    key = code_rule(ada, cover="test", level="report")
    run()
    con = sqlite3.connect(I.index_path(gaps["path"]))
    try:
        rows = con.execute(
            "SELECT s.rule, e.label FROM coverage_scope s JOIN elements e ON e.id = s.element WHERE NOT EXISTS "
            "(SELECT 1 FROM code_refs c WHERE c.element = s.element AND c.kind = 'test') ORDER BY e.label").fetchall()
    finally:
        con.close()
    assert rows == [(key, "REQ-A-04")]


def test_ref08_without_code_rules_the_output_is_as_before(gaps, run):
    # specgraph: REQ-REF-08
    rc, out, _ = run()
    assert rc == 0 and "gap" not in out
    rc, out, _ = run("--check")
    assert rc == 0 and out.strip().endswith("ok")
