"""Builds the bundled templates (ADR-048) and writes them next to this file.

    python templates/build_templates.py           write every template
    python templates/build_templates.py --check   exit 1 when a stored template differs from what this script builds

The templates are stored outputs, like specmodel.example.json: change this script (or its sources), run it, and commit
the result. A test builds them again and fails on any difference. Standard library only.

Definitions shared by several templates (types, statuses, link types) are written once here, so they are identical in
every template that uses them. Keys that the default configuration also has are copied from it.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from specgraph import defaults as D  # noqa: E402

DEFAULTS = D.default_config()


def default(kind, key):
    """An entry of the default configuration, exactly as a new model has it."""
    return copy.deepcopy(DEFAULTS[kind][key])


def stereotype(label, description, prefix, fill, border, icon, shape="rect", statuses=None, fields=None):
    return {"label": label, "description": description, "fill": fill, "border": border, "icon": icon, "shape": shape,
            "labelPrefix": prefix, "statuses": statuses, "fields": fields or {}, "retired": False}


def status(label, description, color, symbol, order):
    return {"label": label, "description": description, "color": color, "symbol": symbol, "order": order,
            "retired": False}


def link_type(label, description, sources, targets, color="#374151", line="solid", arrow="open", traceable=True):
    return {"label": label, "description": description, "lineStyle": line, "color": color, "sourceArrow": "none",
            "targetArrow": arrow, "showLabel": True, "routing": "auto", "traceable": traceable,
            "sources": sources, "targets": targets, "retired": False}


def rule(description, stereotype_key, link, direction, other, statuses=None):
    return {"description": description, "stereotype": stereotype_key, "statuses": statuses, "cover": "link",
            "level": "report", "linkType": link, "direction": direction, "other": other}


# -- shared definitions ------------------------------------------------------------------------------------

SHARED_STEREOTYPES = {
    "QUESTION": stereotype(
        "Question", "A question that needs a decision, worded so that several answers are possible. Its options "
        "respond to it; a decision resolves it.", "Q", "#fef3c7", "#b45309", "?", "hexagon", ["open", "decided"]),
    "OPTION": stereotype(
        "Option", "One possible answer to a question (a position, in IBIS). Arguments support it or object to "
        "it; a decision chooses one option and the others are rejected.", "OPT", "#e0f2fe", "#0369a1",
        "\u25c7", "rounded", ["proposed", "approved", "rejected"]),
    "ASSUMPTION": stereotype(
        "Assumption", "Something taken as true without proof, so that work can go on. Write down what would show it "
        "wrong; what relies on it must be looked at again when it is.", "ASM", "#fdf4ff", "#86198f", "~", "rect",
        ["proposed", "validated", "rejected"]),
    "TERM": stereotype(
        "Term", "A word or phrase with the meaning the team agrees to use. The topic is the term, the notes hold "
        "its definition.", "TERM", "#fafaf9", "#57534e", "\u2261", "rect", ["proposed", "approved", "deprecated"]),
}
SHARED_STATUSES = {
    "open": status("Open", "Not yet decided or answered.", "#d97706", "\u25cb", 5),
    "decided": status("Decided", "Answered by a decision that is written down.", "#0f766e", "\u25cf", 25),
}


SHARED_LINK_TYPES = {
    "relies_on": link_type("relies on", "The source holds only while the target holds: when the target turns out "
                           "wrong, look at the source again.", None, None, "#86198f", "dashed"),
}


def config(stereotypes=(), statuses=(), link_types=None, rules=None, own_stereotypes=None, shared_links=()):
    """A template's configuration: shared or default keys by name, plus its own entries."""
    out = {"stereotypes": {}, "statuses": {}, "linkTypes": dict(link_types or {}), "coverageRules": dict(rules or {})}
    for key in shared_links:
        out["linkTypes"][key] = copy.deepcopy(SHARED_LINK_TYPES[key])
    for key in stereotypes:
        out["stereotypes"][key] = copy.deepcopy(SHARED_STEREOTYPES[key]) if key in SHARED_STEREOTYPES \
            else default("stereotypes", key)
    out["stereotypes"].update(own_stereotypes or {})
    for key in statuses:
        out["statuses"][key] = copy.deepcopy(SHARED_STATUSES[key]) if key in SHARED_STATUSES \
            else default("statuses", key)
    return out


# -- diagram layout --------------------------------------------------------------------------------------

BOX_W, BOX_H, STEP_X, STEP_Y = 200, 84, 240, 170
ROW_MAX = 6                         # a longer row of a concept map is split in two, keeping its order


