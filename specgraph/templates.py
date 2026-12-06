"""Domain templates (ADR-048): files that package a way of working, read and checked in full before use.

A template has the collections of a model with short local ids, a header and parts. Nothing here writes a model:
the check, `template list` and `template show` only read. The model form of a template (`as_model`) is what the
check validates, and what the preview and the import build on.
"""
import copy
import json
import os
import re

from . import FORMAT_VERSION, validate as V
from .model import COLLECTIONS, CONFIG_KINDS

FORMAT = "specgraph-template"
BUNDLED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
SUFFIX = ".template.json"
MAX_BYTES = 20_000_000          # a template larger than this is refused before it is read
MAX_PROBLEMS = 30               # problems listed in one refusal

ID = re.compile(r"^[a-z][a-z0-9-]{0,39}$")
PART = ID
LOCAL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
KINDS = ("pattern", "knowledge", "pattern and knowledge")
HEADER = ("id", "name", "description", "kind", "parts", "howTo")
TOP = ("format", "template", "config") + COLLECTIONS + ("partOf",)
SET_BY_IMPORT = {"elements": ("modified", "label"), "folders": ("lock",)}   # never in a template: the import sets them
NOT_IN_TEMPLATE = ("users", "stamp", "conflicts", "settings", "formatVersion")
ITEM_KEYS = {"folders": ("name", "parent"),
             "elements": ("stereotype", "topic", "notes", "status", "folder", "fields"),
             "links": ("type", "source", "target", "label"),
             "diagrams": ("name", "folder", "nodes", "links", "inner", "color")}
IMPORT_TIME = "2000-01-01T00:00:00Z"     # `modified` of the model form; the import replaces it


class TemplateError(Exception):
    pass


# -- finding and reading ---------------------------------------------------------------------------------

def bundled_ids():
    try:
        names = os.listdir(BUNDLED_DIR)
    except OSError:
        return []
    return sorted(n[:-len(SUFFIX)] for n in names if n.endswith(SUFFIX) and os.path.isfile(os.path.join(BUNDLED_DIR, n)))


def find(ref):
    """The path of a template: a file path, or the id of a bundled template."""
    if os.path.isfile(ref):
        return ref, False
    if ID.match(ref) and os.path.isfile(os.path.join(BUNDLED_DIR, ref + SUFFIX)):
        return os.path.join(BUNDLED_DIR, ref + SUFFIX), True
    ids = bundled_ids()
    raise TemplateError("no template %r: give the path of a template file%s" % (
        ref, ", or one of: " + ", ".join(ids) if ids else ""))


def read(path):
    """The parsed JSON of a template file, unchecked."""
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise TemplateError("cannot read %s: %s" % (path, exc))
    if size > MAX_BYTES:
        raise TemplateError("%s is larger than %d bytes, too large for a template" % (path, MAX_BYTES))
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except UnicodeDecodeError:
        raise TemplateError("%s is not UTF-8 text" % path)
    except OSError as exc:
        raise TemplateError("cannot read %s: %s" % (path, exc))
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise TemplateError("%s is not valid JSON: %s" % (path, exc))
    if not isinstance(data, dict):
        raise TemplateError("%s: a template must be an object" % path)
    return data


def load(ref):
    """A checked template, by path or bundled id; TemplateError lists every problem found."""
    path, is_bundled = find(ref)
    t = read(path)
    problems = check(t)
    if not problems and is_bundled and t["template"]["id"] + SUFFIX != os.path.basename(path):
        problems = ["the bundled template %r must have the file name %s" % (t["template"]["id"],
                                                                            t["template"]["id"] + SUFFIX)]
    if problems:
        shown = problems[:MAX_PROBLEMS]
        more = " (+%d more)" % (len(problems) - len(shown)) if len(problems) > len(shown) else ""
        raise TemplateError("%s is not a valid template:\n  - %s%s" % (path, "\n  - ".join(shown), more))
    return t


# -- the check ---------------------------------------------------------------------------------------------

def _config(t):
    cfg = t.get("config") or {}
    return {k: cfg.get(k) or {} for k in CONFIG_KINDS}


def part_of(t, kind, key):
    """The part of a configuration entry (kind in CONFIG_KINDS) or an item (kind in COLLECTIONS)."""
    where = t.get("partOf") or {}
    if kind in CONFIG_KINDS:
        return where.get("%s.%s" % (kind, key), "rules" if kind == "coverageRules" else "schema")
    return where.get(key, "content")


def _text(v, max_len, empty=True):
    return isinstance(v, str) and len(v) <= max_len and (empty or v.strip() != "")


