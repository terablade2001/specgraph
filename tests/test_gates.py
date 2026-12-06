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


# -- Phase 2: gates on link rules (REQ-TRC-08, REQ-CHK-09) -------------------------------------------------------

from conftest import commit, git                     # noqa: E402
from specgraph import rules as R                     # noqa: E402
from specgraph.cli import main                       # noqa: E402

GATE = {"description": "An implemented requirement is verified", "stereotype": "REQ", "statuses": ["implemented"],
        "linkType": "verifies", "direction": "incoming", "other": None, "level": "gate"}


@pytest.fixture
def gated(ada):
    """r1 implemented, verified by t1; r2 approved, not verified; a gate rule on implemented requirements."""
    f = do(ada, "folder.create", name="Specs")
    ids = {"f": f}
    ids["t1"] = do(ada, "element.create", stereotype="TEST-INT", folder=f, topic="t1", label="TEST-1")
    ids["t2"] = do(ada, "element.create", stereotype="TEST-INT", folder=f, topic="t2", label="TEST-2")
    ids["r1"] = do(ada, "element.create", stereotype="REQ", folder=f, topic="r1", label="REQ-1", status="implemented")
    ids["r2"] = do(ada, "element.create", stereotype="REQ", folder=f, topic="r2", label="REQ-2", status="approved")
    ids["l1"] = do(ada, "link.create", type="verifies", source=ids["t1"], target=ids["r1"])
    ids["rule"] = rule(ada, **GATE)
    return ids


def refused(store, op, words="gate rule", **args):
    with pytest.raises(StoreError, match=words) as exc:
        do(store, op, **args)
    return str(exc.value)


def bypass(monkeypatch, store, op, **args):
    """A change made by a tool that skips the check (as with a modified copy of the tool)."""
    from specgraph import store as ST
    monkeypatch.setattr(ST.rules, "check_change", lambda *a, **k: [])
    try:
        return do(store, op, **args)
    finally:
        monkeypatch.undo()


def test_trc08_a_status_change_is_refused_and_a_link_first_fixes_it(ada, gated):
    # specgraph: REQ-TRC-08
    msg = refused(ada, "element.update", id=gated["r2"], status="implemented")
    assert "REQ-2" in msg and "An implemented requirement is verified" in msg and "add the covering link first" in msg
    do(ada, "link.create", type="verifies", source=gated["t2"], target=gated["r2"])
    do(ada, "element.update", id=gated["r2"], status="implemented")


def test_trc08_deleting_the_only_link_is_refused_and_a_new_link_first_fixes_it(ada, gated):
    # specgraph: REQ-TRC-08
    refused(ada, "link.delete", id=gated["l1"])
    do(ada, "link.create", type="verifies", source=gated["t2"], target=gated["r1"])
    do(ada, "link.delete", id=gated["l1"])


def test_trc08_a_field_change_is_refused_and_a_link_first_fixes_it(ada, gated):
    # specgraph: REQ-TRC-08
    do(ada, "config.put", kind="coverageRules", key=gated["rule"], value={"fields": {"verification": ["Test", None]}})
    r3 = do(ada, "element.create", stereotype="REQ", folder=gated["f"], topic="r3", label="REQ-3", status="implemented",
            fields={"verification": "Inspection"})                    # outside the rule's filter
    refused(ada, "element.update", id=r3, fields={"verification": "Test"})
    do(ada, "link.create", type="verifies", source=gated["t1"], target=r3)
    do(ada, "element.update", id=r3, fields={"verification": "Test"})


def test_trc08_a_type_change_is_refused_and_a_link_first_fixes_it(ada, gated):
    # specgraph: REQ-TRC-08
    c = do(ada, "element.create", stereotype="CONSTRAINT", folder=gated["f"], topic="c", label="CON-1", status="implemented")
    refused(ada, "element.update", id=c, stereotype="REQ")
    do(ada, "link.create", type="verifies", source=gated["t1"], target=c)
    do(ada, "element.update", id=c, stereotype="REQ")


def test_trc08_deleting_the_only_test_is_refused_and_another_test_first_fixes_it(ada, gated):
    # specgraph: REQ-TRC-08
    refused(ada, "element.delete", id=gated["t1"])
    do(ada, "link.create", type="verifies", source=gated["t2"], target=gated["r1"])
    do(ada, "element.delete", id=gated["t1"])
    do(ada, "element.delete", id=gated["r1"])                          # deleting the covered element itself is fine