def rows_layout(rows):
    """{local id: box} for rows of local ids, each row centred; None leaves a gap."""
    widest = max(len(row) for row in rows)
    out = {}
    for y, row in enumerate(rows):
        left = (widest - len(row)) * STEP_X // 2
        for x, lid in enumerate(row):
            if lid is not None:
                out[lid] = {"x": 20 + left + x * STEP_X, "y": 20 + y * STEP_Y, "w": BOX_W, "h": BOX_H}
    return out


def layered(nodes, edges):
    """Rows for a concept map: every edge goes from a higher row to a lower one, so a map is read from top to
    bottom; the order within a row follows the neighbours (a few sweeps), to keep crossings few."""
    rank = {n: 0 for n in nodes}
    for _ in nodes:                                       # longest path from the top
        for a, b in edges:
            rank[b] = max(rank[b], rank[a] + 1)
    for _ in nodes:                                       # a term with nothing above it sits just above its first
        for n in nodes:                                   # neighbour below
            below = [rank[b] for a, b in edges if a == n]
            if below and not any(b == n for _a, b in edges):
                rank[n] = min(below) - 1
    rows = [[n for n in nodes if rank[n] == i] for i in range(max(rank.values()) + 1)]
    pos = {n: float(i) for row in rows for i, n in enumerate(row)}
    split = []
    neighbours = {n: [b for a, b in edges if a == n] + [a for a, b in edges if b == n] for n in nodes}
    for _ in range(6):
        for row in rows:
            row.sort(key=lambda n: sum(pos[m] for m in neighbours[n]) / len(neighbours[n]) if neighbours[n]
                     else pos[n])
            width = len(row)
            for i, n in enumerate(row):                   # positions centred, so rows of other widths compare
                pos[n] = i - (width - 1) / 2.0
    for row in rows:                       # terms of one row are never linked to each other, so a split row
        half = (len(row) + 1) // 2 if len(row) > ROW_MAX else len(row)      # still reads from top to bottom
        split.append(row[:half])
        if row[half:]:
            split.append(row[half:])
    return split


def concept_map(nodes, edges):
    """{local id: box}: each group of connected terms laid out in rows of its own (see layered), the groups side by
    side, largest first, in bands of at most ROW_MAX columns."""
    groups, seen = [], set()
    for n in nodes:
        if n in seen:
            continue
        group, todo = [], [n]
        while todo:
            m = todo.pop()
            if m in seen:
                continue
            seen.add(m)
            group.append(m)
            todo += [b for a, b in edges if a == m] + [a for a, b in edges if b == m]
        groups.append([m for m in nodes if m in group])
    groups.sort(key=len, reverse=True)
    out, col, band_y, band_h = {}, 0, 0, 0
    for group in groups:
        rows = layered(group, [(a, b) for a, b in edges if a in group])
        width = max(len(row) for row in rows)
        if col and col + width > ROW_MAX:                 # a new band below
            col, band_y, band_h = 0, band_y + band_h, 0
        for y, row in enumerate(rows):
            left = (width - len(row)) * STEP_X // 2
            for x, lid in enumerate(row):
                out[lid] = {"x": 20 + col * STEP_X + left + x * STEP_X, "y": 20 + (band_y + y) * STEP_Y,
                            "w": BOX_W, "h": BOX_H}
        col, band_h = col + width, max(band_h, len(rows))
    return out


# -- IBIS ------------------------------------------------------------------------------------------------