def _structure(t):
    """(fatal, other): fatal problems stop the check; the others are listed with what the deeper checks find."""
    out, other = [], []
    for k in t:
        if k in NOT_IN_TEMPLATE:
            out.append("'%s' is not allowed in a template (the import makes its own)" % k)
        elif k not in TOP:
            out.append("unknown key %r at the top of the template" % k)
    if t.get("format") != FORMAT:
        out.append("format must be %r" % FORMAT)
    h = t.get("template")
    if not isinstance(h, dict):
        return out + ["'template' must be an object holding the header"], other
    for k in h:
        if k not in HEADER:
            out.append("unknown key %r in the header" % k)
    if not (isinstance(h.get("id"), str) and ID.match(h["id"])):
        out.append("template id must be lowercase letters, digits and '-', starting with a letter (at most 40)")
    if not _text(h.get("name"), 200, empty=False):
        out.append("the header needs a name (at most 200 characters)")
    if not _text(h.get("description"), 2000):
        out.append("the header's description must be text of at most 2000 characters")
    if h.get("kind") not in KINDS:
        out.append("the header's kind must be one of: %s" % ", ".join(KINDS))
    if not _text(h.get("howTo"), 20000):
        out.append("the header's howTo must be text of at most 20000 characters")
    parts = h.get("parts")
    if not isinstance(parts, dict) or not parts:
        out.append("the header's parts must name at least one part with its description")
    else:
        for p, d in parts.items():
            if not PART.match(p) or not _text(d, 500):
                out.append("part %r needs a lowercase name and a description of at most 500 characters" % p)
    cfg = t.get("config", {})
    if not isinstance(cfg, dict) or any(k not in CONFIG_KINDS or not isinstance(v, dict) for k, v in cfg.items()):
        out.append("config may only hold objects named %s" % ", ".join(CONFIG_KINDS))
    seen = {}
    for coll in COLLECTIONS:
        items = t.get(coll, {})
        if not isinstance(items, dict):
            out.append("%s must be an object" % coll)
            continue
        for lid, item in items.items():
            if not LOCAL.match(lid):
                out.append("local id %r in %s must be letters, digits, '_' and '-' (at most 64)" % (lid, coll))
            if lid in seen:
                other.append("local id %r is used twice (%s and %s)" % (lid, seen[lid], coll))
            seen[lid] = coll
            if not isinstance(item, dict):
                out.append("%s %r must be an object" % (coll[:-1], lid))
                continue
            for k in item:
                if k in SET_BY_IMPORT.get(coll, ()):
                    other.append("%s %r: '%s' is not allowed in a template (the import sets it)" % (coll[:-1], lid, k))
                elif k not in ITEM_KEYS[coll]:
                    other.append("%s %r: unknown key %r" % (coll[:-1], lid, k))
    where = t.get("partOf", {})
    if not isinstance(where, dict) or not all(isinstance(v, str) for v in where.values()):
        out.append("partOf must map names to parts")
    return out, other


def _parts_problems(t):
    out = []
    cfg, declared = _config(t), set(t["template"]["parts"])
    known = {"%s.%s" % (k, key) for k in CONFIG_KINDS for key in cfg[k]} | {
        lid for coll in COLLECTIONS for lid in t.get(coll, {})}
    for name, part in (t.get("partOf") or {}).items():
        if name not in known:
            out.append("partOf names %r, which is neither a local id nor a configuration entry ('kind.KEY')" % name)
        if part not in declared:
            out.append("partOf puts %r in part %r, but part %r is not declared in the header" % (name, part, part))
    for key in cfg["coverageRules"]:
        if part_of(t, "coverageRules", key) != "rules":
            out.append("coverage rule %r belongs to part 'rules'" % key)
    used = {part_of(t, k, key) for k in CONFIG_KINDS for key in cfg[k]} | {
        part_of(t, coll, lid) for coll in COLLECTIONS for lid in t.get(coll, {})}
    for p in sorted(declared - used):
        out.append("part %r holds nothing" % p)
    for p in sorted(used - declared):
        if p not in (t.get("partOf") or {}).values():
            out.append("part %r is used but not declared in the header" % p)
    folders, diagrams = t.get("folders", {}), t.get("diagrams", {})

    def same(coll, lid, what, other_coll, other):
        if isinstance(other, str) and other in t.get(other_coll, {}) and                 part_of(t, coll, lid) != part_of(t, other_coll, other):
            out.append("%s %r is in part %r but its %s %r is in part %r" % (
                coll[:-1], lid, part_of(t, coll, lid), what, other, part_of(t, other_coll, other)))
    for lid, f in folders.items():
        same("folders", lid, "parent", "folders", f.get("parent"))
    for lid, e in t.get("elements", {}).items():
        same("elements", lid, "folder", "folders", e.get("folder"))
    for lid, d in diagrams.items():
        same("diagrams", lid, "folder", "folders", d.get("folder"))
        for eid in d["nodes"] if isinstance(d.get("nodes"), dict) else ():
            same("diagrams", lid, "element", "elements", eid)
        for other in (d.get("inner") or {}) if isinstance(d.get("inner"), dict) else ():
            same("diagrams", lid, "inner diagram", "diagrams", other)
    return out


