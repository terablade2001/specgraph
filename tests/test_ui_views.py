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
    """REQ-USE-14: changes made while the one before is still being saved are saved too, in order, without an error;
    what they did stays visible meanwhile, and a text being typed is not lost."""
    d1 = diagrams(sample)["Numbering"]
    sample.undo_steps = 20
    pg, errors = page_for(sample)
    pg.evaluate("(d) => openDiagram(d)", d1)

    def nodes():
        return sample.load()["diagrams"][d1]["nodes"]
    eids = list(nodes())[1:5]
    # not the first node of the sample: it is in a locked folder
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
