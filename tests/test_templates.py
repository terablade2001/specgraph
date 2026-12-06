"""Templates (ADR-048): the template format and its check, `template list` and `template show`."""
import copy
import json
import os

import pytest

from conftest import do
from specgraph import validate as V
from specgraph import defaults as D, templates as T
from specgraph.cli import main


def _stereo(label, prefix, statuses, fields=None):
    return {"label": label, "description": "", "fill": "#fef3c7", "border": "#92400e", "icon": "", "shape": "rect",
            "labelPrefix": prefix, "statuses": statuses, "fields": fields or {}, "retired": False}


def _status(label, color="#2563eb"):
    return {"label": label, "description": "", "color": color, "symbol": "", "order": 0, "retired": False}


def _link(label, sources=None, targets=None):
    return {"label": label, "description": "", "lineStyle": "solid", "color": "#374151", "sourceArrow": "none",
            "targetArrow": "open", "showLabel": True, "routing": "auto", "traceable": True, "sources": sources,
            "targets": targets, "retired": False}


def demo():
    """A small template that uses every part of the format."""
    proposed = copy.deepcopy(D.default_config()["statuses"]["proposed"])
    return {
        "format": "specgraph-template",
        "template": {"id": "demo", "name": "Demo", "description": "A question and its options.", "kind": "pattern",
                     "parts": {"schema": "Types, statuses and link types.", "rules": "One rule.",
                               "example": "A worked example.", "content": "Two terms."},
                     "howTo": "Use it for contested decisions."},
        "config": {
            "stereotypes": {"QUESTION": _stereo("Open question", "Q", ["open", "proposed"],
                                                {"owner": {"label": "Owner", "type": "string"}}),
                            "OPTION": _stereo("Option", "OPT", ["proposed"],
                                              {"risk": {"label": "Risk", "type": "enum", "options": ["low", "high"]}}),
                            "TERM": _stereo("Term", "TERM", None)},
            "statuses": {"open": _status("Open", "#d97706"), "proposed": proposed},
            "linkTypes": {"option_for": _link("option for", ["OPTION"], ["QUESTION"])},
            "coverageRules": {"demo-option-has-question": {
                "description": "Every option belongs to a question", "stereotype": "OPTION", "statuses": None,
                "cover": "link", "level": "report", "linkType": "option_for", "direction": "outgoing",
                "other": "QUESTION"}}},
        "folders": {"f-ex": {"name": "Demo example", "parent": None},
                    "f-terms": {"name": "Demo terms", "parent": None},
                    "f-sub": {"name": "Basics", "parent": "f-terms"}},
        "elements": {"q1": {"stereotype": "QUESTION", "topic": "Which way?", "notes": "", "status": "open",
                            "folder": "f-ex", "fields": {"owner": "a team"}},
                     "o1": {"stereotype": "OPTION", "topic": "This way", "notes": "", "status": "proposed",
                            "folder": "f-ex", "fields": {"risk": "low"}},
                     "t1": {"stereotype": "TERM", "topic": "Trade-off", "notes": "Gaining one quality at the cost of "
                            "another.", "status": "proposed", "folder": "f-sub", "fields": {}},
                     "t2": {"stereotype": "TERM", "topic": "Spike", "notes": "A short experiment to learn.",
                            "status": "proposed", "folder": "f-sub", "fields": {}}},
        "links": {"l1": {"type": "option_for", "source": "o1", "target": "q1", "label": ""}},
        "diagrams": {"d1": {"name": "Demo", "folder": "f-ex", "links": {},
                            "nodes": {"q1": {"x": 20, "y": 20, "w": 200, "h": 80},
                                      "o1": {"x": 20, "y": 160, "w": 200, "h": 80}}}},
        "partOf": {"f-ex": "example", "q1": "example", "o1": "example", "l1": "example", "d1": "example"},
    }


def put(path, obj):
    with open(str(path), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj, indent=1))
    return str(path)


# -- REQ-TPL-01: the template format, checked in full before use --------------------------------------------

def test_tpl01_a_valid_template_is_read_and_its_parts_counted(tmp_path):
    # specgraph: REQ-TPL-01
    t = T.load(put(tmp_path / "demo.template.json", demo()))
    assert t["template"]["id"] == "demo"
    parts = T.parts(t)
    assert parts["schema"]["config"] == 6 and parts["rules"]["config"] == 1
    assert parts["example"] == dict(parts["example"], folders=1, elements=2, links=1, diagrams=1)
    assert parts["content"] == dict(parts["content"], folders=2, elements=2, links=0, diagrams=0)


def _bad(change):
    t = demo()
    change(t)
    return t


def _set(path, value):
    def change(t):
        *head, last = path
        cur = t
        for k in head:
            cur = cur[k]
        if value is DEL:
            del cur[last]
        else:
            cur[last] = value
    return change


