"""ADR-045: defaults for verification (REQ-CFG-10), `init --minimal` (REQ-CFG-11), coverage rules filtered by field
values (REQ-TRC-06)."""
import json
import sqlite3

import pytest

from conftest import do, git
from specgraph import FORMAT_VERSION, index as I, merge as MG, model as M, stamp as S, validate as V
from specgraph.cli import main
from specgraph.defaults import default_config
from specgraph.store import Store, StoreError

SIX = {"proposed", "approved", "validated", "implemented", "rejected", "deprecated"}


# -- REQ-CFG-10: defaults ----

def test_cfg10_a_new_model_has_verifies_and_the_two_fields(ada):
    # specgraph: REQ-CFG-10
    cfg = ada.load()["config"]
    v = cfg["linkTypes"]["verifies"]
    assert v["traceable"] and v["sources"] == ["TEST-E2E", "TEST-INT"] and v["targets"] is None
    assert v["lineStyle"] == "dashed" and v["targetArrow"] == "open" and v["description"]
    f = cfg["stereotypes"]["REQ"]["fields"]["verification"]
    assert f["type"] == "enum" and f["options"] == ["Test", "Analysis", "Inspection", "Demonstration"]
    assert cfg["stereotypes"]["B-REQ"]["fields"]["successCriterion"]["type"] == "text"
    assert cfg["coverageRules"] == {} and not V.errors(ada.load())


def test_cfg10_an_existing_model_keeps_its_configuration(ada, keys):
    # specgraph: REQ-CFG-10
    m = ada.load()
    del m["config"]["linkTypes"]["verifies"]
    del m["config"]["stereotypes"]["REQ"]["fields"]["verification"]
    del m["config"]["stereotypes"]["B-REQ"]["fields"]["successCriterion"]
    S.make_stamp(m, "ada", keys["ada"], "0.6.0", [])                  # as the tool of 0.6.0 made it
    M.save(ada.path, m)
    do(ada, "folder.create", name="A change by the new version")
    cfg = ada.load()["config"]
    assert "verifies" not in cfg["linkTypes"] and "verification" not in cfg["stereotypes"]["REQ"]["fields"]
    assert "successCriterion" not in cfg["stereotypes"]["B-REQ"]["fields"]


def test_cfg10_a_requirement_says_how_it_is_verified(ada):
    # specgraph: REQ-CFG-10
    fid = do(ada, "folder.create", name="F")
    r = do(ada, "element.create", stereotype="REQ", topic="t", folder=fid, fields={"verification": "Inspection"})
    b = do(ada, "element.create", stereotype="B-REQ", topic="g", folder=fid, fields={"successCriterion": "Half the loans by phone"})
    t = do(ada, "element.create", stereotype="TEST-INT", topic="test", folder=fid)
    do(ada, "link.create", type="verifies", source=t, target=r)
    with pytest.raises(StoreError, match="verification"):
        do(ada, "element.update", id=r, fields={"verification": "Hope"})
    with pytest.raises(StoreError, match="not allowed|may not|cannot"):
        do(ada, "link.create", type="verifies", source=b, target=r)     # only tests verify
    assert ada.load()["elements"][b]["fields"]["successCriterion"] == "Half the loans by phone"


# -- REQ-CFG-11: init --minimal ----

def _start(tmp_path, monkeypatch, only_key, keys):
    only_key(keys["ada"])
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Ada Lovelace")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SPECGRAPH_FILE", raising=False)


def test_cfg11_init_minimal_gives_a_blank_start(tmp_path, keys, monkeypatch, only_key):
    # specgraph: REQ-CFG-11
    _start(tmp_path, monkeypatch, only_key, keys)
    assert main(["init", "--minimal"]) in (0, None)
    m = M.load(str(tmp_path / "specmodel.json"))
    cfg = m["config"]
    assert set(cfg["stereotypes"]) == {"ITEM", "NAMESPACE", "DOC"}
    assert set(cfg["linkTypes"]) == {"refines", "trace", "relates_to"}
    assert set(cfg["statuses"]) == SIX and cfg["statuses"] == default_config()["statuses"]
    assert cfg["coverageRules"] == {} and all(s["fields"] == {} for s in cfg["stereotypes"].values())
    assert cfg["linkTypes"]["refines"]["traceable"] and cfg["linkTypes"]["trace"]["traceable"]
    assert not cfg["linkTypes"]["relates_to"]["traceable"]
    assert all(e["description"] for k in ("stereotypes", "linkTypes") for e in cfg[k].values())
    assert m["users"]["Ada.Lovelace"]["role"] == "admin" and S.check_integrity(m) == [] and not V.validate(m)


