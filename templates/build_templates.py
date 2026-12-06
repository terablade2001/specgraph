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
}
SHARED_STATUSES = {
    "open": status("Open", "Not yet decided or answered.", "#d97706", "○", 5),
    "decided": status("Decided", "Answered by a decision that is written down.", "#0f766e", "●", 25),
}


def config(stereotypes=(), statuses=(), link_types=None, rules=None, own_stereotypes=None):
    """A template's configuration: shared or default keys by name, plus its own entries."""
    out = {"stereotypes": {}, "statuses": {}, "linkTypes": dict(link_types or {}), "coverageRules": dict(rules or {})}
    for key in stereotypes:
        out["stereotypes"][key] = copy.deepcopy(SHARED_STEREOTYPES[key]) if key in SHARED_STEREOTYPES \
            else default("stereotypes", key)
    out["stereotypes"].update(own_stereotypes or {})
    for key in statuses:
        out["statuses"][key] = copy.deepcopy(SHARED_STATUSES[key]) if key in SHARED_STATUSES \
            else default("statuses", key)
    return out


# -- IBIS ------------------------------------------------------------------------------------------------

def ibis():
    stereotypes = {
        "OPTION": stereotype(
            "Option", "One possible answer to a question (a position, in IBIS). Arguments support it or object to "
            "it; a decision chooses one option and the others are rejected.", "OPT", "#e0f2fe", "#0369a1",
            "◇", "rounded", ["proposed", "approved", "rejected"]),
        "ARGUMENT": stereotype(
            "Argument", "A reason for or against an option, stated so that others can check it. Where it rests on a "
            "requirement, it is based on that requirement.", "ARG", "#f3f4f6", "#4b5563", "±", "rect"),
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
    cfg = config(["QUESTION", "ADR", "REQ"], ["open", "decided", "proposed", "approved", "rejected"], links, rules,
                 stereotypes)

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
    example = {"ex": "example", "d": "example"}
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
                     "The rules report options that answer no question and decisions that are not written down.",
        },
        "config": cfg,
        "folders": {"ex": {"name": "Example: how to store recorded times", "parent": None}},
        "elements": elements,
        "links": links_out,
        "diagrams": {"d": {"name": "How to store recorded times", "folder": "ex", "nodes": nodes, "links": {}}},
        "partOf": example,
    }


TEMPLATES = {"ibis": ibis}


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
