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
    """The path of a template: the id of a bundled template, or a file path.

    A bundled id wins over a file of the same name in the current folder, so that a repository cannot put its own file
    in place of a bundled template (point 40); such a file is named by its path, ./ibis."""
    if ID.match(ref) and os.path.isfile(os.path.join(BUNDLED_DIR, ref + SUFFIX)):
        return os.path.join(BUNDLED_DIR, ref + SUFFIX), True
    if os.path.isfile(ref):
        return ref, False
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
    except (ValueError, RecursionError) as exc:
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
    diagrams = t.get("diagrams", {})

    def same(coll, lid, what, other_coll, other):
        if isinstance(other, str) and other in t.get(other_coll, {}) and                 part_of(t, coll, lid) != part_of(t, other_coll, other):
            out.append("%s %r is in part %r but its %s %r is in part %r" % (
                coll[:-1], lid, part_of(t, coll, lid), what, other, part_of(t, other_coll, other)))
    for lid, d in diagrams.items():               # a folder may hold items of several parts (imported on need)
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
    if model is not None:                     # what each rule would report after the default import (ADR-048 §5)
        counts = rule_counts(t, model)
        for entry in rules:
            entry["violationsAfterImport"] = counts[entry["key"]]
    return {"template": {k: h[k] for k in ("id", "name", "description", "kind", "howTo")},
            "parts": parts(t), "rules": rules, "config": clashes(t, model) if model is not None else None}


# -- the import (ADR-048 §3-5): one batch of existing operations -------------------------------------------

CONFIG_ORDER = ("statuses", "stereotypes", "linkTypes", "coverageRules")   # an entry refers only to kinds before it
DEFAULT_PARTS = ("schema", "content")


def parse_maps(t, maps):
    """{(kind, key): other} from KEY=OTHER or kind.KEY=OTHER."""
    cfg, out = _config(t), {}
    for m in maps or ():
        if not isinstance(m, str) or m.count("=") != 1:
            raise TemplateError("--map %r: write KEY=OTHER or kind.KEY=OTHER" % m)
        left, other = (s.strip() for s in m.split("="))
        if not V.KEY.match(other):
            raise TemplateError("--map %r: %r is not a valid key" % (m, other))
        kind, _, key = left.rpartition(".")
        if kind:
            if kind not in CONFIG_KINDS or key not in cfg[kind]:
                raise TemplateError("--map %r: the template has no %s entry %r" % (m, kind, key))
            kinds = [kind]
        else:
            kinds = [k for k in CONFIG_KINDS if key in cfg[k]]
            if not kinds:
                raise TemplateError("--map %r: the template has no configuration entry %r" % (m, key))
            if len(kinds) > 1:
                raise TemplateError("--map %r: %r is a key of %s; write kind.KEY=OTHER" % (m, key, " and ".join(kinds)))
        if (kinds[0], key) in out:
            raise TemplateError("--map %r: %s.%s is mapped twice" % (m, kinds[0], key))
        out[(kinds[0], key)] = other
    for kind in CONFIG_KINDS:
        targets = [o for (k, _), o in out.items() if k == kind]
        unmapped = [key for key in cfg[kind] if (kind, key) not in out]
        for o in set(targets):
            if targets.count(o) > 1 or o in unmapped:
                raise TemplateError("--map: two %s of the template would become %r" % (kind, o))
    return out


def find_folder(model, ref):
    """A folder of the model by id or by its path of names ('Decisions/Model')."""
    folders = model["folders"]
    if ref in folders:
        return ref
    found = []
    for fid in folders:
        names, cur = [], fid
        while cur is not None and cur in folders and len(names) <= len(folders):
            names.append(folders[cur]["name"])
            cur = folders[cur].get("parent")
        if "/".join(reversed(names)) == ref:
            found.append(fid)
    if len(found) != 1:
        raise TemplateError("--into %r: %s" % (ref, "no such folder (give its id or path)" if not found
                                                else "several folders have this path; give its id"))
    return found[0]