def test_cfg11_init_minimal_with_a_user_name_and_then_editable(tmp_path, keys, monkeypatch, only_key):
    # specgraph: REQ-CFG-11
    _start(tmp_path, monkeypatch, only_key, keys)
    assert main(["init", "--minimal", "--user", "ann"]) in (0, None)
    s = Store(cwd=str(tmp_path), key=keys["ada"])
    assert s.load()["users"]["ann"]["role"] == "admin"
    fid = do(s, "folder.create", name="Notes")
    a = do(s, "element.create", stereotype="ITEM", topic="An idea", folder=fid)
    b = do(s, "element.create", stereotype="ITEM", topic="A detail of it", folder=fid)
    do(s, "link.create", type="refines", source=b, target=a)
    k = do(s, "config.put", kind="stereotypes", value={"label": "Person", "fill": "#ffffff", "border": "#000000"})
    assert k in s.load()["config"]["stereotypes"] and not V.validate(s.load())


def test_cfg11_plain_init_is_the_full_default(ada):
    # specgraph: REQ-CFG-11
    assert set(ada.load()["config"]["stereotypes"]) == set(default_config()["stereotypes"])


# -- REQ-TRC-06: coverage rules filtered by field values ----

RULE = {"description": "Tested where it says so", "stereotype": "REQ", "statuses": None,
        "linkType": "verifies", "direction": "incoming", "other": None}


@pytest.fixture
def reqs(ada):
    fid = do(ada, "folder.create", name="F")
    out = {"folder": fid}
    for name, how in (("t", "Test"), ("i", "Inspection"), ("n", None)):
        out[name] = do(ada, "element.create", stereotype="REQ", topic=name, folder=fid,
                       fields={"verification": how} if how else {})
    return out


def hits(store):
    return sorted(store.load()["elements"][e]["topic"] for _, e, _ in V.coverage_violations(store.load()))


def rule(store, **fields):
    return do(store, "config.put", kind="coverageRules", value=dict(RULE, fields=fields))


def test_trc06_a_filter_limits_the_rule_to_matching_values(ada, reqs):
    # specgraph: REQ-TRC-06
    rule(ada, verification=["Test"])
    assert hits(ada) == ["t"]


def test_trc06_null_stands_for_a_field_that_is_not_set(ada, reqs):
    # specgraph: REQ-TRC-06
    rule(ada, verification=["Test", None])
    assert hits(ada) == ["n", "t"]
    do(ada, "element.update", id=reqs["n"], fields={"verification": "Inspection"})
    assert hits(ada) == ["t"]


def test_trc06_without_a_filter_the_rule_applies_to_all_as_before(ada, reqs):
    # specgraph: REQ-TRC-06
    k = do(ada, "config.put", kind="coverageRules", value=dict(RULE))
    assert hits(ada) == ["i", "n", "t"]
    do(ada, "config.put", kind="coverageRules", key=k, value={"fields": {}})
    assert "fields" not in ada.load()["config"]["coverageRules"][k] and hits(ada) == ["i", "n", "t"]
    do(ada, "config.put", kind="coverageRules", key=k, value={"fields": {"verification": ["Inspection"]}})
    assert hits(ada) == ["i"]
    do(ada, "config.put", kind="coverageRules", key=k, value={"fields": None})
    assert "fields" not in ada.load()["config"]["coverageRules"][k] and hits(ada) == ["i", "n", "t"]


def test_trc06_several_fields_must_all_match_and_booleans_work(ada, reqs):
    # specgraph: REQ-TRC-06
    fields = dict(ada.load()["config"]["stereotypes"]["REQ"]["fields"], automated={"label": "Automated", "type": "boolean"})
    do(ada, "config.put", kind="stereotypes", key="REQ", value={"fields": fields})
    do(ada, "element.update", id=reqs["t"], fields={"automated": True})
    do(ada, "element.update", id=reqs["n"], fields={"automated": False})
    rule(ada, verification=["Test", None], automated=[True])
    assert hits(ada) == ["t"]
    rule(ada, automated=[False, None])
    assert hits(ada) == ["i", "n", "t"]                                 # t from the first rule


@pytest.mark.parametrize("fields, why", [
    ({"owner": ["ada"]}, "enum or boolean"),                           # a string field
    ({"colour": ["red"]}, "no field"),
    ({"verification": ["Maybe"]}, "not one of"),
    ({"verification": "Test"}, "list"),
    ({"verification": []}, "list"),
    ({"automated": ["yes"]}, "no field"),
    (["verification"], "object"),
])
def test_trc06_a_wrong_filter_is_refused(ada, fields, why):
    # specgraph: REQ-TRC-06
    with pytest.raises(StoreError, match=why):
        do(ada, "config.put", kind="coverageRules", value=dict(RULE, fields=fields))
    assert ada.load()["config"]["coverageRules"] == {}


