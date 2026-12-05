"""REQ-AIL-11/12/13, ADR-044: the editor shows the AI layer. The browser part is skipped without playwright or Chrome."""
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest

from conftest import do
from specgraph import ai as A, index as I, model as M
from specgraph.server import start
from specgraph.store import Store
from test_ai import ai_do, label, op, rows, world  # noqa: F401


@pytest.fixture
def api(ada):
    """A function that asks the server: (path, **params) -> answer."""
    httpd, url = start(ada, 18760, token="t")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def ask(path, **params):
        req = urllib.request.Request(url.split("#")[0] + path + ("?" + urllib.parse.urlencode(params) if params else ""))
        req.add_header("X-specgraph-Token", "t")
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode("utf-8"))
    yield ask
    httpd.shutdown()
    httpd.server_close()


def edit_ai(store, change):
    """Change the AI file outside the tool."""
    path = A.ai_path(store.path)
    with open(path, encoding="utf-8") as fh:
        ai = json.load(fh)
    change(ai)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(M.canonical(ai))


def test_ail13_without_an_ai_file(ada, api):
    # specgraph: REQ-AIL-13
    do(ada, "folder.create", name="X")
    assert api("api/state")["ai"] is None and api("api/head")["ai"] is None
    assert api("api/ai") == {"file": False}
    with pytest.raises(urllib.error.HTTPError) as e:
        api("api/search", concept="payments")
    assert e.value.code == 400