def _remap(kind, value, key_of):
    """A configuration entry with the keys it refers to replaced by their keys in the model."""
    v = copy.deepcopy(value)
    if kind == "stereotypes" and isinstance(v.get("statuses"), list):
        v["statuses"] = [key_of("statuses", s) for s in v["statuses"]]
    if kind == "linkTypes":
        for end in ("sources", "targets"):
            if isinstance(v.get(end), list):
                v[end] = [key_of("stereotypes", s) for s in v[end]]
    if kind == "coverageRules":
        for k, ref in (("stereotype", "stereotypes"), ("other", "stereotypes"), ("linkType", "linkTypes")):
            if v.get(k) is not None:
                v[k] = key_of(ref, v[k])
        if isinstance(v.get("statuses"), list):
            v["statuses"] = [key_of("statuses", s) for s in v["statuses"]]
    return v


def build(t, model, parts=None, rules=None, into=None, maps=None):
    """(operations, report): the import of a checked template into `model` as one batch (ADR-048).

    The batch holds only existing operations; "$N" refers to what operation N created. Nothing is written here."""
    declared = t["template"]["parts"]
    parts = [p for p in DEFAULT_PARTS if p in declared] if parts is None else list(parts)
    for p in parts:
        if p not in declared:
            raise TemplateError("the template has no part %r (it has: %s)" % (p, ", ".join(sorted(declared))))
    chosen = set(parts)
    cfg = _config(t)
    rules = list(rules or ())
    for r in rules:
        if r not in cfg["coverageRules"]:
            raise TemplateError("the template has no coverage rule %r (it has: %s)" % (
                r, ", ".join(sorted(cfg["coverageRules"])) or "none"))
    mapping = parse_maps(t, maps)
    key_of = lambda kind, key: mapping.get((kind, key), key)
    have = model["config"]
    ops, report = [], {"template": t["template"]["id"], "parts": sorted(chosen), "rules": sorted(rules),
                       "config": {k: {} for k in CONFIG_KINDS}, "created": {c: 0 for c in COLLECTIONS},
                       "leftOut": []}
    available = {k: set(have.get(k) or {}) for k in CONFIG_KINDS}

    # configuration: reuse an existing key as it is, create a missing one under its key
    for kind in CONFIG_ORDER:
        for key in sorted(cfg[kind]):
            if kind == "coverageRules" and key not in rules:
                continue
            if kind != "coverageRules" and part_of(t, kind, key) not in chosen:
                continue
            final = key_of(kind, key)
            value = _remap(kind, cfg[kind][key], key_of)
            name = final if final == key else "%s (as %s)" % (key, final)
            if final in have.get(kind, {}):
                a, b = _without_retired(value), _without_retired(have[kind][final])
                diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) if isinstance(b, dict) else ["entry"]
                report["config"][kind][name] = "reused" + (", differs: " + ", ".join(diff) if diff else "")
            else:
                ops.append({"op": "config.put", "args": {"kind": kind, "key": final, "value": value, "new": True}})
                report["config"][kind][name] = "new"
                available[kind].add(final)
    report["config"] = {k: v for k, v in report["config"].items() if v}

    # the folder the template goes into
    if into is None:
        ops.append({"op": "folder.create", "args": {"name": t["template"]["name"], "parent": None}})
        root = "$%d" % (len(ops) - 1)
        report["into"] = "a new top-level folder %r" % t["template"]["name"]
    else:
        root = find_folder(model, into)
        report["into"] = root
    new = {}                                                     # local id -> "$N"

    def created(coll, lid, op):
        ops.append(op)
        new[lid] = "$%d" % (len(ops) - 1)
        report["created"][coll] += 1

    def left_out(coll, lid, why):
        report["leftOut"].append("%s %s: %s" % (coll[:-1], lid, why))

    take = lambda coll: [lid for lid in sorted(t.get(coll) or {}) if part_of(t, coll, lid) in chosen]
    folders = t.get("folders") or {}
    need = set(take("folders")) | {t[c][lid].get("folder") for c in ("elements", "diagrams") for lid in take(c)}
    for lid in list(need):                       # a folder comes in when anything chosen lies in it, with its parents
        while lid in folders and folders[lid].get("parent") is not None:
            lid = folders[lid]["parent"]
            need.add(lid)
    pending = sorted(lid for lid in need if lid in folders)
    while pending:                                               # parents first
        ready = [lid for lid in pending if folders[lid].get("parent") is None or folders[lid]["parent"] in new]
        for lid in ready:
            f = folders[lid]
            created("folders", lid, {"op": "folder.create", "args": {
                "name": f["name"], "parent": root if f.get("parent") is None else new[f["parent"]]}})
        pending = [lid for lid in pending if lid not in ready]
        if not ready:
            raise TemplateError("the folders %s have no way to the top" % ", ".join(pending))
    for lid in take("elements"):
        e = t["elements"][lid]
        st, status = key_of("stereotypes", e["stereotype"]), key_of("statuses", e["status"])
        if st not in available["stereotypes"]:
            left_out("elements", lid, "its type %s is not imported" % e["stereotype"])
            continue
        if status not in available["statuses"]:
            left_out("elements", lid, "its status %s is not imported" % e["status"])
            continue
        created("elements", lid, {"op": "element.create", "args": {
            "stereotype": st, "status": status, "topic": e["topic"], "notes": e.get("notes", ""),
            "folder": new[e["folder"]], "fields": copy.deepcopy(e.get("fields") or {})}})
    for lid in take("links"):
        l = t["links"][lid]
        lt = key_of("linkTypes", l["type"])
        if lt not in available["linkTypes"]:
            left_out("links", lid, "its type %s is not imported" % l["type"])
        elif l["source"] not in new or l["target"] not in new:
            left_out("links", lid, "an end is not imported")
        else:
            created("links", lid, {"op": "link.create", "args": {
                "type": lt, "source": new[l["source"]], "target": new[l["target"]], "label": l.get("label", "")}})
    diagrams = take("diagrams")
    for lid in diagrams:
        d = t["diagrams"][lid]
        created("diagrams", lid, {"op": "diagram.create", "args": {"name": d["name"], "folder": new[d["folder"]]}})
        if d.get("color") is not None:
            ops.append({"op": "diagram.update", "args": {"id": new[lid], "color": d["color"]}})
    for lid in diagrams:
        d = t["diagrams"][lid]
        for eid, box in sorted((d.get("nodes") or {}).items()):
            if eid in new:
                ops.append({"op": "diagram.place", "args": dict(box, diagram=new[lid], element=new[eid])})
        for did, box in sorted((d.get("inner") or {}).items()):
            ops.append({"op": "diagram.place", "args": dict(box, diagram=new[lid], inner=new[did])})
        for k, look in sorted((d.get("links") or {}).items()):
            if k in new:
                ops.append({"op": "diagram.link", "args": dict(look, diagram=new[lid], link=new[k])})
    return ops, report


