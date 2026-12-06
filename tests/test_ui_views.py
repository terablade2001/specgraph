"""Browser tests of the editor functions of 0.5.0: diagrams on diagrams, quick changes, read-only, full screen,
diagrams of an element, fading after a search. Skipped like test_ui.py when playwright or Chrome are missing."""
import time

import pytest

from conftest import do
from specgraph import validate as V

pytest.importorskip("playwright.sync_api")
from test_ui import CHROME, page_for, sample, settle  # noqa: E402,F401

pytestmark = pytest.mark.skipif(not CHROME, reason="no Chrome/Chromium found")


def diagrams(store):
    return {d["name"].split()[0]: i for i, d in store.load()["diagrams"].items()}


def until(pg, condition):
    """Wait for a condition of the page (wait_for_function needs eval, which the page's security policy forbids)."""
    for _ in range(100):
        if pg.evaluate(condition):
            return
        pg.wait_for_timeout(50)
    raise AssertionError(condition)


def test_dgm16_diagrams_on_diagrams(sample, page_for):  # noqa: F811
    # specgraph: REQ-DGM-16
    """REQ-DGM-16: a diagram dropped on a diagram becomes a box; a click selects it in the explorer, a double-click
    opens it; it moves, resizes and is removed together with elements, and is exported (ADR-041)."""
    dg = diagrams(sample)
    d1, d2 = dg["Numbering"], dg["Decisions"]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)

    def boxes():
        return sample.load()["diagrams"][d1].get("inner", {})

    def row(i):
        return pg.locator('#tree .row[data-kind=diagram][data-id="%s"]' % i)
    box = pg.locator('#canvas [data-kind=inner][data-id="%s"]' % d2)
    row(d2).drag_to(pg.locator("#canvasWrap"), target_position={"x": 160, "y": 540})
    settle(pg, 400)
    assert list(boxes()) == [d2] and box.count() == 1 and "Decisions" in box.text_content()
    row(d2).drag_to(pg.locator("#canvasWrap"), target_position={"x": 100, "y": 500})
    assert "Already on this diagram" in pg.inner_text("#toast")
    row(d1).drag_to(pg.locator("#canvasWrap"), target_position={"x": 100, "y": 500})
    assert "itself" in pg.inner_text("#toast")
    # a click selects the diagram in the explorer, also when its folder was closed
    pg.evaluate("setExpanded(null, false)")
    assert row(d2).count() == 0
    box.click(position={"x": 60, "y": 40})
    settle(pg, 500)
    assert row(d2).count() == 1 and "sel" in row(d2).get_attribute("class").split()
    assert pg.evaluate("S.active") == d1 and pg.evaluate("selNodes()") == [d2]
    # REQ-USE-17: the properties of the diagram list the diagrams that show it
    assert [x.get_attribute("data-diagram") for x in pg.query_selector_all("#shownOn .dg")] == [d1]
    # resize, then move together with an element
    start = boxes()[d2]
    handle = pg.locator('#canvas [data-kind=resize]').bounding_box()
    pg.mouse.move(handle["x"] + 5, handle["y"] + 5)
    pg.mouse.down()
    pg.mouse.move(handle["x"] + 85, handle["y"] + 45, steps=4)
    pg.mouse.up()
    settle(pg, 400)
    grown = boxes()[d2]
    assert (grown["w"] - start["w"], grown["h"] - start["h"]) == (80, 40)
    r1 = [i for i, e in sample.load()["elements"].items() if e["topic"] == "Every invoice gets a unique number"][0]
    pg.locator('#canvas [data-kind=node][data-id="%s"]' % r1).first.click(modifiers=["Control"], position={"x": 20, "y": 30})
    settle(pg, 500)
    assert pg.evaluate("selNodes()") == [d2, r1] and "2 items are selected" in pg.inner_text("#props .note")
    was = dict(sample.load()["diagrams"][d1]["nodes"][r1])
    b = box.bounding_box()
    pg.mouse.move(b["x"] + 60, b["y"] + 40)
    pg.mouse.down()
    pg.mouse.move(b["x"] + 100, b["y"] + 60, steps=4)
    pg.mouse.up()
    settle(pg, 400)
    now = sample.load()["diagrams"][d1]["nodes"][r1]
    assert (boxes()[d2]["x"] - grown["x"], boxes()[d2]["y"] - grown["y"]) == (now["x"] - was["x"], now["y"] - was["y"]) != (0, 0)
    # align, select all, the overview and the image know the box
    pg.keyboard.press("Control+Shift+Digit1")
    settle(pg, 400)
    nodes = sample.load()["diagrams"][d1]["nodes"]
    assert boxes()[d2]["x"] == nodes[r1]["x"]
    pg.locator("#canvas").click(position={"x": 5, "y": 5})
    pg.keyboard.press("Control+a")
    assert d2 in pg.evaluate("selNodes()")
    assert pg.locator('#mini [data-mini-node="%s"]' % d2).count() == 1
    with pg.expect_download() as dl:
        pg.evaluate("exportDiagram('svg')")
    assert "Decisions" in open(dl.value.path(), encoding="utf-8").read()
    pg.locator("#canvas").click(position={"x": 5, "y": 5})
    settle(pg, 500)
    # a double-click opens it; the block in its properties leads back to the box, centred
    box.dblclick(position={"x": 60, "y": 30})
    assert pg.evaluate("S.active") == d2
    settle(pg, 400)
    pg.dblclick("#shownOn .dg")
    assert pg.evaluate("S.active") == d1 and pg.evaluate("selNodes()") == [d2]
    bb, cb = box.bounding_box(), pg.locator("#canvas").bounding_box()
    assert abs(bb["x"] + bb["width"] / 2 - (cb["x"] + cb["width"] / 2)) < 15
    # remove from the diagram only; deleting the diagram says where it is shown
    settle(pg, 500)
    box.click(button="right", position={"x": 60, "y": 30})
    pg.click("#menu >> text=Remove from this diagram")
    settle(pg, 400)
    assert boxes() == {} and d2 in sample.load()["diagrams"] and box.count() == 0
    pg.evaluate("(d) => placeAtCenter(d)", d2)
    settle(pg, 400)
    pg.evaluate("(d) => deleteDiagram(d)", d2)
    assert "box on 1 diagram" in pg.inner_text(".modal")
    pg.click("#confirmYes")
    settle(pg, 400)
    assert d2 not in sample.load()["diagrams"] and boxes() == {}
    assert errors == [] and not V.errors(sample.load())