def ibis():
    stereotypes = {
        "ARGUMENT": stereotype(
            "Argument", "A reason for or against an option, stated so that others can check it. Where it rests on a "
            "requirement, it is based on that requirement.", "ARG", "#f3f4f6", "#4b5563", "\u00b1", "rect"),
    }
    links = {
        "responds_to": link_type("responds to", "The option is a possible answer to the question.",
                                 ["OPTION"], ["QUESTION"], "#b45309"),
        "supports": link_type("supports", "The argument is a reason for the option.",
                              ["ARGUMENT"], ["OPTION"], "#15803d"),
        "objects_to": link_type("objects to", "The argument is a reason against the option.",
                                ["ARGUMENT"], ["OPTION"], "#b91c1c"),
        "based_on": link_type("is based on", "The argument rests on this element, often a requirement.",
                              ["ARGUMENT"], None, "#6b7280", "dashed"),
        "resolves": link_type("resolves", "The decision answers the question.", ["ADR"], ["QUESTION"], "#1d4ed8",
                              arrow="triangle"),
        "chooses": link_type("chooses", "The decision takes this option.", ["ADR"], ["OPTION"], "#1d4ed8",
                             arrow="triangle"),
    }
    rules = {
        "ibis-option-responds-to-question": rule("Every option responds to a question", "OPTION", "responds_to",
                                                 "outgoing", "QUESTION"),
        "ibis-decided-question-is-resolved": rule("A decided question is resolved by a decision", "QUESTION",
                                                  "resolves", "incoming", "ADR", ["decided"]),
        "ibis-approved-option-is-chosen": rule("An approved option is chosen by a decision", "OPTION", "chooses",
                                               "incoming", "ADR", ["approved"]),
    }
    cfg = config(["QUESTION", "OPTION", "ADR", "REQ"], ["open", "decided", "proposed", "approved", "rejected"], links,
                 rules, stereotypes)

    def el(stereo, topic, st, notes=""):
        return {"stereotype": stereo, "topic": topic, "notes": notes, "status": st, "folder": "ex", "fields": {}}

    elements = {
        "q": el("QUESTION", "How should recorded times be stored?", "decided",
                "Events are recorded on devices in several time zones and read later by people anywhere."),
        "r-order": el("REQ", "Events recorded at different places can be put in one order", "approved"),
        "r-local": el("REQ", "People see each time in their own time zone", "approved"),
        "r-dst": el("REQ", "A recorded time stays unambiguous when clocks change for daylight saving time",
                    "approved"),
        "o-local": el("OPTION", "Store the local time shown on the recording device", "rejected"),
        "o-utc": el("OPTION", "Store UTC and convert to local time only for display", "approved"),
        "o-offset": el("OPTION", "Store the local time together with its offset from UTC", "rejected"),
        "a-local-simple": el("ARGUMENT", "Simple to record, and reads back unchanged on the same device", "proposed"),
        "a-local-zones": el("ARGUMENT", "Local times from different time zones cannot be compared without knowing "
                            "each zone", "proposed"),
        "a-local-dst": el("ARGUMENT", "When the clocks go back, one local hour happens twice", "proposed"),
        "a-utc-order": el("ARGUMENT", "One time scale for all records: ordering is a plain comparison", "proposed",
                          "UTC has no daylight saving time, so it has no repeated or missing hour."),
        "a-utc-display": el("ARGUMENT", "Every display needs the viewer's time zone rules to convert", "proposed"),
        "a-offset-both": el("ARGUMENT", "Keeps the original local time and still allows ordering", "proposed"),
        "a-offset-zone": el("ARGUMENT", "An offset does not name the time zone, so it cannot tell the local time of "
                            "other dates there", "proposed"),
        "adr": el("ADR", "Store recorded times in UTC; convert to the viewer's time zone only for display",
                  "approved", "Ordering and unambiguous times outweigh the cost of converting for display."),
    }
    link_list = [
        ("responds_to", "o-local", "q"), ("responds_to", "o-utc", "q"), ("responds_to", "o-offset", "q"),
        ("supports", "a-local-simple", "o-local"), ("objects_to", "a-local-zones", "o-local"),
        ("objects_to", "a-local-dst", "o-local"), ("supports", "a-utc-order", "o-utc"),
        ("objects_to", "a-utc-display", "o-utc"), ("supports", "a-offset-both", "o-offset"),
        ("objects_to", "a-offset-zone", "o-offset"),
        ("based_on", "a-local-zones", "r-order"), ("based_on", "a-local-dst", "r-dst"),
        ("based_on", "a-utc-order", "r-order"), ("based_on", "a-utc-display", "r-local"),
        ("based_on", "a-offset-both", "r-order"), ("based_on", "a-offset-zone", "r-local"),
        ("resolves", "adr", "q"), ("chooses", "adr", "o-utc"),
    ]
    links_out = {"l%02d" % (i + 1): {"type": t, "source": s, "target": d, "label": ""}
                 for i, (t, s, d) in enumerate(link_list)}
    box = lambda x, y: {"x": x, "y": y, "w": 190, "h": 96}
    nodes = {"q": box(700, 20), "adr": box(1100, 20),
             "o-local": box(200, 200), "o-utc": box(700, 200), "o-offset": box(1100, 200),
             "a-local-simple": box(0, 380), "a-local-zones": box(200, 380), "a-local-dst": box(400, 380),
             "a-utc-order": box(600, 380), "a-utc-display": box(800, 380),
             "a-offset-both": box(1000, 380), "a-offset-zone": box(1200, 380),
             "r-order": box(300, 560), "r-local": box(700, 560), "r-dst": box(1100, 560)}
    example = {"ex": "example", "d": "example", "f-diagrams": "example"}
    example.update({k: "example" for k in elements})
    example.update({k: "example" for k in links_out})
    return {
        "format": "specgraph-template",
        "template": {
            "id": "ibis",
            "name": "IBIS: questions, options and arguments",
            "description": "Issue-Based Information System (IBIS), a method for arguing a decision: a question, the "
                           "options that respond to it, and the arguments for and against each option, resolved by a "
                           "decision record.",
            "kind": "pattern",
            "parts": {"schema": "The types Question, Option and Argument, their statuses and links, with the default "
                                "types ADR and REQ they connect to.",
                      "rules": "Coverage rules at level report: every option responds to a question, a decided "
                               "question is resolved by a decision, an approved option is chosen by one.",
                      "example": "A worked example: how to store recorded times, with three options, their "
                                 "arguments, the requirements they rest on and the decision."},
            "howTo": "IBIS was described by Werner Kunz and Horst Rittel in 1970 for problems where people disagree "
                     "about the answer. Use it when a decision is contested or will be questioned later.\n\n"
                     "1. Write the question so that several answers are possible (Question, status Open).\n"
                     "2. Add each option that responds to it (Option, responds to the question).\n"
                     "3. Add arguments: each supports or objects to one option. Link an argument to the requirement "
                     "it is based on, so that a change of the requirement shows which arguments to read again.\n"
                     "4. Decide in an ADR that resolves the question and chooses one option. Set the chosen option "
                     "to Approved, the others to Rejected, and the question to Decided.\n\n"
                     "Rejected options and their arguments stay in the model: they record why the choice was made. "
                     "The rules report options that answer no question and decisions that are not written down. "
                     "The folder Diagrams holds the diagram of the example.",
        },
        "config": cfg,
        "folders": {"ex": {"name": "Example: how to store recorded times", "parent": None},
                    "f-diagrams": {"name": "Diagrams", "parent": None}},
        "elements": elements,
        "links": links_out,
        "diagrams": {"d": {"name": "Example: how to store recorded times", "folder": "f-diagrams", "nodes": nodes,
                           "links": {}}},
        "partOf": example,
    }