def simulate(model, ops):
    """The model after the batch, in memory (no key, no stamp, no file); TemplateError when an operation refuses."""
    from . import ops as O
    try:
        return O.apply_ops(model, ops, "template")[0]
    except O.OpError as exc:
        raise TemplateError("the import would be refused: %s" % exc)


def rule_counts(t, model, parts=None, into=None, maps=None):
    """{rule key: violations after the import with every rule of the template, or why it cannot be imported}."""
    keys = sorted(_config(t)["coverageRules"])
    if not keys:
        return {}
    mapping = parse_maps(t, maps)
    try:
        after = simulate(model, build(t, model, parts, keys, into, maps)[0])
    except TemplateError as exc:
        return {k: str(exc) for k in keys}
    found = V.coverage_violations(after)
    return {k: sum(1 for r, _, _ in found if r == mapping.get(("coverageRules", k), k)) for k in keys}


# -- the preview (ADR-048 §6) --------------------------------------------------------------------------------

def preview_model(t):
    """The whole template, every part and rule, imported into a model that holds nothing else: no user, no stamp."""
    from .model import empty_model
    base = empty_model()
    base["config"] = {k: {} for k in CONFIG_KINDS}            # only what the template defines
    ops, _ = build(t, base, sorted(t["template"]["parts"]), sorted(_config(t)["coverageRules"]))
    return simulate(base, ops)