def slow(pg, ms=400):
    """Every change takes at least `ms`, as with a slow signature."""
    def handle(route):
        time.sleep(ms / 1000)
        route.continue_()
    pg.route("**/api/ops", handle)


def test_use14_quick_changes_are_all_saved(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-14
    """REQ-USE-14: changes made while the one before is still being saved are saved too, in order, without an error;
    what they did stays visible meanwhile, and a text being typed is not lost."""
    d1 = diagrams(sample)["Numbering"]
    sample.undo_steps = 20
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)

    def nodes():
        return sample.load()["diagrams"][d1]["nodes"]
    eids = [e for e in nodes() if not sample.load()["elements"][e]["notes"]][:4]
    slow(pg)
    pg.evaluate("window.toasts = []; const t0 = toast; toast = (m, e) => { toasts.push([m, !!e]); t0(m, e); };")
    pg.evaluate("""(ids) => { window.seen = [];
        ids.forEach((e, i) => { S.model.diagrams[S.active].nodes[e].x = 1000 + 300 * i; });
        Promise.all(ids.map((e, i) => op('diagram.layout', { diagram: S.active, element: e, x: 1000 + 300 * i, y: 7 }))).then(() => { window.over = true; });
        const watch = () => { seen.push(S.model.diagrams[S.active].nodes[ids[3]].x); if (!window.over) setTimeout(watch, 30); };
        watch(); }""", eids)
    until(pg, "window.over")
    settle(pg, 200)
    assert [nodes()[e]["x"] for e in eids] == [1000, 1300, 1600, 1900]
    assert set(pg.evaluate("seen")) == {1900}                                # it never jumped back
    assert not [t for t in pg.evaluate("toasts") if t[1]] and pg.evaluate("S.queue.length") == 0
    # undo right behind a change takes back that change
    pg.evaluate("(e) => { op('diagram.layout', { diagram: S.active, element: e, x: 5 }); undo(); }", eids[0])
    settle(pg, 900)
    assert nodes()[eids[0]]["x"] == 1000
    # a drag that goes on while an earlier change is answered ends where it was dropped
    pg.evaluate("fit()")
    b = pg.locator('#canvas [data-kind=node][data-id="%s"]' % eids[0]).first.bounding_box()
    before, k = nodes()[eids[0]], pg.evaluate("view(S.active).k")
    pg.evaluate("(e) => { op('element.update', { id: e, notes: 'x' }); }", eids[1])
    pg.mouse.move(b["x"] + 15, b["y"] + 20)
    pg.mouse.down()
    pg.mouse.move(b["x"] + 15, b["y"] + 80, steps=3)
    settle(pg, 700)
    pg.mouse.up()
    settle(pg, 600)
    assert abs(nodes()[eids[0]]["y"] - before["y"] - 60 / k) <= 11
    # a text typed while the change before it is saved
    pg.evaluate("(e) => select('element', e)", eids[2])
    pg.locator("#props textarea").first.fill("New topic")
    notes = pg.locator("#props textarea").nth(1)
    notes.click()
    pg.keyboard.type("typed while saving")
    settle(pg, 700)
    assert notes.input_value() == "typed while saving" and pg.evaluate("document.activeElement.tagName") == "TEXTAREA"
    pg.keyboard.type("!")
    pg.locator("#canvas").click(position={"x": 5, "y": 5})
    settle(pg, 700)
    el = sample.load()["elements"][eids[2]]
    assert (el["topic"], el["notes"]) == ("New topic", "typed while saving!")
    assert not [t for t in pg.evaluate("toasts") if t[1]] and errors == []