def test_ail11_the_mark_of_the_file_changes_with_it(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-11
    one = api("api/head")["ai"]
    assert one and api("api/state")["ai"] == one
    label(ada, world["r1"], world["auth"])
    assert api("api/head")["ai"] not in (None, one)
    os.remove(A.ai_path(ada.path))
    assert api("api/head")["ai"] is None


def test_ail11_labels_state_signer_and_model(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-11
    label(ada, world["r1"], world["auth"], model="Some Model 1")
    label(ada, world["r2"])                                                # nothing fits: labelled, with no concept
    got = api("api/ai")
    assert got["file"] is True and got["integrity"] == []
    assert got["elements"][world["r1"]] == {"labels": [world["auth"]], "stale": [], "by": "ada", "model": "Some Model 1"}
    assert got["elements"][world["r2"]]["labels"] == [] and got["elements"][world["r2"]]["stale"] == []
    assert world["r3"] not in got["elements"]
    c = next(c for c in got["concepts"] if c["key"] == world["auth"])
    assert c["label"] == "Authentication" and c["definition"].startswith("Who a user is") and c["count"] == 1
    st = A.AIStore(ada).status()
    assert got["totals"] == {"elements": 3, "labelled": st["labelled"], "stale": st["stale"],
                             "unlabelled": st["unlabelled"], "findings": 0}


def test_ail11_every_reason_for_stale_and_the_same_elements_as_todo(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-11
    def why(i):
        return api("api/ai")["elements"][world[i]]["stale"]

    def agree():
        got = api("api/ai")
        due = {i for i in (world["r1"], world["r2"], world["r3"]) if got["elements"].get(i, {"stale": 1})["stale"]}
        names = {ada.load()["elements"][i]["label"] for i in due}
        assert {e["label"] for e in A.AIStore(ada).todo()["elements"]} == names
    for r, k in (("r1", "auth"), ("r2", "pay"), ("r3", "rep")):
        label(ada, world[r], world[k])
    agree()
    do(ada, "element.update", id=world["r1"], topic="Users sign in with a badge")
    assert len(why("r1")) == 1 and "text" in why("r1")[0]
    ai_do(ada, op("ai.vocab.update", key=world["pay"], definition="Money of any kind."))
    assert len(why("r2")) == 1 and "Payments" in why("r2")[0] and "changed" in why("r2")[0]
    ai_do(ada, op("ai.vocab.retire", key=world["rep"]))
    assert len(why("r3")) == 1 and "Reporting" in why("r3")[0] and "retired" in why("r3")[0]
    agree()
    label(ada, world["r1"], world["auth"])
    assert why("r1") == []
    ai_do(ada, op("ai.rule.set", element=world["r1"], label=world["auth"], kind="never", reason="not this"),
          op("ai.rule.set", element=world["r1"], label=world["pay"], kind="always", reason="but this"))
    assert len(why("r1")) == 2 and all("rule" in w for w in why("r1"))
    agree()
    do(ada, "element.update", id=world["r3"], topic="Export as PDF")     # two reasons at once
    assert len(why("r3")) == 2


def test_ail11_rules_and_findings(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-11
    ai_do(ada, op("ai.rule.set", element=world["r1"], label=world["auth"], kind="always", reason="obvious"),
          op("ai.finding.add", kind="contradiction", elements=[world["r1"], world["r2"]], suggestion="Decide.", model="M",
             evidence=[{"element": world["r1"], "quote": "sign in with the city"},
                       {"element": world["r2"], "quote": "The kiosk takes coins"}]),
          op("ai.finding.add", kind="gap", elements=[world["r3"]], suggestion="Say which columns.",
             evidence=[{"element": world["r3"], "quote": "Export reports as CSV"}]))
    got = api("api/ai")
    r = got["rules"][0]
    assert (r["element"], r["label"], r["kind"], r["reason"], r["by"]) == \
        (world["r1"], world["auth"], "always", "obvious", "ada") and r["at"]
    f = next(f for f in got["findings"] if f["kind"] == "contradiction")
    assert set(f["elements"]) == {world["r1"], world["r2"]} and f["suggestion"] == "Decide." and f["model"] == "M"
    assert f["stale"] is False and {"element": world["r2"], "quote": "The kiosk takes coins"} in f["evidence"]
    assert got["totals"]["findings"] == 2
    do(ada, "element.update", id=world["r2"], topic="The kiosk takes cards")
    assert {f["kind"]: f["stale"] for f in api("api/ai")["findings"]} == {"contradiction": True, "gap": False}
    gap = next(f for f in got["findings"] if f["kind"] == "gap")
    ai_do(ada, op("ai.finding.dismiss", id=gap["id"], reason="known"))
    assert [f["kind"] for f in api("api/ai")["findings"]] == ["contradiction"]


def test_ail12_elements_of_a_concept_are_those_of_v_concepts(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-12
    sub = ai_do(ada, op("ai.vocab.add", label="Cash", definition="Coins and notes.", parent=world["pay"]))[0]
    sub2 = ai_do(ada, op("ai.vocab.add", label="Coupons", definition="Vouchers.", parent=world["pay"]))[0]
    label(ada, world["r1"], world["pay"], world["auth"])
    label(ada, world["r2"], sub2)
    label(ada, world["r3"], sub)
    do(ada, "element.update", id=world["r3"], topic="Export as PDF")
    db = I.build(ada.path)["path"]
    counts = {c["key"]: c["count"] for c in api("api/ai")["concepts"]}
    for key in (world["auth"], world["pay"], world["rep"], sub, sub2):
        want = {r[0]: bool(r[1]) for r in rows(db, "SELECT element, stale FROM v_concepts WHERE concept=?", key)}
        got = api("api/search", concept=key)
        assert {r["id"]: r["stale"] for r in got} == want and counts[key] == len(want)
        assert all(r["topic"] and "diagrams" in r and "folderPath" in r for r in got)
    assert {r["id"] for r in api("api/search", concept=world["pay"])} == {world["r1"], world["r2"], world["r3"]}
    tree = [(c["key"], c["depth"]) for c in api("api/ai")["concepts"]]
    at = tree.index((world["pay"], 0))
    assert tree[at + 1:at + 3] == [(sub, 1), (sub2, 1)]
    with pytest.raises(urllib.error.HTTPError) as e:
        api("api/search", concept="no-such")
    assert e.value.code == 400


def test_ail12_a_retired_concept_is_listed_apart(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-12
    label(ada, world["r1"], world["auth"])
    ai_do(ada, op("ai.vocab.merge", keys=[world["auth"]], into=world["pay"]))
    c = api("api/ai")["concepts"][-1]
    assert c["key"] == world["auth"] and c["retired"] is True and c["replacedBy"] == [world["pay"]] and c["count"] == 1
    assert [r["id"] for r in api("api/search", concept=world["auth"])] == [world["r1"]]


@pytest.mark.parametrize("text,word", [
    ("<<<<<<< ours\n{}\n=======\n", "JSON"), ("[]", "file"),
    ('{"format": "specgraph-ai", "formatVersion": 99}', "formatVersion"),
    ('{"format": "specgraph-ai", "formatVersion": 1}', ""), ('{"a":' * 100000, ""), ("utf-16", "")])
def test_ail13_an_unreadable_ai_file_is_a_message(ada, api, world, text, word):  # noqa: F811
    # specgraph: REQ-AIL-13
    with open(A.ai_path(ada.path), "w", encoding="utf-16" if text == "utf-16" else "utf-8") as fh:
        fh.write(text)
    got = api("api/ai")
    assert got["file"] is True and word in got["error"] and "git" in got["error"] and "concepts" not in got
    assert api("api/state")["model"]["elements"] and api("api/search", q="kiosk")
    with pytest.raises(urllib.error.HTTPError) as e:
        api("api/search", concept="payments")
    assert e.value.code == 400


@pytest.mark.parametrize("change", [
    lambda ai: ai.update(vocabulary=[]), lambda ai: ai.update(labels={"x": 1}), lambda ai: ai.update(rules={"x": None}),
    lambda ai: ai.update(findings={"x": {"elements": 5}}), lambda ai: ai["vocabulary"].update(x=5),
    lambda ai: ai["labels"].update(y={"labels": [{}], "elements": ["q"], "v": 1}),
    lambda ai: ai["vocabulary"].update(x={"label": 7, "definition": ["<b>"], "parent": ["p"]}),
    lambda ai: ai["vocabulary"].update(x={"label": 7, "definition": ["<b>"], "parent": 9}),
    lambda ai: [ai["vocabulary"].update(x={"label": "X", "definition": "d", "parent": "y", "changed": "z"}),
                ai["vocabulary"].update(y={"label": "Y", "definition": "d", "parent": "x", "replacedBy": 4})]])
def test_ail13_wrong_types_never_drop_the_request(ada, api, world, change):  # noqa: F811
    # specgraph: REQ-AIL-13
    edit_ai(ada, change)
    got = api("api/ai")
    assert got["file"] is True
    if "error" not in got:
        assert got["integrity"]                          # changed outside the tool
        for c in got["concepts"]:
            assert isinstance(c["label"], str) and isinstance(c["definition"], str) and isinstance(c["replacedBy"], list)


def test_ail13_a_hand_edited_file_is_shown_with_a_warning(ada, api, world):  # noqa: F811
    # specgraph: REQ-AIL-13
    edit_ai(ada, lambda ai: ai["vocabulary"][world["auth"]].update(definition="x" * 300000))
    got = api("api/ai")
    assert "does not match its stamp" in got["integrity"][0]
    assert max(len(c["definition"]) for c in got["concepts"]) < 3000
    assert got["totals"]["elements"] == 3


@pytest.mark.parametrize("view_only", [False, True])
def test_ail11_viewing_writes_nothing(ada, world, view_only):  # noqa: F811
    # specgraph: REQ-AIL-11
    label(ada, world["r1"], world["auth"])
    d = os.path.dirname(ada.path)

    def snap():
        names = sorted(os.listdir(d))
        return names, [open(os.path.join(d, f), "rb").read() for f in names if os.path.isfile(os.path.join(d, f))]
    before = snap()
    st = Store(path=ada.path) if view_only else ada
    st.view_only = view_only
    httpd, url = start(st, 18770, token="t")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        for p in ("api/state", "api/ai", "api/head", "api/search?concept=" + world["auth"]):
            req = urllib.request.Request(url.split("#")[0] + p)
            req.add_header("X-specgraph-Token", "t")
            with urllib.request.urlopen(req) as r:
                assert r.status == 200
        with pytest.raises(urllib.error.HTTPError) as e:      # no token, no answer
            urllib.request.urlopen(url.split("#")[0] + "api/ai")
        assert e.value.code == 401
    finally:
        httpd.shutdown()
        httpd.server_close()
    assert snap() == before


def test_sec_a_link_in_place_of_the_ai_file_is_not_followed(ada, api, world, monkeypatch):  # noqa: F811
    """Security review 0.6.0: the viewer may look at any folder; a link there could lead to any file or host."""
    real, path = os.lstat, A.ai_path(ada.path)

    class Link:
        st_mode, st_mtime_ns, st_size = 0o120777, 1, 1
    monkeypatch.setattr(A.os, "lstat", lambda p, **kw: Link if os.path.abspath(str(p)) == path else real(p, **kw))
    got = api("api/ai")
    assert "not an ordinary file" in got["error"] and "concepts" not in got and api("api/head")["ai"]
    with pytest.raises(urllib.error.HTTPError):
        api("api/search", concept=world["auth"])


def test_sec_many_rules_do_not_multiply_with_the_elements(ada, world):  # noqa: F811
    m = ada.load()
    el = m["elements"][world["r1"]]
    m["elements"] = {"e%d" % n: dict(el, topic="t%d" % n) for n in range(3000)}
    ai = A.AIStore(ada).load()
    ai["labels"] = {A.element_hash(e): {"v": 1, "labels": ["k0"], "elements": [i]} for i, e in m["elements"].items()}
    ai["rules"] = {"r%d" % n: {"element": "e1", "label": "k%d" % n, "kind": "always"} for n in range(5000)}
    ai["vocabulary"] = {"k%d" % n: {"label": "K", "definition": "d", "parent": "k%d" % (n + 1)} for n in range(5000)}
    t = time.perf_counter()
    got = A.element_entries(ai, m)
    A._concept_rows(ai["vocabulary"], [set(e["labels"]) for e, _ in got.values()])
    assert time.perf_counter() - t < 3 and len(got["e1"][1]) == 4999 and got["e2"][1] == []


# -- the browser ------------------------------------------------------------------------------------

try:
    import playwright.sync_api  # noqa: F401
    from test_ui import CHROME, page_for, sample, settle  # noqa: F401
    from test_ui_views import until
except ImportError:
    CHROME = None

    @pytest.fixture
    def sample():
        pytest.skip("no playwright")

    @pytest.fixture
    def page_for():
        pytest.skip("no playwright")
ui = pytest.mark.skipif(not CHROME, reason="no playwright or no Chrome/Chromium found")
STATE = "(document.querySelector('#aiState') || {}).textContent || ''"


@pytest.fixture
def labelled(sample):  # noqa: F811
    """The demo model with a vocabulary; two elements labelled, one of them stale; a rule and a finding."""
    els = sample.load()["elements"]
    a, b, c = [i for i in els if len(els[i]["topic"]) > 14][:3]
    pay = ai_do(sample, op("ai.vocab.add", label="Payments", definition="Money paid."))[0]
    cash, gate = ai_do(sample, op("ai.vocab.add", label="Cash", definition="Coins <b>and</b> notes.", parent=pay),
                       op("ai.vocab.add", label="Access", definition="Who may enter."))
    label(sample, a, cash, gate, model="Some Model 1")
    label(sample, b, pay)
    ai_do(sample, op("ai.rule.set", element=a, label=cash, kind="always", reason="It says so"),
          op("ai.finding.add", kind="contradiction", elements=[a, c], suggestion="Decide which.", model="Some Model 1",
             evidence=[{"element": i, "quote": els[i]["topic"][:40]} for i in (a, c)]))
    do(sample, "element.update", id=b, topic="Something else")
    return dict(store=sample, a=a, b=b, c=c, pay=pay, cash=cash, gate=gate)


@ui
def test_ail13_no_tab_without_the_file_and_it_comes_and_goes(sample, page_for):  # noqa: F811
    # specgraph: REQ-AIL-13
    pg, errors = page_for(sample)
    i = list(sample.load()["elements"])[0]
    pg.evaluate("(i) => select('element', i)", i)
    assert pg.locator(".ptabs").count() == 0
    ai_do(sample, op("ai.vocab.add", label="Payments", definition="Money paid."))
    pg.evaluate("poll()")
    until(pg, "document.querySelectorAll('.ptabs button').length === 2")
    pg.click("#tabAI")
    until(pg, "/not labelled/i.test(%s)" % STATE)
    os.remove(A.ai_path(sample.path))
    pg.evaluate("poll()")
    until(pg, "!document.querySelector('.ptabs')")
    assert pg.locator("#props textarea").count() > 0 and errors == []     # the properties again


@ui
def test_ail11_the_tab_of_an_element(labelled, page_for):  # noqa: F811
    # specgraph: REQ-AIL-11
    w = labelled
    pg, errors = page_for(w["store"])
    asked = []
    pg.on("request", lambda r: asked.append(r.url) if "/api/ai" in r.url else None)
    pg.evaluate("(i) => select('element', i)", w["a"])
    pg.wait_for_timeout(300)
    assert asked == [] and pg.locator("#tabProps.on").count() == 1          # nothing is read while the tab is closed
    pg.click("#tabAI")
    until(pg, "!!document.querySelector('#aiState')")
    text = pg.inner_text("#props")
    assert "up to date" in pg.inner_text("#aiState").lower() and "made by ai" in text.lower()
    for word in ("Cash", "Coins <b>and</b> notes.", "Payments", "Access", "Who may enter.", "ada", "Some Model 1",
                 "It says so", "contradiction", "Decide which."):
        assert word.lower() in text.lower(), word
    assert pg.locator("#props b", has_text="and").count() == 0               # text stays text
    assert pg.locator("#props textarea, #props input").count() == 0          # nothing to change
    # another element: stale with its reason; the tab stays; no second read
    pg.evaluate("(i) => select('element', i)", w["b"])
    assert "stale" in pg.inner_text("#aiState").lower() and "text" in pg.inner_text("#aiState").lower()
    pg.evaluate("(i) => select('element', i)", w["c"])
    assert "not labelled" in pg.inner_text("#aiState").lower() and "Decide which." in pg.inner_text("#props")
    pg.locator(".aifind .link").first.click()                                # the other element of the finding
    assert pg.evaluate("S.sel.id") == w["a"] and len(asked) == 1
    # folders, diagrams and links have no labels
    for kind in ("folder", "diagram", "link"):
        pg.evaluate("(k) => select(k, Object.keys(S.model[k + 's'])[0])", kind)
        assert "no labels" in pg.inner_text("#props").lower() and pg.locator("#aiTotals").count() == 1
    # nothing selected: totals and concepts
    pg.evaluate("select(null, null)")
    t, st = pg.inner_text("#props"), A.AIStore(w["store"]).status()
    assert pg.inner_text("#aiTotals").split()[0] == str(st["labelled"]) and "Access" in t and "Cash" in t
    # a change of the AI file or of the model is seen
    label(w["store"], w["c"], w["gate"])
    pg.evaluate("poll()")
    pg.evaluate("(i) => select('element', i)", w["c"])
    until(pg, "/up to date/i.test(%s)" % STATE)
    do(w["store"], "element.update", id=w["c"], topic="New words")
    pg.evaluate("poll()")
    until(pg, "/stale/i.test(%s)" % STATE)
    # kept after a reload of the page
    pg.reload()
    pg.wait_for_selector("#tree .row")
    until(pg, "!!document.querySelector('#tabAI.on')")
    assert errors == []


@ui
def test_ail11_typed_text_is_saved_when_the_tab_is_switched(labelled, page_for):  # noqa: F811
    # specgraph: REQ-AIL-11
    w = labelled
    pg, errors = page_for(w["store"])
    pg.evaluate("(i) => select('element', i)", w["a"])
    pg.locator("#props textarea").first.fill("Typed and not left")
    pg.click("#tabAI")
    settle(pg, 400)
    assert w["store"].load()["elements"][w["a"]]["topic"] == "Typed and not left"
    until(pg, "/stale/i.test(%s)" % STATE)
    pg.click("#tabProps")
    assert pg.locator("#props textarea").first.input_value() == "Typed and not left" and errors == []


@ui
def test_ail12_a_concept_is_a_search(labelled, page_for):  # noqa: F811
    # specgraph: REQ-AIL-12
    w = labelled
    pg, errors = page_for(w["store"])
    pg.fill("#q", "something")
    pg.press("#q", "Enter")
    until(pg, "!!S.panel")
    pg.evaluate("select(null, null)")
    pg.click("#tabAI")
    until(pg, "!!document.querySelector('#aiTotals')")
    pg.click('#props [data-concept="%s"]' % w["pay"])                        # Payments, with Cash below it
    until(pg, "S.panel && S.panel.concept === 'Payments'")
    assert pg.input_value("#q") == "" and "Payments" in pg.inner_text("#panel h3")
    assert sorted(pg.evaluate("[...S.panel.found]")) == sorted([w["a"], w["b"]])
    for g in range(pg.locator("#panel .grp").count()):
        if "▸" in pg.locator("#panel .grp").nth(g).inner_text():
            pg.locator("#panel .grp").nth(g).click()
    assert "stale" in pg.inner_text('#panel .res[data-id="%s"]' % w["b"]).lower()
    assert "stale" not in pg.inner_text('#panel .res[data-id="%s"]' % w["a"]).lower()
    # it fades like a search
    did = next(d for d, x in w["store"].load()["diagrams"].items() if set(x["nodes"]) - {w["a"], w["b"]})
    pg.evaluate("(d) => openDiagram(d)", did)
    assert pg.locator("#canvas [opacity]").count() > 0
    pg.click("#btnEndSearch")
    assert pg.evaluate("S.panel") is None
    # from the labels of an element; Esc in the search field ends it
    pg.evaluate("(i) => select('element', i)", w["a"])
    pg.locator('#props [data-concept="%s"]' % w["gate"]).first.click()
    until(pg, "S.panel && S.panel.concept === 'Access'")
    pg.press("#q", "Escape")
    assert pg.evaluate("S.panel") is None and errors == []


@ui
def test_ail13_a_bad_file_does_not_disturb_the_editor(labelled, page_for):  # noqa: F811
    # specgraph: REQ-AIL-13
    w = labelled
    edit_ai(w["store"], lambda ai: [ai["vocabulary"][w["gate"]].update(definition="x" * 300000),
                                    ai["findings"][next(iter(ai["findings"]))].update(suggestion="y" * 300000)])
    pg, errors = page_for(w["store"])
    pg.evaluate("(i) => select('element', i)", w["a"])
    pg.click("#tabAI")
    until(pg, "!!document.querySelector('#aiState')")
    assert "does not match its stamp" in pg.inner_text("#props .note")
    took = pg.evaluate("(() => { const t = performance.now(); renderProps(); $('props').offsetHeight; return performance.now() - t; })()")
    assert took < 1000 and pg.evaluate("$('props').scrollWidth <= $('props').clientWidth + 1")
    with open(A.ai_path(w["store"].path), "w", encoding="utf-8") as fh:
        fh.write("<<<<<<< ours\n")
    pg.evaluate("poll()")
    until(pg, "/JSON/.test(($('props').querySelector('.note') || {}).textContent || '')")
    pg.click("#tabProps")
    pg.locator("#props textarea").first.fill("Still works")
    pg.click("#tabAI")
    settle(pg, 400)
    assert w["store"].load()["elements"][w["a"]]["topic"] == "Still works" and errors == []


@ui
def test_sec_hostile_content_does_not_stop_the_tab(labelled, page_for):  # noqa: F811
    """Security review 0.6.0: numbers as labels, very many entries, very long keys, ids named like JavaScript's own
    properties."""
    w = labelled
    n, long = 20000, "z" * 1000000

    def change(ai):
        h = A.element_hash(w["store"].load()["elements"][w["a"]])
        ai["labels"][h]["labels"] = [7]
        h = A.element_hash(w["store"].load()["elements"][w["c"]])
        ai["labels"][h] = {"v": 1, "labels": [long] + ["k%d" % i for i in range(n)], "elements": [w["c"]], "by": "x", "model": "y"}
        ai["vocabulary"].update({"k%d" % i: {"label": "K%d" % i, "definition": "d"} for i in range(n)})
        ai["findings"].update({"f%d" % i: {"kind": "gap", "elements": [w["c"]], "hashes": ["x"], "evidence": [], "suggestion": "s"} for i in range(n)})
        ai["rules"].update({"r%d" % i: {"element": w["c"], "label": long if i == 0 else "k%d" % i, "kind": "never"} for i in range(n)})
    edit_ai(w["store"], change)
    pg, errors = page_for(w["store"])
    pg.evaluate("(i) => select('element', i)", w["a"])
    pg.click("#tabAI")
    until(pg, "!!document.querySelector('#aiState')")
    pg.locator("#props [data-concept='7']").click()                          # a number where a name should be
    pg.wait_for_timeout(300)
    took = pg.evaluate("(i) => { const t = performance.now(); select('element', i); $('props').offsetHeight; return performance.now() - t; }", w["c"])
    assert took < 1500 and "more" in pg.inner_text("#props")
    assert pg.evaluate("$('props').textContent.length") < 200000
    took = pg.evaluate("(() => { const t = performance.now(); select(null, null); $('props').offsetHeight; return performance.now() - t; })()")
    assert took < 1500 and "more" in pg.inner_text("#props")
    for name in ("constructor", "__proto__", "toString"):
        pg.evaluate("""([i, n]) => { Object.defineProperty(S.model.elements, n, { value: S.model.elements[i], enumerable: true, configurable: true });
            select('element', n); }""", [w["a"], name])
        assert "not labelled" in pg.inner_text("#aiState").lower()
    assert errors == []