DEL = object()
BAD = [
    (_set(["format"], "specgraph-model"), "format must be 'specgraph-template'"),
    (_set(["template", "id"], "Demo Template"), "template id"),
    (_set(["template", "name"], ""), "name"),
    (_set(["template", "kind"], "preset"), "kind"),
    (_set(["template", "howTo"], 5), "howTo"),
    (_set(["users"], {}), "'users' is not allowed in a template"),
    (_set(["stamp"], {}), "'stamp' is not allowed in a template"),
    (_set(["extra"], 1), "unknown key 'extra'"),
    (_set(["elements", "q1", "label"], "Q-1"), "'label' is not allowed"),
    (_set(["elements", "q1", "modified"], {"at": "x", "by": "y"}), "'modified' is not allowed"),
    (_set(["folders", "f-ex", "lock"], {"owner": "ada"}), "'lock' is not allowed"),
    (_set(["elements", "bad id!"], {"stereotype": "TERM", "topic": "x", "status": "proposed", "folder": "f-sub"}),
     "local id 'bad id!'"),
    (_set(["links", "q1"], {"type": "option_for", "source": "o1", "target": "q1"}), "local id 'q1' is used twice"),
    (_set(["elements", "q1", "stereotype"], "ADR"), "unknown stereotype 'ADR'"),
    (_set(["elements", "o1", "status"], "open"), "does not allow"),
    (_set(["elements", "o1", "fields"], {"risk": "medium"}), "risk"),
    (_set(["links", "l1", "target"], "nowhere"), "missing element"),
    (_set(["links", "l1", "source"], "q1"), "may not connect"),
    (_set(["folders", "f-sub", "parent"], "nowhere"), "missing parent"),
    (_set(["diagrams", "d1", "nodes", "t1"], {"x": 1, "y": 1, "w": 1, "h": 1}), "in part 'example' but its element"),
    (_set(["partOf", "ghost"], "example"), "partOf names 'ghost'"),
    (_set(["partOf", "q1"], "extras"), "part 'extras' is not declared"),
    (_set(["template", "parts", "spare"], "Nothing"), "part 'spare' holds nothing"),
    (_set(["config", "coverageRules", "demo-option-has-question", "level"], "gate"), "never a gate"),
    (_set(["config", "coverageRules", "demo-option-has-question", "cover"], "test"), "covered by a link"),
    (_set(["config", "statuses", "open", "color"], "orange"), "color"),
    (_set(["config", "stereotypes", "bad key"], _stereo("x", "X", None)), "key 'bad key'"),
    (_set(["diagrams", "d1", "nodes", "t9"], {"x": 1, "y": 1, "w": 1, "h": 1}), "missing element"),
    (_set(["config", "stereotypes", "TERM"], DEL), "unknown stereotype 'TERM'"),
]


@pytest.mark.parametrize("change,words", BAD, ids=[w for _c, w in BAD])
def test_tpl01_wrong_content_is_refused_with_a_clear_message(tmp_path, change, words):
    # specgraph: REQ-TPL-01
    with pytest.raises(T.TemplateError) as exc:
        T.load(put(tmp_path / "t.template.json", _bad(change)))
    assert words in str(exc.value)


def test_tpl01_a_folder_may_hold_items_of_several_parts():
    # specgraph: REQ-TPL-01
    t = demo()
    t["elements"]["t1"]["folder"] = "f-ex"                   # a content term in the example folder
    t["diagrams"]["d1"]["folder"] = "f-sub"                  # an example diagram in a content folder
    t["folders"]["f-sub"]["parent"] = "f-ex"                 # a content folder under an example folder
    assert T.check(t) == []


@pytest.mark.parametrize("text,words", [("{not json", "not valid JSON"), ("[]", "must be an object"),
                                        ("", "not valid JSON")])
def test_tpl01_a_file_that_is_not_a_template_is_refused(tmp_path, text, words):
    # specgraph: REQ-TPL-01
    with pytest.raises(T.TemplateError, match=words):
        T.load(put(tmp_path / "t.template.json", text))


def test_tpl01_an_unknown_template_names_the_bundled_ones(tmp_path, monkeypatch):
    # specgraph: REQ-TPL-01
    monkeypatch.setattr(T, "BUNDLED_DIR", str(tmp_path))
    put(tmp_path / "demo.template.json", demo())
    with pytest.raises(T.TemplateError, match="no template 'nothing'.*demo"):
        T.load("nothing")
    assert T.load("demo")["template"]["id"] == "demo"


def test_tpl01_a_bundled_template_is_named_after_its_id(tmp_path, monkeypatch):
    # specgraph: REQ-TPL-01
    monkeypatch.setattr(T, "BUNDLED_DIR", str(tmp_path))
    put(tmp_path / "other.template.json", demo())
    with pytest.raises(T.TemplateError, match="file name"):
        T.load("other")


def test_tpl01_a_huge_file_is_refused_before_it_is_read(tmp_path, monkeypatch):
    # specgraph: REQ-TPL-01
    monkeypatch.setattr(T, "MAX_BYTES", 1000)
    with pytest.raises(T.TemplateError, match="larger than"):
        T.load(put(tmp_path / "t.template.json", demo()))


def test_tpl01_the_model_form_of_a_template_is_valid(tmp_path):
    # specgraph: REQ-TPL-01
    # The same form serves the check, the preview and the import: a model with the template's local ids.
    from specgraph import validate as V
    m = T.as_model(T.load(put(tmp_path / "demo.template.json", demo())))
    assert V.errors(m) == []
    assert set(m["elements"]) == {"q1", "o1", "t1", "t2"} and m["users"] == {}


# -- REQ-TPL-02: list and show ------------------------------------------------------------------------------

