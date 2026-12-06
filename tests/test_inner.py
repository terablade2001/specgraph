"""Diagrams shown on diagrams (REQ-DGM-16, ADR-041), without the browser."""
import sqlite3

import pytest

from conftest import do
from specgraph import FORMAT_VERSION, index as I, merge as G, ops as O, query as Q, stamp as S, validate as V
from specgraph.store import StoreError


@pytest.fixture
def two(ada):
    ids = {"F": do(ada, "folder.create", name="Billing")}
    for k in ("d1", "d2", "d3"):
        ids[k] = do(ada, "diagram.create", name=k, folder=ids["F"])
    ids["r1"] = do(ada, "element.create", stereotype="REQ", topic="Invoices", folder=ids["F"])
    return ids


def inner(store, did):
    return store.load()["diagrams"][did].get("inner")


def test_dgm16_place_move_resize_remove(ada, two):
    # specgraph: REQ-DGM-16
    """REQ-DGM-16: the box is layout of the diagram that shows it; a model without boxes has no entry for them."""
    before = open(ada.path, encoding="utf-8").read()
    assert '"inner"' not in before and inner(ada, two["d1"]) is None
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=10, y=20)
    box = inner(ada, two["d1"])[two["d2"]]
    assert (box["x"], box["y"]) == (10, 20) and box["w"] >= 60 and box["h"] >= 40
    assert ada.load()["formatVersion"] == FORMAT_VERSION  # no format change of its own
    do(ada, "diagram.layout", diagram=two["d1"], inner=two["d2"], x=30, w=300)
    assert inner(ada, two["d1"])[two["d2"]] == dict(box, x=30, w=300)
    assert inner(ada, two["d2"]) is None and not V.validate(ada.load())
    do(ada, "diagram.place", diagram=two["d2"], inner=two["d1"], x=0, y=0)  # each may show the other
    do(ada, "diagram.remove", diagram=two["d1"], inner=two["d2"])
    assert inner(ada, two["d1"]) is None and two["d2"] in ada.load()["diagrams"]


@pytest.mark.parametrize("args, word", [
    (lambda t: dict(inner=t["d1"]), "itself"),
    (lambda t: dict(inner=t["d2"]), "already"),
    (lambda t: dict(inner=t["r1"]), "does not exist"),
    (lambda t: dict(inner=["x"]), "does not exist"),
    (lambda t: dict(inner=t["d3"], element=t["r1"]), "one of"),
    (lambda t: dict(), "one of"),
])
def test_dgm16_refusals(ada, two, args, word):
    # specgraph: REQ-DGM-16
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    with pytest.raises(StoreError) as e:
        do(ada, "diagram.place", diagram=two["d1"], x=0, y=0, **args(two))
    assert word in str(e.value)


def test_dgm16_layout_and_remove_need_the_box(ada, two):
    # specgraph: REQ-DGM-16
    for op in ("diagram.layout", "diagram.remove"):
        with pytest.raises(StoreError):
            do(ada, op, diagram=two["d1"], inner=two["d2"])
        with pytest.raises(StoreError):
            do(ada, op, diagram=two["d1"])


def test_dgm16_deleting_a_diagram_removes_its_boxes_and_undo_returns_them(ada, two):
    # specgraph: REQ-DGM-16
    ada.undo_steps = 5
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d3"], x=0, y=200)
    do(ada, "diagram.delete", id=two["d2"])
    assert list(inner(ada, two["d1"])) == [two["d3"]] and not V.validate(ada.load())
    do(ada, "diagram.delete", id=two["d3"])
    assert inner(ada, two["d1"]) is None
    ada.undo()
    ada.undo()
    assert set(inner(ada, two["d1"])) == {two["d2"], two["d3"]}


def test_dgm16_locks(ada, bob, two):
    # specgraph: REQ-DGM-16
    """The diagram that shows the box is the one that changes; a locked diagram may be shown elsewhere."""
    g = do(ada, "folder.create", name="Other")
    d4 = do(ada, "diagram.create", name="d4", folder=g)
    do(ada, "diagram.place", diagram=two["d1"], inner=d4, x=0, y=0)
    do(ada, "folder.lock", id=two["F"])
    do(bob, "diagram.place", diagram=d4, inner=two["d1"], x=0, y=0)
    for op, args in (("diagram.place", dict(diagram=two["d2"], inner=d4, x=0, y=0)),
                     ("diagram.layout", dict(diagram=two["d1"], inner=d4, x=5)),
                     ("diagram.remove", dict(diagram=two["d1"], inner=d4)),
                     ("diagram.delete", dict(id=d4))):  # its box is on a locked diagram
        with pytest.raises(StoreError) as e:
            do(bob, op, **args)
        assert e.value.code == "locked", op