# -- glossary templates, from markdown sources in src/ -------------------------------------------------------

SRC = os.path.join(HERE, "src")


def parse_source(name):
    """A source file: header fields, how-to text, and sections of (part, type, folder path, [(topic, notes)])."""
    with open(os.path.join(SRC, name + ".md"), encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    if lines[0] != "---":
        raise SystemExit("%s.md must start with a '---' header" % name)
    end = lines.index("---", 1)
    head = {}
    for line in lines[1:end]:
        key, _, value = line.partition(": ")
        head[key.strip()] = value.strip()
    how, sections = [], []
    for line in lines[end + 1:]:
        if line.startswith("## "):
            part_type, _, path = line[3:].partition(": ")
            part, typ = part_type.split()
            sections.append({"part": part, "type": typ, "path": path.split("/"), "items": []})
        elif line.startswith("- **") and sections:
            topic, _, notes = line[4:].partition("**: ")
            sections[-1]["items"].append((topic, notes))
        elif line.startswith("> ") and sections:            # a relation of the section's concept map
            parts = [p.strip() for p in line[2:].split(" | ")]
            if len(parts) != 3:
                raise SystemExit("%s.md: a relation is '> term | relation | term': %r" % (name, line))
            sections[-1].setdefault("relations", []).append(tuple(parts))
        elif line.strip() and sections:
            raise SystemExit("%s.md: a line in a section must be an item: %r" % (name, line))
        elif not sections:
            how.append(line)
    return head, "\n".join(how).strip(), sections


def slug(text):
    out = "".join(c if c.isalnum() else "-" for c in text.lower())
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")[:56]


def glossary(name, cfg):
    """A template from src/<name>.md and its configuration; items come in with their type's first status. Every
    section with relations gets a concept map in the folder Diagrams: its terms, joined by 'relates to' links whose
    label names the relation, read from the upper term to the lower one."""
    head, how, sections = parse_source(name)
    folders, elements, part_of, links, diagrams = {}, {}, {}, {}, {}
    for s in sections:
        parent = None
        for depth in range(len(s["path"])):
            fid = "f-" + "-".join(slug(p) for p in s["path"][:depth + 1])
            if fid not in folders:
                folders[fid] = {"name": s["path"][depth], "parent": parent}
                if s["part"] != "content":
                    part_of[fid] = s["part"]
            parent = fid
        first = cfg["stereotypes"][s["type"]]["statuses"][0]
        for topic, notes in s["items"]:
            eid = ("%s-%s" % (s["type"].lower(), slug(topic)))[:64].rstrip("-")     # a local id has at most 64
            if eid in elements:
                raise SystemExit("%s.md: %r is listed twice" % (name, topic))
            elements[eid] = {"stereotype": s["type"], "topic": topic, "notes": notes, "status": first,
                             "folder": parent, "fields": {}}
            if s["part"] != "content":
                part_of[eid] = s["part"]
        relations = s.get("relations")
        if not relations:
            continue
        cfg["linkTypes"].setdefault("relates_to", default("linkTypes", "relates_to"))
        ids = {topic: ("%s-%s" % (s["type"].lower(), slug(topic)))[:64].rstrip("-") for topic, _n in s["items"]}
        edges = []
        for a, label, b in relations:
            for term in (a, b):
                if term not in ids:
                    raise SystemExit("%s.md: %r in a relation is not a term of %s" % (name, term, "/".join(s["path"])))
            edges.append((ids[a], ids[b]))
            lid = "m-%s-%02d" % (slug(s["path"][-1])[:40], len(edges))
            links[lid] = {"type": "relates_to", "source": ids[a], "target": ids[b], "label": label}
        alone = [topic for topic, _n in s["items"] if not any(ids[topic] in e for e in edges)]
        if alone:
            raise SystemExit("%s.md: %s has terms in no relation: %s" % (name, "/".join(s["path"]), ", ".join(alone)))
        folders.setdefault("f-diagrams", {"name": "Diagrams", "parent": None})
        did = "d-" + slug(s["path"][-1])[:40]
        diagrams[did] = {"name": "Concept map: " + s["path"][-1], "folder": "f-diagrams",
                         "nodes": concept_map([ids[topic] for topic, _n in s["items"]], edges), "links": {}}
    parts = {k[len("part "):]: v for k, v in head.items() if k.startswith("part ")}
    return {
        "format": "specgraph-template",
        "template": {"id": head["id"], "name": head["name"], "description": head["description"], "kind": head["kind"],
                     "parts": parts, "howTo": how},
        "config": cfg,
        "folders": folders,
        "elements": elements,
        "links": links,
        "diagrams": diagrams,
        "partOf": part_of,
    }


def with_example(t, title, elements, link_list, rows):
    """Adds part 'example' to a glossary template: elements in a folder 'Example: <title>', their links, and a
    diagram of them in the folder Diagrams. elements: {local id: (type, topic, status, notes, fields)}."""
    t["folders"]["ex"] = {"name": "Example: " + title, "parent": None}
    t["folders"].setdefault("f-diagrams", {"name": "Diagrams", "parent": None})
    t["partOf"]["ex"] = "example"
    for lid, (stereo, topic, st, notes, fields) in elements.items():
        t["elements"][lid] = {"stereotype": stereo, "topic": topic, "notes": notes, "status": st, "folder": "ex",
                              "fields": fields}
        t["partOf"][lid] = "example"
    for i, (typ, a, b) in enumerate(link_list):
        lid = "x%02d" % (i + 1)
        t["links"][lid] = {"type": typ, "source": a, "target": b, "label": ""}
        t["partOf"][lid] = "example"
    nodes = rows_layout(rows)
    for lid, box in nodes.items():                        # an ellipse needs more room for the same text
        if t["config"]["stereotypes"][elements[lid][0]]["shape"] == "ellipse":
            box.update(x=box["x"] - 20, y=box["y"] - 8, w=BOX_W + 40, h=BOX_H + 16)
    if set(nodes) != set(elements):
        raise SystemExit("%s: the example diagram must show every example element" % t["template"]["id"])
    t["diagrams"]["d-example"] = {"name": "Example: " + title, "folder": "f-diagrams", "nodes": nodes, "links": {}}
    t["partOf"]["d-example"] = "example"
    return t


def sdk():
    return glossary("sdk", config(["TERM", "QUESTION"], ["proposed", "approved", "deprecated", "open", "decided"]))


def business():
    st = {
        "GOAL": stereotype("Goal", "An outcome the organisation wants to reach, stated so that progress toward it can "
                           "be judged.", "GOAL", "#fef9c3", "#a16207", "\u25ce", "ellipse"),
        "STAKEHOLDER": stereotype("Stakeholder", "A person, group or organisation that affects or is affected by the "
                                  "work, and whose interests must be considered.", "STK", "#ffedd5", "#c2410c",
                                  "\u263a", "rounded"),
        "CAPABILITY": stereotype("Capability", "Something the organisation is able to do, described independently of "
                                 "who does it or how.", "CAP", "#e0e7ff", "#4338ca", "\u25a3", "rect"),
        "VALUE-PROP": stereotype("Value proposition", "The benefit a product or service promises to a group of "
                                 "customers, and why they would choose it.", "VP", "#fce7f3", "#be185d", "\u2605",
                                 "rounded"),
        "PROCESS": stereotype("Business process", "A repeatable sequence of activities that turns inputs into a result "
                              "for a customer, inside or outside the organisation.", "PROC", "#ecfeff", "#0e7490",
                              "\u21bb", "rect"),
        "KPI": stereotype("KPI", "Key performance indicator: a measure that shows progress toward a goal, with its "
                          "unit, baseline and target.", "KPI", "#f0fdf4", "#166534", "\u2197", "rect",
                          fields={"unit": {"label": "Unit", "type": "string"},
                                  "baseline": {"label": "Baseline", "type": "number"},
                                  "target": {"label": "Target", "type": "number"}}),
        "BUSINESS-RULE": stereotype("Business rule", "A statement that defines or constrains how the business works, "
                                    "independent of any system that enforces it.", "BR", "#f5f5f4", "#44403c",
                                    "\u00a7", "rect"),
    }
    links = {
        "serves": link_type("serves", "The source helps to reach the goal.", None, ["GOAL"], "#a16207"),
        "measures": link_type("measures", "The KPI shows progress toward the goal.", ["KPI"], ["GOAL"], "#166534"),
        "matters_to": link_type("matters to", "The stakeholder has an interest in the source.", None, ["STAKEHOLDER"],
                                "#c2410c", "dotted", traceable=False),
        "enables": link_type("enables", "The source makes the target possible.", None, None, "#4338ca"),
        "governs": link_type("governs", "The business rule constrains the target.", ["BUSINESS-RULE"], None,
                             "#44403c", "dashed"),
    }
    rules = {
        "business-requirement-serves-goal": rule("Every business requirement serves a goal", "B-REQ", "serves",
                                                 "outgoing", "GOAL"),
        "business-kpi-measures-goal": rule("Every KPI measures a goal", "KPI", "measures", "outgoing", "GOAL"),
    }
    t = glossary("business", config(["TERM", "B-REQ"], ["proposed", "approved", "deprecated"], links, rules, st))
    return with_example(t, "answering customer requests", {
        "goal": ("GOAL", "Customers get an answer to a request within one working day", "approved",
                 "A goal that the people who answer requests can influence and that customers notice.", {}),
        "customers": ("STAKEHOLDER", "Customers who send requests", "approved", "", {}),
        "team": ("STAKEHOLDER", "The team that answers requests", "approved", "", {}),
        "kpi": ("KPI", "Share of requests answered within one working day", "approved",
                "The numbers are illustrative.", {"unit": "%", "baseline": 60, "target": 90}),
        "value": ("VALUE-PROP", "Quick, reliable answers about an order", "approved", "", {}),
        "capability": ("CAPABILITY", "Handle customer requests", "approved", "", {}),
        "process": ("PROCESS", "Answer a customer request", "approved",
                    "Receive the request, find the answer, reply, and close the request.", {}),
        "rule": ("BUSINESS-RULE", "A request without an answer after four working hours goes to a team lead",
                 "approved", "", {}),
        "req": ("B-REQ", "Every request is recorded with the time it arrived", "approved",
                "Without the time of arrival the KPI cannot be measured.", {}),
    }, [
        ("measures", "kpi", "goal"), ("matters_to", "goal", "customers"), ("serves", "value", "goal"),
        ("serves", "capability", "goal"), ("serves", "req", "goal"), ("enables", "capability", "value"),
        ("enables", "process", "capability"), ("governs", "rule", "process"), ("matters_to", "process", "team"),
    ], [["customers", "goal", "kpi"], ["value", "capability", "req"], ["process", "rule"], ["team"]])


def _amount():
    return {"amount": {"label": "Amount", "type": "number"},
            "unit": {"label": "Unit", "type": "string"},
            "period": {"label": "Period", "type": "enum", "options": ["once", "per month", "per year"]}}


def economics():
    st = {
        "COST": stereotype("Cost", "Money, time or effort that an option, a decision or a piece of work needs, with its "
                           "amount, unit and period.", "COST", "#fee2e2", "#b91c1c", "\u2212", "rect",
                           fields=_amount()),
        "BENEFIT": stereotype("Benefit", "A gain expected from an option, a decision or a piece of work, with its "
                              "amount, unit and period where it can be measured.", "BEN", "#dcfce7", "#15803d", "+",
                              "rect", fields=_amount()),
        "BUDGET": stereotype("Budget", "An amount of money or another resource set aside for a purpose and a period.",
                             "BUD", "#fef9c3", "#a16207", "\u03a3", "rounded", fields=_amount()),
        "RESOURCE": stereotype("Resource", "Anything limited that work needs, such as people, time, equipment or "
                               "material.", "RES", "#e0e7ff", "#4338ca", "\u25a6", "rect",
                               fields={"quantity": {"label": "Quantity", "type": "number"},
                                       "unit": {"label": "Unit", "type": "string"}}),
    }
    links = {
        "cost_of": link_type("cost of", "The cost is incurred by the target.", ["COST"], None, "#b91c1c"),
        "benefit_of": link_type("benefit of", "The benefit is gained by the target.", ["BENEFIT"], None, "#15803d"),
        "charged_to": link_type("charged to", "The cost is paid from the budget.", ["COST"], ["BUDGET"], "#a16207"),
        "needs": link_type("needs", "The source needs the resource.", None, ["RESOURCE"], "#4338ca"),
    }
    rules = {
        "economics-cost-belongs": rule("Every cost belongs to something", "COST", "cost_of", "outgoing", None),
        "economics-benefit-belongs": rule("Every benefit belongs to something", "BENEFIT", "benefit_of", "outgoing",
                                          None),
    }
    t = glossary("economics", config(["TERM", "OPTION", "ASSUMPTION", "ADR"],
                                     ["proposed", "approved", "validated", "rejected", "deprecated"],
                                     links, rules, st, ["relies_on"]))
    amount = lambda n, unit, period: {"amount": n, "unit": unit, "period": period}
    return with_example(t, "buy or build a tool for a manual task", {
        "buy": ("OPTION", "Buy a subscription to an existing tool", "approved", "", {}),
        "build": ("OPTION", "Build the tool in-house", "rejected", "", {}),
        "adr": ("ADR", "Buy a subscription; look at the decision again after one year", "approved",
                "Over three years buying costs less, and the time saved starts months earlier.", {}),
        "volume": ("ASSUMPTION", "The amount of work stays about the same for three years", "proposed",
                   "If it grows a lot, the price of the subscription and the saving both change.", {}),
        "fee": ("COST", "Subscription fee", "approved", "The numbers are illustrative.",
                amount(6000, "EUR", "per year")),
        "setup": ("COST", "Setting up the tool and training people", "approved", "", amount(80, "hours", "once")),
        "develop": ("COST", "Developing the tool", "approved", "", amount(600, "hours", "once")),
        "maintain": ("COST", "Maintaining the tool", "approved", "", amount(120, "hours", "per year")),
        "saved": ("BENEFIT", "Time no longer spent on the manual task", "approved", "",
                  amount(900, "hours", "per year")),
        "errors": ("BENEFIT", "Fewer typing errors", "approved", "Real, but hard to put a number on.", {}),
        "budget": ("BUDGET", "Budget for tools", "approved", "", amount(10000, "EUR", "per year")),
        "admin": ("RESOURCE", "Administrator time", "approved", "", {"quantity": 0.1, "unit": "people"}),
        "devs": ("RESOURCE", "Developer time", "approved", "", {"quantity": 2, "unit": "people"}),
    }, [
        ("cost_of", "fee", "buy"), ("cost_of", "setup", "buy"), ("cost_of", "develop", "build"),
        ("cost_of", "maintain", "build"), ("benefit_of", "saved", "buy"), ("benefit_of", "saved", "build"),
        ("benefit_of", "errors", "buy"), ("benefit_of", "errors", "build"), ("charged_to", "fee", "budget"),
        ("needs", "buy", "admin"), ("needs", "build", "devs"), ("relies_on", "adr", "volume"),
        ("relies_on", "saved", "volume"),
    ], [["adr", "volume"], ["buy", "build"], ["fee", "setup", "saved", "errors", "develop", "maintain"],
        ["budget", "admin", None, None, "devs"]])


def knowledge():
    st = {
        "CLAIM": stereotype("Claim", "A statement presented as true, which can be checked. Validated when a check "
                            "confirmed it, rejected when one showed it wrong.", "CLM", "#eff6ff", "#1e40af", "!",
                            "rect", ["proposed", "validated", "rejected"]),
        "SOURCE": stereotype("Source", "Where information comes from: a document, a measurement, a dataset or a "
                             "person, described so that others can find it.", "SRC", "#f5f5f4", "#57534e",
                             "\u2398", "rect", fields={"reference": {"label": "Reference", "type": "string"},
                                                       "date": {"label": "Date", "type": "date"}}),
        "VERIFICATION": stereotype("Verification", "A check of a claim, hypothesis or assumption: how it was done and "
                                   "what it found.", "VER", "#ecfdf5", "#047857", "\u2714", "rect",
                                   fields={"method": {"label": "Method", "type": "string"},
                                           "result": {"label": "Result", "type": "enum",
                                                      "options": ["confirms", "refutes", "inconclusive"]}}),
        "HYPOTHESIS": stereotype("Hypothesis", "A proposed explanation or prediction, stated so that a test can show "
                                 "it wrong.", "HYP", "#fff7ed", "#c2410c", "?", "rounded",
                                 ["proposed", "validated", "rejected"]),
        "LESSON": stereotype("Lesson learned", "What experience taught, written so that it changes later work.", "LL",
                             "#f0fdfa", "#0f766e", "\u270e", "rect"),
    }
    links = {
        "comes_from": link_type("comes from", "The information is taken from the source.", None, ["SOURCE"],
                                "#57534e"),
        "checks": link_type("checks", "The verification examined the target.", ["VERIFICATION"], None, "#047857"),
        "learned_from": link_type("learned from", "The lesson was drawn from the target.", ["LESSON"], None,
                                  "#0f766e"),
    }
    rules = {
        "knowledge-claim-has-source": rule("Every claim comes from a source", "CLAIM", "comes_from", "outgoing",
                                           "SOURCE"),
        "knowledge-validated-claim-checked": rule("A validated claim has a verification", "CLAIM", "checks",
                                                  "incoming", "VERIFICATION", ["validated"]),
    }
    t = glossary("knowledge", config(["TERM", "ASSUMPTION", "ADR"],
                                     ["proposed", "approved", "validated", "rejected", "deprecated"],
                                     links, rules, st, ["relies_on"]))
    return with_example(t, "should a cache be added", {
        "adr": ("ADR", "Add a cache with a one-hour expiry in front of the database", "approved", "", {}),
        "hyp": ("HYPOTHESIS", "A cache in front of the database halves the median response time", "validated",
                "Stated so that a measurement can show it wrong.", {}),
        "claim": ("CLAIM", "Most requests read data that changed more than an hour ago", "validated", "", {}),
        "stale": ("CLAIM", "A cache can return old data after the source has changed", "proposed",
                  "General knowledge about caches; not checked for this system.", {}),
        "loadtest": ("VERIFICATION", "Load test with and without the cache", "approved", "",
                     {"method": "The same recorded requests replayed on a copy of the system",
                      "result": "confirms"}),
        "logcount": ("VERIFICATION", "Count of reads by the age of the data", "approved", "",
                     {"method": "Analysis of the request logs", "result": "confirms"}),
        "traffic": ("ASSUMPTION", "The recorded requests resemble real traffic", "proposed", "", {}),
        "logs": ("SOURCE", "Request logs of one month", "approved", "", {"reference": "request log export"}),
        "book": ("SOURCE", "A textbook chapter on caching", "approved", "", {"reference": "chapter on caching"}),
        "lesson": ("LESSON", "Measure how old the data is before choosing an expiry time", "approved", "", {}),
    }, [
        ("relies_on", "adr", "hyp"), ("relies_on", "adr", "claim"), ("checks", "loadtest", "hyp"),
        ("checks", "logcount", "claim"), ("relies_on", "loadtest", "traffic"), ("comes_from", "claim", "logs"),
        ("comes_from", "stale", "book"), ("learned_from", "lesson", "logcount"), ("relies_on", "adr", "stale"),
    ], [["adr", "lesson"], ["hyp", "claim", "stale"], ["loadtest", "logcount", None], ["traffic", "logs", "book"]])


TEMPLATES = {"ibis": ibis, "sdk": sdk, "business": business, "economics": economics, "knowledge": knowledge}


def text(t):
    return json.dumps(t, indent=1, ensure_ascii=False) + "\n"


def main(argv):
    check = argv[1:] == ["--check"]
    if argv[1:] and not check:
        print(__doc__)
        return 2
    differ = []
    for tid, build in sorted(TEMPLATES.items()):
        path = os.path.join(HERE, tid + ".template.json")
        new = text(build())
        try:
            with open(path, encoding="utf-8", newline="") as fh:
                old = fh.read()
        except OSError:
            old = None
        if old == new:
            continue
        differ.append(path)
        if not check:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new)
    for path in differ:
        print(("differs: " if check else "written: ") + os.path.relpath(path))
    return 1 if check and differ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