def test_tpl02_list_names_the_bundled_templates_and_a_broken_one(tmp_path, monkeypatch, capsys):
    # specgraph: REQ-TPL-02
    monkeypatch.setattr(T, "BUNDLED_DIR", str(tmp_path))
    put(tmp_path / "demo.template.json", demo())
    put(tmp_path / "broken.template.json", "{")
    put(tmp_path / "notes.md", "not a template")
    assert main(["template", "list"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert [t["id"] for t in out] == ["broken", "demo"]
    assert out[1] == {"id": "demo", "name": "Demo", "kind": "pattern", "description": "A question and its options.",
                      "parts": ["content", "example", "rules", "schema"]}
    assert "not valid JSON" in out[0]["error"]


def test_tpl02_the_bundled_templates_are_found_from_any_folder(tmp_path, monkeypatch):
    # specgraph: REQ-TPL-02
    monkeypatch.chdir(tmp_path)
    assert os.path.isabs(T.BUNDLED_DIR) and os.path.basename(T.BUNDLED_DIR) == "templates"
    assert isinstance(T.bundled(), list)


def test_tpl02_show_gives_header_parts_rules_and_clashes(ada, tmp_path, capsys):
    # specgraph: REQ-TPL-02
    t = demo()
    assert do(ada, "config.put", kind="statuses", value=_status("open", "#ff0000")) == "open"   # ours: other label, colour
    assert main(["--file", ada.path, "template", "show", put(tmp_path / "demo.template.json", t)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["template"]["id"] == "demo" and out["template"]["howTo"] == "Use it for contested decisions."
    assert out["parts"]["example"]["elements"] == 2 and out["parts"]["example"]["description"] == "A worked example."
    assert out["rules"] == [{"key": "demo-option-has-question", "description": "Every option belongs to a question",
                             "stereotype": "OPTION", "statuses": None, "linkType": "option_for",
                             "direction": "outgoing", "other": "QUESTION", "violationsAfterImport": 0}]
    cfg = out["config"]
    assert cfg["stereotypes"]["QUESTION"] == "new" and cfg["linkTypes"]["option_for"] == "new"
    assert cfg["statuses"]["proposed"] == "same"                       # copied from the defaults
    assert cfg["statuses"]["open"] == "differs: color, label"


def test_tpl02_show_without_a_model_shows_the_template_only(tmp_path, monkeypatch, capsys):
    # specgraph: REQ-TPL-02
    monkeypatch.chdir(tmp_path)
    assert main(["--file", str(tmp_path / "none.json"), "template", "show", put(tmp_path / "d.template.json", demo())]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["config"] is None and "no model" in out["note"]
    assert out["parts"]["content"]["elements"] == 2


def test_tpl02_show_refuses_a_wrong_template_with_its_problems(tmp_path, capsys):
    # specgraph: REQ-TPL-02
    t = demo()
    t["elements"]["q1"]["label"] = "Q-1"
    t["links"]["l1"]["target"] = "nowhere"
    assert main(["template", "show", put(tmp_path / "t.template.json", t)]) == 2
    err = capsys.readouterr().err
    assert "'label' is not allowed" in err and "missing element" in err


def test_tpl02_show_and_list_never_change_a_model(ada, tmp_path, capsys):
    # specgraph: REQ-TPL-02
    with open(ada.path, "rb") as fh:
        before = fh.read()
    assert main(["--file", ada.path, "template", "show", put(tmp_path / "d.template.json", demo())]) == 0
    with open(ada.path, "rb") as fh:
        assert fh.read() == before


# -- security ------------------------------------------------------------------------------------------------

def test_sec_template_text_reaches_the_terminal_as_plain_text(tmp_path, capsys):
    # specgraph: REQ-TPL-02
    t = demo()
    t["template"]["name"] = "Demo \x1b[2J\x1b]0;owned\x07"
    t["elements"]["q1"]["label"] = "Q-\x1b[31m"                         # an error message carries it too
    assert main(["template", "show", put(tmp_path / "t.template.json", t)]) == 2
    out = "".join(capsys.readouterr())
    assert "\x1b" not in out and "\x07" not in out
    del t["elements"]["q1"]["label"]
    assert main(["template", "show", put(tmp_path / "t.template.json", t)]) == 0
    out = "".join(capsys.readouterr())
    assert "\x1b" not in out and "\x07" not in out


def _paths(v, p=()):
    yield p
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _paths(x, p + (k,))
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _paths(x, p + (i,))


def test_sec_a_template_with_wrong_types_is_refused_not_crashed():
    # specgraph: REQ-TPL-01
    # A template file is untrusted input (ADR-048): any value of a wrong type, anywhere, gives problems, never an exception.
    base = demo()
    for path in [p for p in _paths(base) if p]:
        for bad in (None, 5, "x", [], ["a"], {}, {"a": 1}, True, [{"x": 1}]):
            t = copy.deepcopy(base)
            cur = t
            for k in path[:-1]:
                cur = cur[k]
            cur[path[-1]] = copy.deepcopy(bad)
            if not T.check(t):                                   # still a valid template: it can be shown
                T.parts(t)
                T.show(t, None)


# -- REQ-TPL-03: the import, one batch of existing operations and one signed change ---------------------------

def run(store, tmp_path, capsys, *args, t=None):
    """template import through the command line: (exit code, parsed output or the error text)."""
    capsys.readouterr()
    code = main(["--file", store.path, "template", "import", put(tmp_path / "demo.template.json", t or demo())]
                + list(args))
    out, err = capsys.readouterr()
    return code, (json.loads(out) if code in (0, None) else err)


def raw(store):
    with open(store.path, "rb") as fh:
        return fh.read()


def by_name(model, name, parent=None):
    return [fid for fid, f in model["folders"].items() if f["name"] == name and f["parent"] == parent]


@pytest.fixture
def ada_signs(ada, keys, only_key):
    only_key(keys["ada"])                                    # the command line signs with the one key in ssh-agent
    return ada


def test_tpl03_dry_run_prints_the_batch_and_changes_nothing(ada, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    before = raw(ada)
    code, out = run(ada, tmp_path, capsys, "--dry-run")                  # needs no key
    assert code in (0, None) and out["dryRun"] is True
    ops = out["operations"]
    assert {"op": "config.put", "args": {"kind": "stereotypes", "key": "TERM", "new": True,
                                         "value": demo()["config"]["stereotypes"]["TERM"]}} in ops
    assert [o["op"] for o in ops].count("element.create") == 2           # default parts: schema and content
    assert out["report"]["created"] == {"folders": 2, "elements": 2, "links": 0, "diagrams": 0}
    assert raw(ada) == before


def test_tpl03_an_import_is_one_signed_change_with_new_ids(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    ada = ada_signs
    head = ada.load()["stamp"]["id"]
    code, out = run(ada, tmp_path, capsys, "--parts", "schema,example,content")
    assert code in (0, None), out
    m = ada.load()
    assert m["stamp"]["op"] == "template.import demo" and m["stamp"]["prev"] == [head]
    root = out["report"]["folder"]
    assert by_name(m, "Demo") == [root]
    assert len(by_name(m, "Demo example", root)) == 1 and len(by_name(m, "Demo terms", root)) == 1
    ours = {eid: e for eid, e in m["elements"].items() if e["stereotype"] in ("QUESTION", "OPTION", "TERM")}
    assert sorted(e["topic"] for e in ours.values()) == ["Spike", "This way", "Trade-off", "Which way?"]
    assert all(e["label"] and e["modified"]["by"] == "ada" for e in ours.values())
    local = set(demo()["elements"]) | set(demo()["folders"]) | set(demo()["links"]) | set(demo()["diagrams"])
    refs = [e["folder"] for e in ours.values()] + [f["parent"] for f in m["folders"].values()]
    refs += [x for l in m["links"].values() for x in (l["source"], l["target"])]
    refs += [x for d in m["diagrams"].values() for x in [d["folder"]] + list(d["nodes"]) + list(d.get("links", {}))]
    assert not local & (set(refs) | set(m["elements"]) | set(m["folders"]) | set(m["links"]) | set(m["diagrams"]))
    (d,) = [d for d in m["diagrams"].values() if d["name"] == "Demo"]
    assert sorted(m["elements"][e]["topic"] for e in d["nodes"]) == ["This way", "Which way?"]
    assert [l["type"] for l in m["links"].values() if l["source"] in ours] == ["option_for"]
    assert [p for p in V.validate(m) if p["level"] == "error"] == []


def test_tpl03_a_second_import_gives_a_second_tree(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    assert run(ada_signs, tmp_path, capsys)[0] in (0, None)
    code, out = run(ada_signs, tmp_path, capsys)
    assert code in (0, None)
    m = ada_signs.load()
    assert len(by_name(m, "Demo")) == 2
    assert out["report"]["config"]["stereotypes"]["TERM"] == "reused"          # the second time it exists
    assert sum(1 for e in m["elements"].values() if e["stereotype"] == "TERM") == 4


def test_tpl03_into_a_folder_by_path(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    top = do(ada_signs, "folder.create", name="Learning")
    sub = do(ada_signs, "folder.create", name="Methods", parent=top)
    code, out = run(ada_signs, tmp_path, capsys, "--into", "Learning/Methods")
    assert code in (0, None), out
    m = ada_signs.load()
    assert len(by_name(m, "Demo terms", sub)) == 1 and by_name(m, "Demo") == []
    assert run(ada_signs, tmp_path, capsys, "--into", "Nowhere")[0] == 2


def test_tpl03_a_refused_import_writes_nothing(ada, bob, keys, only_key, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    fid = do(ada, "folder.create", name="Shared")
    do(bob, "folder.lock", id=fid)                         # bob works there: ada may not add to it
    only_key(keys["ada"])
    ada_signs = ada
    before = raw(ada_signs)
    code, err = run(ada_signs, tmp_path, capsys, "--into", fid)
    assert code == 2 and "lock" in err
    assert raw(ada_signs) == before
    code, err = run(ada_signs, tmp_path, capsys, "--parts", "schema,extras")
    assert code == 2 and "no part 'extras'" in err
    assert raw(ada_signs) == before


def test_tpl03_items_whose_type_is_not_imported_are_left_out_and_reported(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    code, out = run(ada_signs, tmp_path, capsys, "--parts", "content")
    assert code in (0, None), out
    assert sorted(out["report"]["leftOut"]) == ["element t1: its type TERM is not imported",
                                                "element t2: its type TERM is not imported"]
    assert out["report"]["created"]["elements"] == 0 and "config" not in out["report"] or not out["report"]["config"]


def test_tpl03_a_folder_is_created_when_anything_chosen_lies_in_it(ada, tmp_path, capsys):
    # specgraph: REQ-TPL-03
    t = demo()
    t["folders"]["f-diagrams"] = {"name": "Diagrams", "parent": None}     # in part content by default
    t["partOf"]["f-diagrams"] = "example"
    t["diagrams"]["d1"]["folder"] = "f-diagrams"                          # an example diagram
    t["elements"]["t2"]["folder"] = "f-diagrams"                          # and a content term
    names = lambda out: sorted(o["args"]["name"] for o in out["operations"] if o["op"] == "folder.create")
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema,content", t=t)
    assert code in (0, None), out
    assert names(out) == ["Basics", "Demo", "Demo terms", "Diagrams"]      # Diagrams holds a chosen term
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema,example", t=t)
    assert names(out) == ["Demo", "Demo example", "Diagrams"]             # its own part
    t["partOf"]["f-diagrams"] = "content"
    t["elements"]["t2"]["folder"] = "f-sub"
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema,example", t=t)
    assert names(out) == ["Demo", "Demo example", "Diagrams"]             # needed by the example diagram
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema", t=t)
    assert names(out) == ["Demo"]                                         # nothing chosen lies in it
    t["folders"]["f-sub"]["parent"] = "f-diagrams"
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema,example", t=t)
    assert names(out) == ["Demo", "Demo example", "Diagrams"]             # Basics holds nothing chosen
    code, out = run(ada, tmp_path, capsys, "--dry-run", "--parts", "schema,content", t=t)
    assert names(out) == ["Basics", "Demo", "Demo terms", "Diagrams"]     # the parent of a chosen folder


def test_tpl03_config_put_creates_a_new_entry_under_a_given_key(ada):
    # specgraph: REQ-TPL-03
    assert do(ada, "config.put", kind="statuses", key="todo", value=_status("To do"), new=True) == "todo"
    assert ada.load()["config"]["statuses"]["todo"]["label"] == "To do"
    for key, words in (("todo", "exists already"), ("1bad", "a new key"), (None, "a new key")):
        with pytest.raises(Exception) as exc:
            do(ada, "config.put", kind="statuses", key=key, value=_status("Other"), new=True)
        assert words in str(exc.value)


# -- REQ-TPL-04: an existing key is reused, never overwritten; --map ------------------------------------------

def test_tpl04_an_existing_key_is_reused_and_its_differences_reported(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-04
    do(ada_signs, "config.put", kind="statuses", value=_status("open", "#ff0000"))
    code, out = run(ada_signs, tmp_path, capsys, "--parts", "schema,example,content")
    assert code in (0, None), out
    cfg = out["report"]["config"]
    assert cfg["statuses"] == {"open": "reused, differs: color, label", "proposed": "reused"}
    m = ada_signs.load()
    assert m["config"]["statuses"]["open"]["color"] == "#ff0000"                # never overwritten
    assert [e["status"] for e in m["elements"].values() if e["stereotype"] == "QUESTION"] == ["open"]


def test_tpl04_map_imports_a_key_under_another_name(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-04
    code, out = run(ada_signs, tmp_path, capsys, "--parts", "schema,example,content", "--map", "open=todo",
                    "--map", "stereotypes.QUESTION=DILEMMA")
    assert code in (0, None), out
    m = ada_signs.load()
    assert "open" not in m["config"]["statuses"] and m["config"]["statuses"]["todo"]["label"] == "Open"
    assert "QUESTION" not in m["config"]["stereotypes"] and m["config"]["stereotypes"]["DILEMMA"]["statuses"] == [
        "todo", "proposed"]
    assert m["config"]["linkTypes"]["option_for"]["targets"] == ["DILEMMA"]
    assert [e["status"] for e in m["elements"].values() if e["stereotype"] == "DILEMMA"] == ["todo"]


def test_tpl04_map_onto_an_existing_key(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-04
    code, out = run(ada_signs, tmp_path, capsys, "--parts", "schema,example,content", "--map", "open=approved")
    assert code in (0, None), out
    assert out["report"]["config"]["statuses"]["open (as approved)"].startswith("reused, differs")
    m = ada_signs.load()
    assert "open" not in m["config"]["statuses"] and m["config"]["stereotypes"]["QUESTION"]["statuses"] == [
        "approved", "proposed"]


@pytest.mark.parametrize("arg,words", [
    ("open", "write KEY=OTHER"), ("open=1bad", "not a valid key"), ("ghost=X", "no configuration entry 'ghost'"),
    ("links.open=X", "no links entry"), ("open=proposed", "would become 'proposed'"),
])
def test_tpl04_a_wrong_map_is_refused(ada, tmp_path, capsys, arg, words):
    # specgraph: REQ-TPL-04
    before = raw(ada)
    code, err = run(ada, tmp_path, capsys, "--dry-run", "--map", arg)
    assert code == 2 and words in err
    assert raw(ada) == before


# -- REQ-TPL-05: rules offered one by one, at level report ---------------------------------------------------

def _orphan_option():
    t = demo()
    del t["links"]["l1"], t["partOf"]["l1"]                           # the option belongs to no question
    return t


def test_tpl05_no_rule_is_imported_unless_chosen(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-05
    code, out = run(ada_signs, tmp_path, capsys, "--parts", "schema,rules,example,content")
    assert code in (0, None), out
    assert ada_signs.load()["config"]["coverageRules"] == {} and out["report"]["violations"] == []


def test_tpl05_a_chosen_rule_is_a_report_and_its_violations_are_shown(ada_signs, tmp_path, capsys):
    # specgraph: REQ-TPL-05
    args = ("--parts", "schema,example,content", "--rules", "demo-option-has-question")
    code, dry = run(ada_signs, tmp_path, capsys, "--dry-run", *args, t=_orphan_option())
    assert code in (0, None), dry
    assert dry["report"]["rulesOffered"] == {"demo-option-has-question": 1}
    assert len(dry["report"]["violations"]) == 1
    code, out = run(ada_signs, tmp_path, capsys, *args, t=_orphan_option())
    assert code in (0, None), out
    m = ada_signs.load()
    assert m["config"]["coverageRules"]["demo-option-has-question"]["level"] == "report"
    found = [v for v in V.coverage_violations(m) if v[0] == "demo-option-has-question"]
    assert len(found) == 1 and out["report"]["violations"] == [found[0][2]]


def test_tpl05_an_unknown_rule_is_refused(ada, tmp_path, capsys):
    # specgraph: REQ-TPL-05
    code, err = run(ada, tmp_path, capsys, "--dry-run", "--rules", "ghost")
    assert code == 2 and "no coverage rule 'ghost'" in err


# -- REQ-TPL-06: the preview, an unsigned temporary model opened read-only ------------------------------------

def test_tpl06_the_preview_model_holds_every_part_and_rule_and_no_user(tmp_path):
    # specgraph: REQ-TPL-06
    m = T.preview_model(demo())
    assert m["users"] == {} and "stamp" not in m
    assert sorted(m["config"]["stereotypes"]) == ["OPTION", "QUESTION", "TERM"]       # only what the template defines
    assert list(m["config"]["coverageRules"]) == ["demo-option-has-question"]
    assert sorted(e["topic"] for e in m["elements"].values()) == ["Spike", "This way", "Trade-off", "Which way?"]
    assert len(m["links"]) == 1 and len(m["diagrams"]) == 1
    assert [p for p in V.validate(m) if p["level"] == "error"] == []


def test_tpl06_preview_serves_a_temporary_file_read_only_and_removes_it(ada, tmp_path, monkeypatch, capsys):
    # specgraph: REQ-TPL-06
    from specgraph import server, store as St
    seen = {}

    def fake_serve(store, port, open_browser, undo, view_only):
        seen.update(path=store.path, port=port, browser=open_browser, view_only=view_only,
                    existed=os.path.isfile(store.path), model=store.load())
        with pytest.raises(St.StoreError):                     # nothing can be changed in it
            store.apply([{"op": "folder.create", "args": {"name": "x"}}])
        store.view_only = True                                 # as serve sets it
        st = store.state()
        seen.update(preview=st["preview"], integrity=st["integrity"],
                    plain=St.Store(store.path).state()["integrity"])

    monkeypatch.setattr(server, "serve", fake_serve)
    before = raw(ada)
    assert main(["--file", ada.path, "template", "preview", put(tmp_path / "demo.template.json", demo()),
                 "--port", "8790", "--no-browser"]) in (0, None)
    assert seen["view_only"] is True and seen["existed"] and seen["port"] == 8790 and seen["browser"] is False
    assert seen["preview"] == "template demo" and seen["integrity"] == []     # a note, not a broken stamp
    assert seen["plain"] != []                              # any other unsigned file still shows its missing stamp
    assert os.path.dirname(os.path.dirname(seen["path"])) != os.path.dirname(ada.path)   # not in the repository
    assert seen["model"]["folders"] and not os.path.exists(seen["path"])                 # removed when it stops
    assert not os.path.exists(os.path.dirname(seen["path"]))
    assert raw(ada) == before


def test_tpl06_preview_refuses_a_wrong_template(tmp_path, capsys):
    # specgraph: REQ-TPL-06
    t = demo()
    t["elements"]["q1"]["stereotype"] = "ADR"
    assert main(["template", "preview", put(tmp_path / "t.template.json", t), "--no-browser"]) == 2


# -- REQ-TPL-07: the bundled templates ---------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _targets():
    """The models every bundled template must import into: default, minimal, and one built like the example."""
    from specgraph import model as M
    with open(os.path.join(ROOT, "specmodel.example.json"), encoding="utf-8") as fh:
        example = M.parse(fh.read())
    return {"default": M.empty_model(), "minimal": M.empty_model(True), "example": example}


def test_tpl07_the_stored_templates_are_what_the_generator_builds():
    # specgraph: REQ-TPL-07
    import subprocess
    import sys
    p = subprocess.run([sys.executable, os.path.join(ROOT, "templates", "build_templates.py"), "--check"],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    assert T.bundled_ids(), "no bundled template found"


@pytest.mark.parametrize("tid", T.bundled_ids())
def test_tpl07_each_bundled_template_imports_alone_into_any_model(tid):
    # specgraph: REQ-TPL-07
    t = T.load(tid)
    every_rule = sorted(t["config"].get("coverageRules", {}))
    for name, model in _targets().items():
        for parts, rules in ((None, None), (sorted(t["template"]["parts"]), every_rule)):
            ops, report = T.build(t, model, parts, rules)
            after = T.simulate(model, ops)
            errors = [p["message"] for p in V.validate(after) if p["level"] == "error"]
            assert errors == [], (tid, name, errors)
            assert report["leftOut"] == [], (tid, name, report["leftOut"])
        if name == "default":                                # a key the defaults have is copied from them
            for kind, entries in T.clashes(t, model).items():
                for key, how in entries.items():
                    assert how in ("new", "same"), (tid, kind, key, how)


@pytest.mark.parametrize("tid", T.bundled_ids())
def test_tpl07_a_bundled_example_keeps_its_own_rules(tid):
    # specgraph: REQ-TPL-07
    t = T.load(tid)
    m = T.preview_model(t)
    assert V.coverage_violations(m) == []
    assert T.rule_counts(t, _targets()["default"], sorted(t["template"]["parts"])) == {
        k: 0 for k in t["config"].get("coverageRules", {})}


def test_tpl07_shared_definitions_are_identical_in_every_template():
    # specgraph: REQ-TPL-07
    seen = {}
    for tid in T.bundled_ids():
        t = T.load(tid)
        for kind, entries in t["config"].items():
            for key, value in entries.items():
                first = seen.setdefault((kind, key), (tid, value))
                assert first[1] == value, "%s.%s differs between %s and %s" % (kind, key, first[0], tid)


def test_tpl07_a_bundled_template_imports_by_its_id(ada_signs, capsys):
    # specgraph: REQ-TPL-07, REQ-TPL-08
    capsys.readouterr()
    assert main(["--file", ada_signs.path, "template", "import", "ibis", "--parts", "schema,example"]) in (0, None)
    out = json.loads(capsys.readouterr().out)
    assert out["report"]["created"]["elements"] == 15
    assert ada_signs.load()["stamp"]["op"] == "template.import ibis"


def test_tpl07_all_bundled_templates_together_in_either_order_give_one_configuration():
    # specgraph: REQ-TPL-07
    results = []
    for order in (sorted(T.bundled_ids()), sorted(T.bundled_ids(), reverse=True)):
        m = _targets()["default"]
        for tid in order:
            t = T.load(tid)
            m = T.simulate(m, T.build(t, m, sorted(t["template"]["parts"]), sorted(t["config"]["coverageRules"]))[0])
        assert [p["message"] for p in V.validate(m) if p["level"] == "error"] == []
        results.append(m["config"])
    assert results[0] == results[1]


# -- REQ-TPL-08: the IBIS template ---------------------------------------------------------------------------

def test_tpl08_ibis_example_argues_each_option_and_resolves_the_question():
    # specgraph: REQ-TPL-08
    m = T.preview_model(T.load("ibis"))
    els = m["elements"]
    of = lambda st: [eid for eid, e in els.items() if e["stereotype"] == st]
    links = [(l["type"], l["source"], l["target"]) for l in m["links"].values()]
    (q,) = of("QUESTION")
    (adr,) = of("ADR")
    assert els[q]["status"] == "decided" and ("resolves", adr, q) in links
    for o in of("OPTION"):
        assert ("responds_to", o, q) in links
        assert any(t == "supports" and d == o for t, _, d in links)          # every option is argued both ways
        assert any(t == "objects_to" and d == o for t, _, d in links)
        chosen = ("chooses", adr, o) in links
        assert els[o]["status"] == ("approved" if chosen else "rejected")
    for a in of("ARGUMENT"):                                                # each argument names the option it is about
        assert sum(1 for t, s, _ in links if s == a and t in ("supports", "objects_to")) == 1
    (d,) = m["diagrams"].values()
    assert set(d["nodes"]) == set(els)                                      # the diagram shows the whole example


def test_tpl07_a_term_in_several_glossaries_has_one_definition():
    # specgraph: REQ-TPL-07
    seen = {}
    for tid in T.bundled_ids():
        for e in T.load(tid)["elements"].values():
            if e["stereotype"] == "TERM":
                assert e["notes"].strip(), (tid, e["topic"])
                first = seen.setdefault(e["topic"].lower(), (tid, e["notes"]))
                assert first[1] == e["notes"], "%r is defined differently in %s and %s" % (e["topic"], first[0], tid)


def test_tpl07_the_sources_hold_only_items_the_generator_reads(tmp_path):
    # specgraph: REQ-TPL-07
    for name in os.listdir(os.path.join(ROOT, "templates", "src")):
        with open(os.path.join(ROOT, "templates", "src", name), encoding="utf-8") as fh:
            text = fh.read()
        assert "\t" not in text and "\r" not in text, name
        assert name[:-3] in T.bundled_ids(), name


# -- REQ-TPL-09 to REQ-TPL-12: the glossary templates --------------------------------------------------------

def _of(t, stereotype):
    return [e for e in t["elements"].values() if e["stereotype"] == stereotype]


def test_tpl09_sdk_glossary_and_open_design_questions():
    # specgraph: REQ-TPL-09
    t = T.load("sdk")
    assert len(_of(t, "TERM")) >= 100 and all(e["status"] == "proposed" for e in _of(t, "TERM"))
    questions = _of(t, "QUESTION")
    assert len(questions) >= 10 and all(e["status"] == "open" and e["topic"].endswith("?") for e in questions)
    parts = T.parts(t)
    assert parts["questions"]["elements"] == len(questions)                 # importable on their own
    sections = [f["name"] for f in t["folders"].values() if f["parent"] == "f-glossary"]
    assert len(sections) == 12 and "Hardware and backends" in sections


@pytest.mark.parametrize("tid,types,rules", [
    ("business", ["GOAL", "STAKEHOLDER", "CAPABILITY", "VALUE-PROP", "PROCESS", "KPI", "BUSINESS-RULE", "B-REQ"], 2),
    ("economics", ["COST", "BENEFIT", "BUDGET", "RESOURCE", "ASSUMPTION", "OPTION", "ADR"], 2),
    ("knowledge", ["CLAIM", "SOURCE", "VERIFICATION", "ASSUMPTION", "HYPOTHESIS", "LESSON", "ADR"], 2),
])
def test_tpl10_to_12_pattern_types_rules_and_glossary(tid, types, rules):
    # specgraph: REQ-TPL-10, REQ-TPL-11, REQ-TPL-12
    t = T.load(tid)
    assert set(types) <= set(t["config"]["stereotypes"]) and "TERM" in t["config"]["stereotypes"]
    assert len(t["config"]["coverageRules"]) == rules
    assert len(_of(t, "TERM")) >= 40
    m = T.preview_model(t)
    for key, r in m["config"]["coverageRules"].items():                    # each rule is about a type of the template
        assert r["stereotype"] in types and r["level"] == "report", key


# -- REQ-TPL-13: diagrams that show how the items of a template connect ---------------------------------------

def _overlap(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


@pytest.mark.parametrize("tid", T.bundled_ids())
def test_tpl13_every_bundled_template_gathers_its_diagrams_in_a_folder_diagrams(tid):
    # specgraph: REQ-TPL-13
    t = T.load(tid)
    folders = [lid for lid, f in t["folders"].items() if f["name"] == "Diagrams"]
    assert len(folders) == 1 and t["folders"][folders[0]]["parent"] is None, tid
    assert t["diagrams"] and all(d["folder"] == folders[0] for d in t["diagrams"].values()), tid
    for did, d in t["diagrams"].items():                              # readable: no box covers another
        boxes = list(d["nodes"].values())
        assert not any(_overlap(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:]), (tid, did)
    m = T.preview_model(t)                                            # the preview shows them all
    assert sorted(d["name"] for d in m["diagrams"].values()) == sorted(d["name"] for d in t["diagrams"].values())


@pytest.mark.parametrize("tid", ["sdk", "business", "economics", "knowledge"])
def test_tpl13_each_glossary_section_has_a_concept_map_of_all_its_terms(tid):
    # specgraph: REQ-TPL-13
    t = T.load(tid)
    sections = {}
    for lid, e in t["elements"].items():
        if e["stereotype"] == "TERM":
            sections.setdefault(e["folder"], set()).add(lid)
    maps = {d["name"]: d for d in t["diagrams"].values() if d["name"].startswith("Concept map: ")}
    assert len(maps) == len(sections), tid
    for folder, terms in sections.items():
        d = maps["Concept map: " + t["folders"][folder]["name"]]
        assert set(d["nodes"]) == terms, (tid, folder)
        links = [l for l in t["links"].values() if l["source"] in terms or l["target"] in terms]
        assert {e for l in links for e in (l["source"], l["target"])} == terms, (tid, folder)   # none left alone
        for l in links:                     # 'relates to' with the relation as its label, read from top to bottom
            assert l["type"] == "relates_to" and l["label"].strip(), (tid, l)
            assert d["nodes"][l["source"]]["y"] < d["nodes"][l["target"]]["y"], (tid, l)
        assert T.part_of(t, "diagrams", next(k for k, v in t["diagrams"].items() if v is d)) == "content"
    assert t["config"]["linkTypes"]["relates_to"] == D.default_config()["linkTypes"]["relates_to"]


@pytest.mark.parametrize("tid", ["ibis", "business", "economics", "knowledge"])
def test_tpl13_a_worked_example_uses_every_type_and_link_type_and_has_its_diagram(tid):
    # specgraph: REQ-TPL-13
    t = T.load(tid)
    example = {lid for lid, e in t["elements"].items() if T.part_of(t, "elements", lid) == "example"}
    types = {t["elements"][lid]["stereotype"] for lid in example}
    assert types == set(t["config"]["stereotypes"]) - {"TERM"}, tid
    used = {l["type"] for lid, l in t["links"].items() if T.part_of(t, "links", lid) == "example"}
    assert used == set(t["config"]["linkTypes"]) - {"relates_to"}, tid
    shown = [d for lid, d in t["diagrams"].items() if T.part_of(t, "diagrams", lid) == "example"]
    assert len(shown) == 1 and set(shown[0]["nodes"]) == example, tid


def test_tpl13_the_diagrams_folder_comes_with_whichever_part_brings_a_diagram():
    # specgraph: REQ-TPL-13
    t, model = T.load("business"), _targets()["default"]
    for parts, maps in ((["schema", "content"], 4), (["schema", "example"], 1), (["schema"], 0)):
        ops, _report = T.build(t, model, parts)
        folders = [o["args"]["name"] for o in ops if o["op"] == "folder.create"]
        assert folders.count("Diagrams") == (1 if maps else 0), parts
        assert [o["op"] for o in ops].count("diagram.create") == maps, parts


def test_sec_input_nested_too_deeply_is_refused_not_crashed(tmp_path, capsys):
    # specgraph: REQ-TPL-01
    # json.loads raises RecursionError, not ValueError, on deep nesting: a template, a model and operations (point 39)
    deep = "[" * 200000 + "]" * 200000
    assert main(["template", "show", put(tmp_path / "deep.template.json", deep)]) == 2
    assert main(["--file", put(tmp_path / "deep.json", deep), "validate"]) == 2
    assert main(["--file", put(tmp_path / "deep.json", deep), "apply", "[" * 5000 + "]" * 5000]) == 2
    t, cur = demo(), {}
    t["elements"]["q1"]["fields"]["owner"] = cur
    for _ in range(950):                                      # read, then too deep for what follows
        cur["a"] = {}
        cur = cur["a"]
    assert main(["template", "show", put(tmp_path / "mid.template.json", t)]) == 2
    err = capsys.readouterr().err
    assert "Traceback" not in err and "nested too deeply" in err and "not valid JSON" in err


def test_sec_a_bundled_id_is_not_replaced_by_a_file_of_that_name(tmp_path, monkeypatch, capsys):
    # specgraph: REQ-TPL-02
    t = demo()
    t["template"]["id"] = "ibis"
    put(tmp_path / "ibis", t)                                 # planted in the folder the command runs in
    monkeypatch.chdir(tmp_path)
    capsys.readouterr()
    assert main(["template", "show", "ibis"]) in (0, None)
    assert json.loads(capsys.readouterr().out)["template"]["name"] == T.load("ibis")["template"]["name"] != "Demo"
    assert main(["template", "show", "./ibis"]) in (0, None)          # the file, named by its path
    assert json.loads(capsys.readouterr().out)["template"]["name"] == "Demo"


def test_sec_a_model_with_wrong_types_is_validated_not_crashed(tmp_path, capsys):
    # specgraph: REQ-TPL-01
    # The fix of the template check is in validation, so a hand-made model seen with serve --read-only gains it too (point 41)
    from specgraph import model as M
    m = T.as_model(demo())
    for path, bad in ((("elements", "q1", "stereotype"), ["QUESTION"]), (("links", "l1", "type"), {"a": 1}),
                      (("folders", "f-sub", "parent"), ["f-terms"]), (("diagrams", "d1", "folder"), [])):
        broken = copy.deepcopy(m)
        broken[path[0]][path[1]][path[2]] = bad
        assert [p for p in V.validate(broken) if p["level"] == "error"]
        assert main(["--file", put(tmp_path / "m.json", M.dumps(broken) if hasattr(M, "dumps") else broken),
                     "validate"]) in (0, 1, 2)
    assert "Traceback" not in capsys.readouterr().err