def test_use14_changes_on_an_old_view_are_refused_together(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-14
    """REQ-STO-07 with REQ-USE-14: when someone else changed the file, none of the waiting changes is applied unseen."""
    d1 = diagrams(sample)["Numbering"]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    e = list(sample.load()["diagrams"][d1]["nodes"])[1]
    do(sample, "element.update", id=e, notes="someone else")
    got = pg.evaluate("(e) => Promise.all(['a', 'b'].map((t) => op('element.update', { id: e, notes: t })))", e)
    assert got == [None, None] and sample.load()["elements"][e]["notes"] == "someone else"
    assert "2 changes" in pg.inner_text("#toast")
    assert pg.evaluate("(e) => op('element.update', { id: e, notes: 'c' })", e) is not None and errors == []


def test_use15_read_only(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-15
    """REQ-USE-15: with Read-only ticked nothing can be changed; looking around still works; it is kept for the browser."""
    d1 = diagrams(sample)["Numbering"]
    sample.undo_steps = 20
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    e = list(sample.load()["diagrams"][d1]["nodes"])[1]
    pg.evaluate("(e) => op('element.update', { id: e, notes: 'before' })", e)
    settle(pg, 300)
    before = open(sample.path, encoding="utf-8").read()
    pg.check("#roOn")
    node = pg.locator('#canvas [data-kind=node][data-id="%s"] > rect, #canvas [data-kind=node][data-id="%s"] > ellipse, '
                      '#canvas [data-kind=node][data-id="%s"] > polygon' % (e, e, e)).first
    b = node.bounding_box()
    pg.mouse.move(b["x"] + 30, b["y"] + 30)
    pg.mouse.down()
    pg.mouse.move(b["x"] + 130, b["y"] + 90, steps=4)
    pg.mouse.up()
    settle(pg, 400)
    assert node.bounding_box() == b and pg.evaluate("selNodes()") == [e]          # selected, not moved
    assert pg.locator("#canvas [data-kind=resize], #canvas [data-kind=connect]").count() == 0
    assert pg.locator("#props textarea").first.is_disabled() and pg.locator("#btnUndo").is_disabled()
    assert pg.evaluate("[...document.querySelectorAll('#props input, #props select, #props textarea')].every((f) => getComputedStyle(f).backgroundColor === 'rgb(229, 231, 235)')")
    pg.keyboard.press("Delete")
    pg.keyboard.press("Control+z")
    pg.evaluate("(e) => Promise.all([op('element.update', { id: e, notes: 'x' }), undo(), adopt(), deleteElement(e)])", e)
    pg.evaluate("(d) => { deleteDiagram(d); newFolder(null); newDiagram(null); }", d1)
    assert pg.locator("#overlay").is_hidden() and "Read-only is on" in pg.inner_text("#toast")
    assert not pg.evaluate("document.querySelector('#tree .row[data-id]').draggable")
    pg.click("#btnCheck")
    pg.wait_for_selector("#panel h3")
    pg.evaluate("configDialog('stereotypes')")
    assert pg.locator("#cfgSave").is_disabled()
    pg.evaluate("closeModal()")
    pg.reload()
    pg.wait_for_selector("#tree .row")
    assert pg.is_checked("#roOn") and open(sample.path, encoding="utf-8").read() == before
    pg.uncheck("#roOn")
    assert pg.evaluate("(e) => op('element.update', { id: e, notes: 'after' })", e) is not None
    assert sample.load()["elements"][e]["notes"] == "after" and errors == []


def test_use16_full_screen(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-16
    """REQ-USE-16: full screen leaves only the top bar and the diagram, and ends with the button or Esc."""
    d1 = diagrams(sample)["Numbering"]
    pg, errors = page_for(sample)
    pg.click("#btnFull")
    assert "Open a diagram first" in pg.inner_text("#toast") and not pg.evaluate("isFull()")
    pg.evaluate("(d) => openDiagram(d)", d1)
    pg.click("#btnCheck")
    pg.wait_for_selector("#panel h3")
    width = pg.locator("#canvas").bounding_box()["width"]
    parts = ["#tree", "#props", "#panel", "#tabs", "#dtools", "#splitL", "#splitR", "#splitB"]
    assert all(pg.locator(p).is_visible() for p in parts)
    pg.click("#btnFull")
    until(pg, "!!document.fullscreenElement")
    assert not any(pg.locator(p).is_visible() for p in parts) and pg.locator("#bar").is_visible()
    assert pg.locator("#canvas").bounding_box()["width"] > width + 400
    assert "Exit" in pg.inner_text("#btnFull")
    pg.click("#btnFull")
    until(pg, "!document.fullscreenElement")
    assert all(pg.locator(p).is_visible() for p in parts) and "Exit" not in pg.inner_text("#btnFull")
    pg.click("#btnFull")
    until(pg, "!!document.fullscreenElement")
    pg.evaluate("document.exitFullscreen()")                                # what Esc does
    until(pg, "!isFull()")
    assert pg.locator("#tree").is_visible() and errors == []


def test_use17_diagrams_of_an_element_in_its_properties(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-17
    """REQ-USE-17: the properties list the diagrams an element is on, as the same blocks as in search results."""
    m = sample.load()
    r1 = [i for i, e in m["elements"].items() if e["topic"] == "Every invoice gets a unique number"][0]
    pg, errors = page_for(sample)
    pg.evaluate("(e) => select('element', e)", r1)
    blocks = [x.get_attribute("data-diagram") for x in pg.query_selector_all("#shownOn .dg")]
    assert set(blocks) == {i for i, d in m["diagrams"].items() if r1 in d["nodes"]} and len(blocks) == 2
    pg.dblclick("#shownOn .dg >> text=Decisions")
    assert pg.evaluate("S.model.diagrams[S.active].name").startswith("Decisions") and pg.evaluate("selNodes()") == [r1]
    nowhere = do(sample, "element.create", stereotype="REQ", topic="Not drawn", folder=m["elements"][r1]["folder"])
    pg.evaluate("load()")
    settle(pg, 300)
    pg.evaluate("(e) => select('element', e)", nowhere)
    assert pg.inner_text("#shownOn") == "on no diagram" and errors == []


def test_src06_search_fades_the_others(sample, page_for):  # noqa: F811
    # specgraph: REQ-SRC-06
    """REQ-SRC-06: while search results are shown, what was not found is transparent on diagrams, by a percentage kept
    for the browser; an exported image is not."""
    m = sample.load()
    d1 = diagrams(sample)["Numbering"]
    r1 = [i for i, e in m["elements"].items() if e["topic"] == "Every invoice gets a unique number"][0]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)

    def opacity(i):
        return pg.locator('#canvas [data-kind=node][data-id="%s"]' % i).first.get_attribute("opacity")
    others = [e for e in m["diagrams"][d1]["nodes"] if e != r1]
    assert opacity(r1) is None and all(opacity(e) is None for e in others)
    pg.fill("#q", "Every invoice gets a unique")
    pg.press("#q", "Enter")
    pg.wait_for_selector("#fadeBy")
    assert opacity(r1) is None and all(abs(float(opacity(e)) - 0.2) < 1e-6 for e in others)
    assert all(x.get_attribute("opacity") for x in pg.query_selector_all("#canvas g[data-kind=link]"))
    pg.fill("#fadeBy", "50")
    pg.press("#fadeBy", "Tab")
    assert all(opacity(e) == "0.5" for e in others)
    with pg.expect_download() as dl:
        pg.evaluate("exportDiagram('svg')")
    assert "opacity" not in open(dl.value.path(), encoding="utf-8").read()
    pg.fill("#q", "nothing is called this")
    pg.press("#q", "Enter")
    pg.wait_for_selector("#panel >> text=Nothing found")
    assert opacity(others[0]) is None
    pg.fill("#q", "Every invoice gets a unique")
    pg.press("#q", "Enter")
    until(pg, "document.querySelector('#canvas [opacity]')")
    pg.click("#panel h3 .x")
    assert opacity(others[0]) is None
    pg.reload()
    pg.wait_for_selector("#tree .row")
    assert pg.evaluate("fadeBy()") == 50 and errors == []


def light(pg):
    return pg.evaluate("[$('light').hidden, $('light').className, $('light').textContent, $('light').title]")


def test_use19_viewer_in_the_browser(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-19
    """REQ-USE-19: the viewer says so, Read-only is ticked and cannot be unticked, whatever the browser remembers."""
    d1 = diagrams(sample)["Numbering"]
    sample.view_only = True
    before = open(sample.path, "rb").read()
    pg, errors = page_for(sample)
    pg.evaluate("localStorage.setItem('sgro', '0'); openDiagram('%s')" % d1)
    assert pg.is_checked("#roOn") and pg.locator("#roOn").is_disabled() and "viewing" in pg.inner_text("#bar .who")
    assert pg.inner_text("#banner") == "" and light(pg)[0] is True
    e = list(sample.load()["diagrams"][d1]["nodes"])[1]
    assert pg.evaluate("(e) => op('element.update', { id: e, notes: 'x' })", e) is None
    assert "viewing only" in pg.inner_text("#toast")
    pg.evaluate("(e) => { refused = () => false; return op('element.update', { id: e, notes: 'x' }); }", e)   # even past the page's own check
    settle(pg, 300)
    assert open(sample.path, "rb").read() == before and errors == []


def test_use20_save_light(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-20
    """REQ-USE-20: green when everything is in the file; red while a change is written, while a text is typed and when the
    tool does not answer; hidden in read-only mode; closing asks only when there is something to lose."""
    d1 = diagrams(sample)["Numbering"]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    e = list(sample.load()["diagrams"][d1]["nodes"])[1]
    ok = light(pg)
    assert ok[:3] == [False, "", "Saved"] and "specmodel.json" in ok[3] and "not committed" in ok[3]
    asks = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"
    assert pg.evaluate(asks) is False
    slow(pg, 600)
    got = pg.evaluate("""(e) => { op('element.update', { id: e, notes: '1' }); op('element.update', { id: e, notes: '2' });
        const ev = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(ev);
        return [$('light').className, $('light').title, ev.defaultPrevented]; }""", e)
    assert got[0] == "red" and "Wait" in got[1] and got[2] is True
    until(pg, "!S.sending")
    assert light(pg)[:3] == [False, "", "Saved"] and sample.load()["elements"][e]["notes"] == "2"
    # text typed in the properties
    pg.evaluate("(e) => select('element', e)", e)
    notes = pg.locator("#props textarea").nth(1)
    notes.click()
    settle(pg, 100)
    assert light(pg)[1] == ""
    pg.keyboard.type("more")
    until(pg, "$('light').className === 'red'")
    assert "Tab" in light(pg)[3] and pg.evaluate(asks) is True
    pg.keyboard.press("Tab")
    settle(pg, 900)
    until(pg, "$('light').className === ''")
    assert "more" in sample.load()["elements"][e]["notes"]
    # read-only, and a tool that does not answer
    pg.check("#roOn")
    assert light(pg)[0] is True
    pg.uncheck("#roOn")
    assert light(pg)[:2] == [False, ""]
    pg.route("**/api/head", lambda route: route.abort())
    until(pg, "$('light').className === 'red'")
    assert "does not answer" in light(pg)[3] and pg.evaluate(asks) is False and pg.locator("#toast").is_hidden()
    pg.unroute("**/api/head")
    until(pg, "$('light').className === ''")
    assert errors == []


def test_use21_shortcuts(sample, page_for):  # noqa: F811
    # specgraph: REQ-USE-21
    """REQ-USE-21: Ctrl+~ full screen, Ctrl+1 and Ctrl+2 the panes, also while typing; kept by the browser."""
    d1 = diagrams(sample)["Numbering"]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    seen = lambda: [pg.locator(x).is_visible() for x in ("#tree", "#props")]  # noqa: E731
    pg.keyboard.press("Control+Digit1")
    assert seen() == [False, True]
    pg.keyboard.press("Control+Digit2")
    assert seen() == [False, False] and pg.locator("#splitL").is_visible()
    pg.reload()
    pg.wait_for_selector("#bar #q")
    until(pg, "!!S.model")
    assert seen() == [False, False]
    pg.locator("#splitL").dblclick()                                       # the mouse brings a pane back too
    assert seen() == [True, False]
    pg.keyboard.press("Control+Digit2")
    assert seen() == [True, True]
    pg.evaluate("(d) => openDiagram(d)", d1)
    for key in ("Control+Backquote", "Control+Shift+Backquote"):
        pg.keyboard.press(key)
        until(pg, "!!document.fullscreenElement && isFull()")
        assert seen() == [False, False]
        for side, want in (("1", [True, False]), ("2", [True, True]), ("1", [False, True]), ("1", [True, True])):   # on demand
            pg.keyboard.press("Control+Digit" + side)
            assert seen() == want
        pg.locator("#tree .row[data-kind=diagram]").first.click()           # and they work there
        assert pg.evaluate("S.sel.kind") == "diagram" and pg.locator("#props h3").first.is_visible()
        settle(pg, 500)                                                    # the next click is not a double-click
        assert not pg.locator("#tabs").is_visible() and not pg.locator("#dtools").is_visible()
        pg.keyboard.press(key)
        until(pg, "!document.fullscreenElement && !isFull()")
        assert seen() == [True, True]
    # what was hidden outside stays hidden after full screen, whatever was shown in it
    pg.keyboard.press("Control+Digit1")
    pg.keyboard.press("Control+Backquote")
    until(pg, "isFull()")
    pg.keyboard.press("Control+Digit1")
    assert seen() == [True, False]
    pg.keyboard.press("Control+Backquote")
    until(pg, "!isFull()")
    assert seen() == [False, True]
    pg.keyboard.press("Control+Digit1")
    # while typing: the text is saved before its field is hidden
    e = list(sample.load()["diagrams"][d1]["nodes"])[1]
    pg.evaluate("(e) => select('element', e)", e)
    pg.locator("#props textarea").nth(1).fill("typed")
    pg.keyboard.press("Control+Digit2")
    settle(pg, 500)
    assert seen() == [True, False] and sample.load()["elements"][e]["notes"] == "typed"
    pg.keyboard.press("Control+Digit2")
    pg.locator("#props textarea").nth(1).fill("typed again")
    pg.keyboard.press("Control+Backquote")
    settle(pg, 500)
    assert sample.load()["elements"][e]["notes"] == "typed again" and pg.evaluate("isFull()")
    pg.keyboard.press("Control+Backquote")
    until(pg, "!isFull()")
    # the keys of Align are not taken away
    two = list(sample.load()["diagrams"][d1]["nodes"])[1:3]
    pg.evaluate("(ids) => { document.activeElement.blur(); selectNodes(ids); }", two)
    pg.keyboard.press("Control+Shift+Digit1")
    settle(pg, 500)
    n = sample.load()["diagrams"][d1]["nodes"]
    assert n[two[0]]["x"] == n[two[1]]["x"] and seen() == [True, True] and errors == []


def test_src07_ending_a_search(sample, page_for):  # noqa: F811
    # specgraph: REQ-SRC-07
    """REQ-SRC-07: the × next to Search, Esc in the field, the × of the results and an empty search all end it."""
    d1 = diagrams(sample)["Numbering"]
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    end = pg.locator("#btnEndSearch")

    def search():
        pg.fill("#q", "Every invoice gets a unique")
        pg.select_option("#qst", "REQ")
        pg.press("#q", "Enter")
        end.wait_for()
        assert pg.evaluate("document.activeElement.id") == "q"              # typing can go on
        assert pg.locator("#canvas [data-kind=node][opacity]").count() > 0
        pg.mouse.move(700, 500)                                            # not over the button
        q, x = pg.locator("#q").bounding_box(), end.bounding_box()
        assert 0 <= x["x"] - q["x"] - q["width"] < 20                       # right behind the search text, and red
        assert pg.evaluate("getComputedStyle($('btnEndSearch')).backgroundColor") == "rgb(220, 38, 38)"

    def ended():
        return end.count() == 0 and pg.locator("#panel").is_hidden() and pg.locator("#canvas [opacity]").count() == 0 \
            and pg.input_value("#q") == "" and pg.input_value("#qst") == ""
    assert ended()
    search()
    end.click()
    assert ended()
    search()
    pg.press("#q", "Escape")
    assert ended()
    search()
    pg.click("#panel h3 .x")
    assert ended()
    search()
    pg.select_option("#qst", "")
    pg.fill("#q", "")
    pg.press("#q", "Enter")
    assert ended()
    pg.press("#q", "Enter")                                                # an empty search lists nothing
    settle(pg, 200)
    assert ended()
    search()
    pg.click("#btnCheck")                                                  # another panel takes its place
    until(pg, "S.panel.kind === 'check'")
    assert end.count() == 0 and pg.locator("#canvas [opacity]").count() == 0 and errors == []


def test_src08_results_in_groups_and_sorted(sample, page_for):  # noqa: F811
    # specgraph: REQ-SRC-08
    """REQ-SRC-08: one folded group per type with its count; sorted by name, date or user, up or down; kept."""
    m = sample.load()
    folder = [i for i, f in m["folders"].items() if f["name"] == "Architecture"][0]
    new = [do(sample, "element.create", stereotype="REQ", topic="zz item %d" % i, label="Z-%d" % i, folder=folder) for i in (2, 10, 1)]
    pg, errors = page_for(sample)
    # dates and users as they would be after some work by several people
    pg.evaluate("""(ids) => { const M = (i, at, by) => { S.model.elements[ids[i]].modified = { at, by }; };
        M(0, '2026-01-02T00:00:00Z', 'bob'); M(1, '2026-01-03T00:00:00Z', 'ada'); M(2, '2026-01-01T00:00:00Z', 'Cid'); }""", new)
    pg.evaluate("doSearch({ q: 'numb' })")
    pg.wait_for_selector("#panel .grp")
    groups = {g.get_attribute("data-type"): g.inner_text() for g in pg.query_selector_all("#panel .grp")}
    want = {}
    for r in pg.evaluate("S.panel.data"):
        t = r.get("stereotype", "@diagram")
        want[t] = want.get(t, 0) + 1
    assert len(want) > 1 and set(groups) == set(want) and all(groups[t].endswith(str(n)) for t, n in want.items())
    assert pg.locator("#panel .res").count() == 0                          # folded at first
    pg.click("#panel .grp[data-type=REQ]")
    assert pg.locator("#panel .res").count() == want["REQ"]
    pg.click("#panel .grp[data-type=REQ]")
    assert pg.locator("#panel .res").count() == 0
    pg.evaluate("doSearch({ q: 'zz item' })")
    until(pg, "S.panel.data.length === 3")
    rows = lambda: [x.get_attribute("data-id") for x in pg.query_selector_all("#panel .res")]  # noqa: E731
    z2, z10, z1 = new
    assert rows() == [z1, z2, z10]                                         # one group is open; 2 comes before 10
    for by, up in (("name", [z1, z2, z10]), ("date", [z1, z2, z10]), ("user", [z10, z2, z1])):
        pg.select_option("#sortBy", by)
        assert rows() == up, by
        pg.click("#sortDir")
        assert rows() == up[::-1], by
        pg.click("#sortDir")
    assert "2026-01-03 00:00 UTC by ada" in pg.locator("#panel .res").first.inner_text()
    pg.click("#sortDir")
    pg.reload()
    pg.wait_for_selector("#tree .row")
    assert pg.evaluate("sorting()") == {"by": "user", "desc": True} and errors == []


def test_dgm17_src09_colour_and_search_of_diagrams(sample, page_for):  # noqa: F811
    # specgraph: REQ-DGM-17 REQ-SRC-09
    """REQ-DGM-17: the box of a diagram is green paper at first and takes the colour set in its properties.
    REQ-SRC-09: a search finds diagrams too, in a group of their own; a found box is not faded."""
    dg = diagrams(sample)
    d1, d2, d3 = dg["Numbering"], dg["Decisions"], dg["Risks"]
    for i, d in enumerate((d2, d3)):
        do(sample, "diagram.place", diagram=d1, inner=d, x=20 + 300 * i, y=520, w=200, h=100)
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)

    def fill(i):
        return pg.locator('#canvas [data-kind=inner][data-id="%s"] > path' % i).first.get_attribute("fill")
    assert fill(d2) == fill(d3) == pg.evaluate("PAPER") == "#e4f3e9"
    pg.evaluate("(d) => findInExplorer('diagram', d)", d2)
    assert pg.locator("#dgColorOff").is_disabled()
    pg.locator("#dgColor").fill("#102030")
    settle(pg, 400)
    assert sample.load()["diagrams"][d2]["color"] == fill(d2) == "#102030" and fill(d3) == "#e4f3e9"
    assert pg.locator('#mini [data-mini-node="%s"]' % d2).get_attribute("fill") == "#102030"
    pg.click("#dgColorOff")
    settle(pg, 400)
    assert "color" not in sample.load()["diagrams"][d2] and fill(d2) == "#e4f3e9"
    # a colour that is not #rrggbb, from a hand edit, never reaches the drawing
    assert pg.evaluate("paperOf({ color: 'url(http://x.invalid)' }).fill") == "#e4f3e9"
    # every size of box is drawn, also the smallest
    for w, hh in ((60, 40), (61, 75), (2000, 2000)):
        pg.evaluate("([d, w, h]) => { S.model.diagrams[S.active].inner[d].w = w; S.model.diagrams[S.active].inner[d].h = h; renderDiagram(); }", [d3, w, hh])
        assert "NaN" not in pg.locator('#canvas [data-kind=inner][data-id="%s"]' % d3).inner_html()
    pg.evaluate("load()")
    settle(pg, 300)
    pg.fill("#q", "decisions and what")
    pg.press("#q", "Enter")
    until(pg, "!!document.querySelector('#panel .grp')")
    group = pg.locator("#panel .grp")
    assert group.count() == 1 and "Diagram 1" in group.inner_text() and pg.locator("#panel .res").count() == 1      # open: the only group
    assert pg.locator('#panel .res .dg[data-diagram="%s"]' % d1).count() == 1

    def opacity(i):
        return pg.locator('#canvas [data-kind=inner][data-id="%s"]' % i).get_attribute("opacity")
    assert opacity(d2) is None and opacity(d3)
    pg.click("#panel .res .link")
    settle(pg, 500)
    assert pg.evaluate("S.sel") == {"kind": "diagram", "id": d2}
    pg.dblclick("#panel .res .link")
    assert pg.evaluate("S.active") == d2
    pg.fill("#q", "")
    pg.select_option("#qst", "@diagram")
    pg.press("#q", "Enter")
    until(pg, "S.panel.data.length === 3")
    assert pg.locator("#panel .res").count() == 3 and pg.input_value("#qst") == "@diagram"
    assert pg.locator("#panel .grp").get_attribute("data-type") == "@diagram" and errors == []


def test_sec_a_very_long_name_does_not_stop_the_page(sample, page_for):  # noqa: F811
    """Security review 0.5.0: a model from anywhere may hold a word of any length; drawing it took minutes."""
    dg = diagrams(sample)
    do(sample, "diagram.place", diagram=dg["Numbering"], inner=dg["Decisions"], x=20, y=520)
    pg, errors = page_for(sample)
    took = pg.evaluate("""([a, b]) => { S.model.diagrams[b].name = 'x'.repeat(300000);
        S.model.elements[Object.keys(S.model.diagrams[a].nodes)[0]].topic = 'y'.repeat(300000);
        const t = performance.now(); openDiagram(a); return performance.now() - t; }""", [dg["Numbering"], dg["Decisions"]])
    assert took < 5000 and errors == []


def test_trc06_the_editor_sets_and_clears_the_filter_of_a_rule(sample, page_for):  # noqa: F811
    # specgraph: REQ-TRC-06
    """REQ-TRC-06 (ADR-045): the coverage rule dialog offers the enum and boolean fields of the chosen type."""
    pg, errors = page_for(sample)
    pg.evaluate("configDialog('coverageRules', '+')")
    pg.locator(".modal .f:has(label:text-is('Rule in words')) input").fill("Tested where it says so")
    pg.locator(".modal .f:has(label:text-is('Every element of type')) select").select_option("ADR")
    assert "no enum or boolean" in pg.inner_text("#cfgFilter")
    pg.locator(".modal .f:has(label:text-is('Every element of type')) select").select_option("REQ")
    assert "Verification" in pg.inner_text("#cfgFilter") and "Priority" in pg.inner_text("#cfgFilter")
    assert "Owner" not in pg.inner_text("#cfgFilter")                    # a string field
    pg.check("#cfgFilter input[data-field=verification][data-value='\"Test\"']")
    pg.check("#cfgFilter input[data-field=verification][data-value='null']")
    pg.click("#cfgSave")
    settle(pg, 300)
    rules = sample.load()["config"]["coverageRules"]
    (key, rule), = [(k, r) for k, r in rules.items() if r["description"] == "Tested where it says so"]
    assert rule["stereotype"] == "REQ" and rule["fields"] == {"verification": ["Test", None]}
    pg.evaluate("(k) => configDialog('coverageRules', k)", key)
    assert pg.is_checked("#cfgFilter input[data-field=verification][data-value='\"Test\"']")
    pg.uncheck("#cfgFilter input[data-field=verification][data-value='\"Test\"']")
    pg.uncheck("#cfgFilter input[data-field=verification][data-value='null']")
    pg.click("#cfgSave")
    settle(pg, 300)
    assert "fields" not in sample.load()["config"]["coverageRules"][key] and errors == []


def test_trc07_the_editor_sets_cover_and_level_of_a_rule(sample, page_for):  # noqa: F811
    # specgraph: REQ-TRC-07
    """REQ-TRC-07 (ADR-047): a rule is covered by a link or by a marker; the link fields show only for a link."""
    pg, errors = page_for(sample)
    pg.evaluate("configDialog('coverageRules', '+')")
    link_field = ".modal .f:has(label:text-is('must have a link of type'))"
    cover = pg.locator(".modal .f:has(label:text-is('is covered by')) select")
    assert pg.is_visible(link_field) and cover.input_value() == "link"
    pg.locator(".modal .f:has(label:text-is('Rule in words')) input").fill("Named in tests")
    pg.locator(".modal .f:has(label:text-is('Every element of type')) select").select_option("REQ")
    cover.select_option("test")
    assert not pg.is_visible(link_field)
    pg.locator(".modal .f:has(label:text-is('Level')) select").select_option("gate")
    pg.click("#cfgSave")
    settle(pg, 300)
    rules = sample.load()["config"]["coverageRules"]
    (key, rule), = [(k, r) for k, r in rules.items() if r["description"] == "Named in tests"]
    assert rule["cover"] == "test" and rule["level"] == "gate" and "linkType" not in rule
    pg.evaluate("(k) => configDialog('coverageRules', k)", key)
    assert not pg.is_visible(link_field)
    pg.locator(".modal .f:has(label:text-is('is covered by')) select").select_option("link")
    assert pg.is_visible(link_field)
    pg.locator(".modal .f:has(label:text-is('Level')) select").select_option("report")   # as a gate, elements break it
    pg.click("#cfgSave")
    settle(pg, 300)
    rule = sample.load()["config"]["coverageRules"][key]
    assert rule["cover"] == "link" and rule["linkType"] and rule["direction"] == "incoming" and errors == []


def test_cfg01_the_configuration_dialog_can_be_resized_and_keeps_its_size(sample, page_for):  # noqa: F811
    # specgraph: REQ-CFG-01
    """Owner's request (0.9.0): a dialog can be made larger, and the configuration dialog keeps that size between rules."""
    pg, errors = page_for(sample)
    pg.evaluate("configDialog('coverageRules', '+')")
    assert pg.evaluate("getComputedStyle(document.querySelector('.modal')).resize") == "both"
    pg.evaluate("() => { const m = document.querySelector('.modal'); m.style.width = '1100px'; m.style.height = '600px'; }")
    pg.click(".modal .list .row >> nth=0")                                # the dialog is drawn again for that rule
    box = pg.locator(".modal").bounding_box()
    assert abs(box["width"] - 1100) < 2 and abs(box["height"] - 600) < 2 and errors == []
    pg.click(".modal .foot button:text-is('Close')")
    pg.evaluate("configDialog('coverageRules', '+')")                     # a new dialog starts at its own size
    assert pg.evaluate("document.querySelector('.modal').style.width") == ""


def test_sec_a_damaged_filter_does_not_break_the_rule_dialog(sample, page_for):  # noqa: F811
    """Security review 0.7.0: a model made outside the tool may hold any value in a rule's `fields` or in options."""
    pg, errors = page_for(sample)
    pg.evaluate("""() => { S.model.config.stereotypes.REQ.fields.priority.options = 7;
        S.model.config.coverageRules.bad = { description: 'Bad', stereotype: 'REQ', statuses: null, linkType: 'verifies',
          direction: 'incoming', other: null }; }""")
    for bad in ('5', '"x"', '["verification"]', '{"verification": 5, "priority": "Must"}', '{"verification": [{"a": 1}]}'):
        pg.evaluate("(src) => { S.model.config.coverageRules.bad.fields = JSON.parse(src); configDialog('coverageRules', 'bad'); }", bad)
        assert "Verification" in pg.inner_text("#cfgFilter"), bad
        pg.evaluate("closeModal()")
    assert errors == []


def test_trc08_the_editor_marks_gate_violations_and_shows_a_refusal(sample, page_for, monkeypatch):  # noqa: F811
    # specgraph: REQ-TRC-08
    """REQ-TRC-08 (ADR-047): Check marks a violation of a gate rule; a change that adds one is refused, with the rule."""
    from specgraph import store as ST
    key = do(sample, "config.put", kind="coverageRules", value={
        "description": "Every requirement is verified", "stereotype": "REQ", "statuses": None, "linkType": "verifies",
        "direction": "incoming", "other": None})
    monkeypatch.setattr(ST.rules, "check_change", lambda *a, **k: [])        # as if it came by a merge
    do(sample, "config.put", kind="coverageRules", key=key, value={"level": "gate"})
    monkeypatch.undo()
    pg, errors = page_for(sample)
    pg.click("#btnCheck")
    settle(pg, 200)
    assert "GATE" in pg.inner_text("#panel") and "violates gate rule: Every requirement is verified" in pg.inner_text("#panel")
    folder = next(iter(sample.load()["folders"]))
    refused = pg.evaluate("op('element.create', {stereotype: 'REQ', topic: 'Not verified', folder: '%s'}).then(r => r === null)"
                          % folder)
    assert refused is True and "would break the gate rule 'Every requirement is verified'" in pg.inner_text("#toast")
    assert errors == []


def test_dgm18_links_in_front_or_behind(sample, page_for):  # noqa: F811
    # specgraph: REQ-DGM-18
    """REQ-DGM-18: links are drawn behind the boxes or in front of them; a switch in the diagram tools and Ctrl+E
    (not while typing) change it, the browser keeps it, the model is not changed, and an image follows the screen."""
    d1 = diagrams(sample)["Numbering"]
    m = sample.load()
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)
    order = lambda: pg.evaluate("""() => { const k = [...document.querySelectorAll('#vp > [data-kind]')].map((g) => g.dataset.kind);
        return k.indexOf('link') < k.indexOf('node') ? 'behind' : 'front'; }""")  # noqa: E731

    def image():
        with pg.expect_download() as dl:
            pg.click("#btnExport")
            pg.click("#menu >> text=SVG file")
        svg = open(dl.value.path(), encoding="utf-8").read()
        return "behind" if svg.index('data-kind="link"') < svg.index('data-kind="node"') else "front"

    assert order() == "behind" and not pg.is_checked("#linksFront") and image() == "behind"      # as before
    pg.check("#linksFront")
    assert order() == "front" and image() == "front"
    pg.reload()
    pg.wait_for_selector("#tree .row")
    pg.evaluate("(d) => openDiagram(d)", d1)
    assert order() == "front" and pg.is_checked("#linksFront")                                  # kept by the browser
    pg.evaluate("() => document.activeElement.blur()")
    pg.keyboard.press("Control+KeyE")
    assert order() == "behind" and not pg.is_checked("#linksFront")
    pg.keyboard.press("Control+KeyE")
    assert order() == "front"
    pg.focus("#q")                                                                              # not while typing
    pg.keyboard.press("Control+KeyE")
    assert order() == "front"
    pg.evaluate("() => document.activeElement.blur()")
    pg.keyboard.press("Control+KeyE")
    assert order() == "behind"
    assert sample.load()["diagrams"][d1] == m["diagrams"][d1] and errors == []                 # view state only