def test_trc08_a_batch_is_checked_at_its_end(ada, gated):
    # specgraph: REQ-TRC-08
    ada.apply([{"op": "link.delete", "args": {"id": gated["l1"]}},
               {"op": "link.create", "args": {"type": "verifies", "source": gated["t2"], "target": gated["r1"]}}])
    assert not V.coverage_violations(ada.load())


def test_trc08_a_change_unrelated_to_an_existing_violation_is_allowed(ada, gated, monkeypatch):
    # specgraph: REQ-TRC-08
    bypass(monkeypatch, ada, "link.delete", id=gated["l1"])           # r1 breaks the gate now
    assert len(V.coverage_violations(ada.load())) == 1
    do(ada, "element.update", id=gated["r2"], topic="r2, reworded")    # unrelated
    do(ada, "folder.create", name="Other")
    do(ada, "link.create", type="verifies", source=gated["t2"], target=gated["r1"])   # the fix
    assert not V.coverage_violations(ada.load())


def test_trc08_turning_a_gate_on_with_violators_is_refused_and_lists_them(ada, gated):
    # specgraph: REQ-TRC-08
    report = rule(ada, **dict(GATE, level="report", statuses=["approved"], description="Approved and verified"))
    for i in range(12):
        do(ada, "element.create", stereotype="REQ", folder=gated["f"], topic="a%d" % i, label="REQ-A%02d" % i,
           status="approved")
    msg = refused(ada, "config.put", kind="coverageRules", key=report, value={"level": "gate"})
    assert "Approved and verified" in msg and "REQ-2" in msg and "+3 more" in msg   # 13 violators, 10 named
    assert "keep it at level report" in msg
    msg = refused(ada, "config.put", kind="coverageRules", key=gated["rule"],       # stricter: one more status
                  value={"statuses": ["implemented", "approved"]})
    assert "REQ-2" in msg
    msg = refused(ada, "config.put", kind="coverageRules", value=dict(GATE, statuses=["approved"],
                                                                       description="New gate"))
    assert "New gate" in msg


def test_trc08_relaxing_a_gate_is_allowed(ada, gated):
    # specgraph: REQ-TRC-08
    do(ada, "config.put", kind="coverageRules", key=gated["rule"], value={"statuses": ["implemented", "deprecated"]})
    do(ada, "config.put", kind="coverageRules", key=gated["rule"], value={"level": "report"})
    do(ada, "config.put", kind="coverageRules", key=gated["rule"], value={"level": "gate"})   # still nobody breaks it
    do(ada, "config.delete", kind="coverageRules", key=gated["rule"])


def test_trc08_only_an_administrator_creates_changes_or_deletes_a_gate(ada, bob, gated):
    # specgraph: REQ-TRC-08
    words = "only an administrator"
    refused(bob, "config.put", words, kind="coverageRules", key=gated["rule"], value={"level": "report"})
    refused(bob, "config.put", words, kind="coverageRules", key=gated["rule"], value={"description": "Reworded"})
    refused(bob, "config.delete", words, kind="coverageRules", key=gated["rule"])
    refused(bob, "config.put", words, kind="coverageRules", value=dict(GATE, statuses=["deprecated"]))
    report = rule(bob, **dict(GATE, level="report", statuses=["deprecated"]))           # a report rule: anyone
    do(bob, "config.put", kind="coverageRules", key=report, value={"description": "Bob's rule"})
    refused(bob, "config.put", words, kind="coverageRules", key=report, value={"level": "gate"})
    do(ada, "config.put", kind="coverageRules", key=report, value={"level": "gate"})
    refused(bob, "element.update", id=gated["r2"], status="implemented")               # the gate binds everyone


def test_trc08_a_code_rule_never_stops_a_change_to_the_model(ada, gated):
    # specgraph: REQ-TRC-08
    code_rule(ada, cover="test", level="gate", statuses=("approved",))
    do(ada, "element.create", stereotype="REQ", folder=gated["f"], topic="new", status="approved")


def test_trc08_validate_and_the_index_mark_gate_violations(ada, gated, monkeypatch):
    # specgraph: REQ-TRC-08
    rule(ada, **dict(GATE, level="report", statuses=["approved"], description="Approved and verified"))
    bypass(monkeypatch, ada, "link.delete", id=gated["l1"])
    found = {(p["message"].split(" ")[0], p.get("gate", False)) for p in V.validate(ada.load()) if p["code"] == "coverage"}
    assert found == {("REQ-1", True), ("REQ-2", False)}