def test_trc06_a_field_or_option_a_rule_uses_cannot_be_removed(ada, reqs):
    # specgraph: REQ-TRC-06
    rule(ada, verification=["Test"])
    fields = ada.load()["config"]["stereotypes"]["REQ"]["fields"]
    less = dict(fields, verification=dict(fields["verification"], options=["Analysis", "Inspection", "Demonstration"]))
    do(ada, "element.update", id=reqs["t"], fields={"verification": "Analysis"})   # no element holds Test any more
    with pytest.raises(StoreError, match="Tested where it says so"):
        do(ada, "config.put", kind="stereotypes", key="REQ", value={"fields": less})
    gone = {k: v for k, v in fields.items() if k != "verification"}
    for f in (reqs["i"], reqs["t"]):
        do(ada, "element.update", id=f, fields={"verification": None})
    with pytest.raises(StoreError, match="Tested where it says so"):
        do(ada, "config.put", kind="stereotypes", key="REQ", value={"fields": gone})
    unused = dict(fields, verification=dict(fields["verification"], options=["Test", "Analysis"]))
    do(ada, "config.put", kind="stereotypes", key="REQ", value={"fields": unused})      # an option nobody uses


def test_trc06_the_rule_cannot_move_to_a_type_without_its_fields(ada):
    # specgraph: REQ-TRC-06
    k = rule(ada, verification=["Test"])
    with pytest.raises(StoreError, match="no field"):
        do(ada, "config.put", kind="coverageRules", key=k, value={"stereotype": "ADR"})
    do(ada, "config.put", kind="coverageRules", key=k, value={"stereotype": "ADR", "fields": None})


def test_trc06_the_index_holds_the_filter_and_the_same_violations(ada, reqs):
    # specgraph: REQ-TRC-06
    k = rule(ada, verification=["Test", None])
    con = sqlite3.connect(I.build(ada.path)["path"])
    got = con.execute("SELECT fields FROM config_coverage_rules WHERE key=?", (k,)).fetchone()[0]
    assert json.loads(got) == {"verification": ["Test", None]}
    rows = sorted(con.execute("SELECT rule, element FROM coverage_violations").fetchall())
    con.close()
    assert rows == sorted((r, e) for r, e, _ in V.coverage_violations(ada.load()))
    assert len(rows) == 2


def test_trc06_older_tools_keep_the_filter(ada):
    # specgraph: REQ-TRC-06
    """No format change (ADR-045, 5): a key unknown to an older tool survives its config.put and the merge."""
    k = rule(ada, verification=["Test"])
    do(ada, "config.put", kind="coverageRules", key=k, value={"description": "Renamed"})
    assert ada.load()["config"]["coverageRules"][k]["fields"] == {"verification": ["Test"]}
    base = {"config": {"coverageRules": {k: dict(RULE)}}}
    ours = {"config": {"coverageRules": {k: dict(RULE, fields={"verification": ["Test"]})}}}
    theirs = {"config": {"coverageRules": {k: dict(RULE, description="Renamed by an old tool")}}}
    merged, conflicts = MG.merge3(base, ours, theirs)
    assert conflicts == [] and merged["config"]["coverageRules"][k] == dict(
        RULE, description="Renamed by an old tool", fields={"verification": ["Test"]})
    assert ada.load()["formatVersion"] == FORMAT_VERSION


# -- security review of 0.7.0 ----

BAD_FILTERS = [5, "verification", ["verification"], {"verification": 5}, {"verification": "Test"},
               {"verification": [["Test"]]}, {"verification": [{"a": 1}]}, {"priority": None}, {"verification": [1.5, True]}]


@pytest.mark.parametrize("bad", BAD_FILTERS)
def test_sec_a_damaged_filter_is_reported_and_stops_nothing(ada, bad):
    """Security review 0.7.0: a model made by hand or by a stranger may hold any value in `fields`; validate, coverage,
    the index and the other rules keep working, and the problem is reported."""
    fid = do(ada, "folder.create", name="F")
    do(ada, "element.create", stereotype="REQ", topic="t", folder=fid, fields={"verification": "Test"})
    do(ada, "config.put", kind="coverageRules", value=dict(RULE, description="Good rule"))
    m = ada.load()
    m["config"]["coverageRules"]["bad"] = dict(RULE, description="Bad rule", fields=bad)
    problems = V.validate(m)
    assert any(p["level"] == "error" and "fields" in p["message"] for p in problems)
    assert [r for r, _, _ in V.coverage_violations(m) if r != "bad"]                 # the good rule still reports
    M.save(ada.path, m)                                                              # outside the tool
    con = sqlite3.connect(I.build(ada.path)["path"])
    assert con.execute("SELECT count(*) FROM config_coverage_rules").fetchone()[0] == 2
    con.close()