def check(t):
    """Every problem of a template, as text; [] when it can be used."""
    fatal, out = _structure(t)
    if fatal:
        return fatal + out
    cfg = _config(t)
    for kind in CONFIG_KINDS:
        for key, rule in cfg[kind].items():
            if kind == "coverageRules" and isinstance(rule, dict):
                if rule.get("cover") != "link":
                    out.append("coverage rule %r: a template's rules are covered by a link (cover 'link')" % key)
                if rule.get("level") != "report":
                    out.append("coverage rule %r: a template's rule is at level 'report', never a gate" % key)
    out += _parts_problems(t)
    for p in V.validate(as_model(t)):
        if p["level"] == "error":
            out.append(p["message"])
    return out


# -- the model form ----------------------------------------------------------------------------------------

def as_model(t):
    """The template as a model with its local ids, no users and no stamp: what the check validates."""
    m = {"format": "specgraph-model", "formatVersion": FORMAT_VERSION, "settings": {}, "users": {},
         "config": copy.deepcopy(_config(t))}
    for coll in COLLECTIONS:
        m[coll] = copy.deepcopy(t.get(coll) or {})
    for e in m["elements"].values():
        if isinstance(e, dict):
            e.setdefault("notes", "")
            e.setdefault("fields", {})
            e["modified"] = {"at": IMPORT_TIME, "by": "template"}
    for l in m["links"].values():
        if isinstance(l, dict):
            l.setdefault("label", "")
    for d in m["diagrams"].values():
        if isinstance(d, dict):
            d.setdefault("links", {})
    return m


# -- what list and show report -----------------------------------------------------------------------------

def parts(t):
    """{part: {description, config, folders, elements, links, diagrams}} counts per declared part."""
    out = {p: dict(description=d, config=0, **{c: 0 for c in COLLECTIONS}) for p, d in t["template"]["parts"].items()}
    cfg = _config(t)
    for kind in CONFIG_KINDS:
        for key in cfg[kind]:
            out[part_of(t, kind, key)]["config"] += 1
    for coll in COLLECTIONS:
        for lid in t.get(coll, {}):
            out[part_of(t, coll, lid)][coll] += 1
    return out


def bundled():
    """One entry per bundled template: id, name, kind, description and parts, or the error that stops it."""
    out = []
    for tid in bundled_ids():
        try:
            h = load(tid)["template"]
            out.append({"id": tid, "name": h["name"], "kind": h["kind"], "description": h["description"],
                        "parts": sorted(h["parts"])})
        except TemplateError as exc:
            out.append({"id": tid, "error": str(exc)})
    return out


def _without_retired(v):
    return {k: x for k, x in v.items() if k != "retired"} if isinstance(v, dict) else v


def clashes(t, model):
    """{kind: {key: 'new' | 'same' | 'differs: a, b'}}: each configuration entry of the template against a model."""
    cfg, out = _config(t), {}
    for kind in CONFIG_KINDS:
        have = (model.get("config") or {}).get(kind) or {}
        out[kind] = {}
        for key, value in cfg[kind].items():
            if key not in have:
                out[kind][key] = "new"
                continue
            a, b = _without_retired(value), _without_retired(have[key])
            diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) if isinstance(b, dict) else ["entry"]
            out[kind][key] = "differs: " + ", ".join(diff) if diff else "same"
    return out


def show(t, model=None):
    h = t["template"]
    rules = []
    for key, r in sorted(_config(t)["coverageRules"].items()):
        entry = {"key": key}
        entry.update({k: r.get(k) for k in ("description", "stereotype", "statuses", "linkType", "direction", "other")})
        if r.get("fields"):
            entry["fields"] = r["fields"]
        rules.append(entry)
    return {"template": {k: h[k] for k in ("id", "name", "description", "kind", "howTo")},
            "parts": parts(t), "rules": rules, "config": clashes(t, model) if model is not None else None}