# -- REQ-CHK-09: the hooks and the audit refuse a commit that adds a gate violation ----------------------------

def test_chk09_check_staged_and_audit_refuse_a_change_made_around_the_tool(ada, gated, repo, monkeypatch, capsys):
    # specgraph: REQ-CHK-09
    commit(repo, "gated")
    bypass(monkeypatch, ada, "link.delete", id=gated["l1"])
    git(repo, "add", "-A")
    assert main(["--file", ada.path, "check", "--staged"]) == 1
    assert "gate rule" in "".join(capsys.readouterr())
    commit(repo, "made with --no-verify")
    assert main(["--file", ada.path, "audit"]) == 1
    assert "gate rule" in "".join(capsys.readouterr())


def test_chk09_a_merge_that_creates_a_violation_is_refused(ada, gated):
    # specgraph: REQ-CHK-09
    do(ada, "link.create", type="verifies", source=gated["t2"], target=gated["r1"])
    base = ada.load()
    l2 = [k for k, l in base["links"].items() if l["source"] == gated["t2"]][0]
    ours, theirs = M.clone(base), M.clone(base)
    del ours["links"][gated["l1"]]                                     # each side keeps one test: both fine
    del theirs["links"][l2]
    assert R.check_change([base], ours, "ada") == [] and R.check_change([base], theirs, "ada") == []
    merged, conflicts = MG.merge3(base, ours, theirs)
    assert conflicts == [] and not merged["links"].get(gated["l1"]) and not merged["links"].get(l2)
    assert any("gate rule" in v and "REQ-1" in v for v in R.check_change([ours, theirs], merged, "ada"))


# -- security review of 0.9.0 --------------------------------------------------------------------------------

@pytest.mark.parametrize("bad", ["text", ["a"], 5, None, {"level": "gate", "cover": 3, "stereotype": ["x"], "statuses": "x"},
                                 {"level": "gate", "cover": "link", "stereotype": ["x"], "statuses": "x", "linkType": 1,
                                  "direction": "up", "other": [], "fields": "x", "description": 7}])
def test_sec_a_signed_model_with_a_malformed_rule_does_not_stop_the_checks(bad):
    # specgraph: REQ-TRC-08 REQ-CHK-03
    # `adopt` signs any content, so the audit may meet a rule or a configuration that the tool would never write. The
    # gate checks must then report or ignore it, never stop with an exception that hides the findings of later commits.
    base = {"users": {"bob": {"role": "user"}}, "config": {"coverageRules": {}, "stereotypes": {}, "statuses": {},
            "linkTypes": {}}, "elements": {}, "links": {}, "folders": {}, "diagrams": {}}
    odd = M.clone(base)
    odd["config"]["coverageRules"]["r"] = bad
    for olds, new in (([base], odd), ([odd], base), ([odd], odd), ([base, odd], odd)):
        assert isinstance(R.check_change(olds, new, "bob"), list)
    for cfg in ({"coverageRules": "x"}, {"coverageRules": None}, None, "x"):
        weird = dict(base, config=cfg)
        assert isinstance(R.check_change([base], weird, "bob"), list)
        assert isinstance(R.check_change([weird], base, "bob"), list)


def test_sec_refusals_never_send_control_characters_to_the_terminal(ada, gated, repo, monkeypatch, capsys):
    # specgraph: REQ-TRC-08 REQ-CHK-09
    # A refusal names labels and the rule's description, written by others; `apply`, `check` and `audit` print them.
    do(ada, "element.update", id=gated["r1"], label="REQ-\x1b[2J1")
    do(ada, "config.put", kind="coverageRules", key=gated["rule"],
       value=dict(GATE, description="Verified \x1b]0;owned\x07 rule"))
    commit(repo, "gated")
    assert main(["--file", ada.path, "apply", json.dumps([{"op": "link.delete", "args": {"id": gated["l1"]}}])]) == 2
    bypass(monkeypatch, ada, "link.delete", id=gated["l1"])
    git(repo, "add", "-A")
    assert main(["--file", ada.path, "check", "--staged"]) == 1
    commit(repo, "made with --no-verify")
    assert main(["--file", ada.path, "audit"]) == 1
    out = "".join(capsys.readouterr())
    assert "gate rule" in out and "\x1b" not in out and "\x07" not in out
