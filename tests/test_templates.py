"""Templates (ADR-048): the template format and its check, `template list` and `template show`."""
import copy
import json
import os

import pytest

from conftest import do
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
    (_set(["elements", "t1", "folder"], "f-ex"), "in part 'content' but its folder"),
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
                             "direction": "outgoing", "other": "QUESTION"}]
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