def test_dgm16_box_of_a_missing_diagram_warns_and_can_be_removed(ada, two):
    # specgraph: REQ-DGM-16
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    m = ada.load()
    del m["diagrams"][two["d2"]]  # as 0.4.0 does it
    found = V.validate(m)
    assert [(p["level"], p["ref"], p["inner"]) for p in found] == [("warning", two["d1"], two["d2"])]
    assert not V.errors(m)
    new, _ = O.apply_ops(m, [{"op": "diagram.remove", "args": {"diagram": two["d1"], "inner": two["d2"]}}], "ada")
    assert not V.validate(new)


@pytest.mark.parametrize("bad", [[], "x", {"ID": 1}, {"ID": {"x": 1, "y": 2, "w": 3}}, {"ID": {"x": "1", "y": 2, "w": 3, "h": 4}}, "SELF"])
def test_dgm16_malformed_boxes_are_errors(ada, two, bad):
    # specgraph: REQ-DGM-16
    m = ada.load()
    if isinstance(bad, dict):
        bad = {two["d2"]: v for v in bad.values()}
    if bad == "SELF":
        bad = {two["d1"]: {"x": 1, "y": 2, "w": 100, "h": 100}}
    m["diagrams"][two["d1"]]["inner"] = bad
    assert V.errors(m)


def test_dgm16_boxes_of_both_sides_merge(ada, two):
    # specgraph: REQ-DGM-16
    base = open(ada.path, encoding="utf-8").read()
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    ours = open(ada.path, encoding="utf-8").read()
    with open(ada.path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(base)
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d3"], x=0, y=0)
    theirs = open(ada.path, encoding="utf-8").read()
    merged, conflicts, errs = G.merge_texts(base, ours, theirs, ada.key())
    assert not conflicts and not errs and not S.check_integrity(merged)
    assert set(merged["diagrams"][two["d1"]]["inner"]) == {two["d2"], two["d3"]}


def test_dgm16_index(ada, two):
    # specgraph: REQ-DGM-16
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    db = sqlite3.connect(I.build(ada.path)["path"])
    assert db.execute("SELECT diagram, inner_diagram FROM diagram_diagrams").fetchall() == [(two["d1"], two["d2"])]
    db.close()


def test_dgm17_colour(ada, two):
    # specgraph: REQ-DGM-17
    """REQ-DGM-17 (ADR-043): an optional colour per diagram; absent = the default; format 3 stays."""
    do(ada, "diagram.update", id=two["d1"], color="#AABBCC")
    d = ada.load()["diagrams"][two["d1"]]
    assert d["color"] == "#aabbcc" and d["name"] == "d1" and ada.load()["formatVersion"] == FORMAT_VERSION
    do(ada, "diagram.update", id=two["d1"], name="first")
    assert ada.load()["diagrams"][two["d1"]]["color"] == "#aabbcc"
    do(ada, "diagram.update", id=two["d1"], color=None)
    assert "color" not in ada.load()["diagrams"][two["d1"]]
    for bad in ("red", "#abc", "", 7, "#aabbcc;x"):
        with pytest.raises(StoreError, match="colour"):
            do(ada, "diagram.update", id=two["d1"], color=bad)
    with pytest.raises(StoreError, match="nothing to change"):
        do(ada, "diagram.update", id=two["d1"])
    m = ada.load()
    for bad in ("red", None, 7, "#aabbcc\n"):
        m["diagrams"][two["d1"]]["color"] = bad
        assert [p for p in V.errors(m) if "colour" in p["message"]], bad


def test_src09_diagrams_are_searched(ada, two):
    # specgraph: REQ-SRC-09
    """REQ-SRC-09: by name and id, with the diagrams that show them; element filters leave them out."""
    do(ada, "diagram.place", diagram=two["d1"], inner=two["d2"], x=0, y=0)
    do(ada, "diagram.update", id=two["d2"], name="Invoice flow")
    m = ada.load()
    got = Q.search_all(m, "invoice")
    assert [r["id"] for r in got] == [two["r1"], two["d2"]]
    assert got[1] == {"kind": "diagram", "id": two["d2"], "name": "Invoice flow", "folder": two["F"], "folderPath": "Billing",
                      "match": "name", "diagrams": [{"id": two["d1"], "name": "d1", "folderPath": "Billing"}]}
    assert Q.search_all(m, two["d3"][:13])[0]["match"] == "id"
    assert [r["name"] for r in Q.search_all(m, "", stereotype="@diagram")] == ["Invoice flow", "d1", "d3"]
    assert len(Q.search_all(m, "", folder=two["F"])) == 4
    for f in (dict(stereotype="REQ"), dict(status="approved"), dict(unused=True)):
        assert not [r for r in Q.search_all(m, "invoice", **f) if r.get("kind")], f
