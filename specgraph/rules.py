"""Rules about WHO may change WHAT, checked on the difference between two
model states. The same check runs when an operation is applied, before a
commit, and when auditing history (REQ-LCK-05, REQ-CHK-03) - so bypassing the
UI does not bypass the rules.
"""
from .model import COLLECTIONS
from . import validate as V

GATE_NAMES = 10        # violators named in one refusal (ADR-047 §2)


def lock_owner(model, folder_id):
    """Owner of the nearest lock on the folder or its ancestors, else None."""
    seen = set()
    folders = model.get("folders", {})
    while folder_id is not None and folder_id in folders and folder_id not in seen:
        seen.add(folder_id)
        lock = folders[folder_id].get("lock")
        if lock:
            return lock.get("owner")
        folder_id = folders[folder_id].get("parent")
    return None


def effective_locks(model):
    """{folder_id: {owner, reason, at, from}} for every folder under a lock."""
    out = {}
    for fid in model.get("folders", {}):
        cur, seen = fid, set()
        while cur is not None and cur in model["folders"] and cur not in seen:
            seen.add(cur)
            lock = model["folders"][cur].get("lock")
            if lock:
                out[fid] = dict(lock, **{"from": cur})
                break
            cur = model["folders"][cur].get("parent")
    return out


def home_folder(model, coll, id_):
    """The folder whose lock protects an item. A link is protected with its source."""
    item = model.get(coll, {}).get(id_)
    if item is None:
        return None
    if coll == "folders":
        return id_
    if coll == "links":
        src = model["elements"].get(item.get("source"))
        return src.get("folder") if src else None
    return item.get("folder")


def _name(model, coll, id_):
    item = model.get(coll, {}).get(id_) or {}
    return "%s '%s'" % (coll[:-1], item.get("label") or item.get("name") or item.get("topic") or id_[:8])


def changed_items(old, new):
    out = set()
    for coll in COLLECTIONS:
        a, b = old.get(coll, {}), new.get(coll, {})
        for id_ in set(a) | set(b):
            x, y = a.get(id_), b.get(id_)
            if coll == "elements" and isinstance(x, dict) and isinstance(y, dict) and "modified" not in x:
                y = {k: v for k, v in y.items() if k != "modified"}  # format upgrade, not a change
            if x != y:
                out.add((coll, id_))
    return out


def _but(item, key):
    return {k: v for k, v in item.items() if k != key}


def _descendants(model, fid):
    out, todo = [], [fid]
    while todo:
        cur = todo.pop()
        for k, f in model["folders"].items():
            if f.get("parent") == cur and k not in out:
                out.append(k)
                todo.append(k)
    return out


def check_change(olds, new, actor):
    """Violations for moving from state(s) `olds` to `new`, done by `actor`.

    `olds` has one entry normally and several for a merge commit. An item that
    equals its value in any parent is not attributed to the actor.
    """
    olds = [o for o in olds if o is not None]
    if not olds:
        return []
    changed = set.intersection(*[changed_items(o, new) for o in olds])
    users_changed = all(o.get("users") != new.get("users") for o in olds)
    out = []
    for old in olds:
        admin = (old.get("users", {}).get(actor) or {}).get("role") == "admin"
        if users_changed and not admin:
            out.append("only an administrator may change users (changed by %s)" % actor)
        for coll, id_ in sorted(changed):
            before, after = old.get(coll, {}).get(id_), new.get(coll, {}).get(id_)
            lock_only = False
            order_only = bool(coll == "folders" and before and after and _but(before, "order") == _but(after, "order"))
            if coll == "folders" and before and after:
                l0, l1 = before.get("lock"), after.get("lock")
                if l0 != l1:
                    lock_only = _but(before, "lock") == _but(after, "lock")
                    if l1 and l1.get("owner") != actor:
                        out.append("%s: a lock can only be taken for yourself (%s set owner %s)" % (
                            _name(new, coll, id_), actor, l1.get("owner")))
                    if l0 and l1 and l0.get("owner") != actor:
                        out.append("%s: locked by %s; unlock it first (attempt by %s)" % (
                            _name(old, coll, id_), l0.get("owner"), actor))
                    if l1 and not l0:
                        for sub in _descendants(old, id_):
                            sl = old["folders"][sub].get("lock")
                            if sl and sl.get("owner") != actor:
                                out.append("%s: contains a folder locked by %s" % (
                                    _name(old, coll, id_), sl.get("owner")))
                    if lock_only and l0 and (not l1 or l0.get("owner") == actor):
                        continue  # anyone may clear a lock (ADR-022); it is a "someone works here" mark
            if coll == "links" and after and (before is None or before.get("target") != after.get("target")):
                tgt = new.get("elements", {}).get(after.get("target"))
                owner = lock_owner(_with_old_locks(old, new), tgt.get("folder")) if tgt else None
                if owner and owner != actor:
                    out.append("%s points to an element in a folder locked by %s (change by %s)" % (
                        _name(new, coll, id_), owner, actor))
            for state, item in ((old, before), (new, after)):
                if item is None:
                    continue
                home = home_folder(state, coll, id_)
                if state is old and lock_only:
                    home = before.get("parent")  # own lock handled above
                if order_only:
                    home = item.get("parent")  # its place among its siblings belongs to the parent (ADR-024)
                owner = lock_owner(old if state is old else _with_old_locks(old, new), home)
                if owner and owner != actor:
                    out.append("%s is in a folder locked by %s (change by %s)" % (
                        _name(state, coll, id_), owner, actor))
                    break
    out += gate_rule_changes(olds, new, actor) + gate_violations(olds, new)
    return sorted(set(out))


def _rules(model):
    """The coverage rules of a model; {} when the configuration is not what the tool writes (`adopt` signs any content,
    and the audit must still report the other findings)."""
    cfg = model.get("config") if isinstance(model, dict) else None
    rules = cfg.get("coverageRules") if isinstance(cfg, dict) else None
    return rules if isinstance(rules, dict) else {}


def _rule(r):
    """A coverage rule as format 4 reads it (an older file has no cover or level: link and report)."""
    return dict({"cover": "link", "level": "report"}, **r) if isinstance(r, dict) else r


def _level(r):
    return r.get("level") if isinstance(r, dict) else None


def _gates(model):
    return {k for k, r in _rules(model).items()
            if isinstance(r, dict) and r.get("level") == "gate" and r.get("cover", "link") == "link"}


def gate_rule_changes(olds, new, actor):
    """ADR-047 §5: only an administrator creates, changes or deletes a rule that is a gate before or after."""
    def rules_of(m):
        return {k: _rule(r) for k, r in _rules(m).items()}
    after = rules_of(new)
    out = []
    for old in olds:
        user = (old.get("users") if isinstance(old.get("users"), dict) else {}).get(actor)
        if isinstance(user, dict) and user.get("role") == "admin":
            return []
    befores = [rules_of(o) for o in olds]
    for key in sorted(set(after).union(*befores)):
        a = after.get(key)
        if any(b.get(key) == a for b in befores):
            continue                                       # unchanged, or taken over from a parent of a merge
        if _level(a) == "gate" or any(_level(b.get(key)) == "gate" for b in befores):
            name = next((r.get("description") for r in [a] + [b.get(key) for b in befores]
                         if isinstance(r, dict) and r.get("description")), key)
            out.append("only an administrator may create, change or delete the gate rule '%s' (changed by %s)"
                       % (name, actor))
    return out


def gate_violations(olds, new):
    """ADR-047 §2: a change may not add a violation of a gate rule (a link rule at level gate) that no state before
    it has. The rule's own change is no excuse: turning a gate on, or making one stricter, while elements break it is
    refused with their names."""
    gates = _gates(new)
    if not gates:
        return []
    before = set()
    for old in olds:
        g = _gates(old)
        before |= {(rk, eid) for rk, eid, _m in V.coverage_violations(old) if rk in g}
    added = {}
    for rk, eid, _m in V.coverage_violations(new):
        if rk in gates and (rk, eid) not in before:
            added.setdefault(rk, []).append(eid)
    out = []
    for rk, eids in sorted(added.items()):
        rule = _rules(new)[rk]
        name = rule.get("description") or rk
        els = new.get("elements", {})
        names = sorted((els.get(e) or {}).get("label") or e[:8] for e in eids)
        shown = ", ".join(names[:GATE_NAMES]) + (" (+%d more)" % (len(names) - GATE_NAMES) if len(names) > GATE_NAMES else "")
        changed = any(_rule(_rules(o).get(rk)) != _rule(rule) for o in olds)
        if changed:
            out.append("the gate rule '%s' cannot be created, turned on or made stricter while elements break it: %s. "
                       "Fix them first, or keep it at level report" % (name, shown))
        else:
            out.append("%s would break the gate rule '%s': add the covering link first, then remove the old one or "
                       "change the status, type or field" % (shown, name))
    return out


def _with_old_locks(old, new):
    """New tree structure, but locks as they were before the change, plus new
    folders. Stops someone escaping a lock by unlocking in the same change."""
    folders = {}
    for fid, f in new.get("folders", {}).items():
        prev = old.get("folders", {}).get(fid)
        folders[fid] = dict(f, lock=prev.get("lock") if prev else f.get("lock"))
    return {"folders": folders}
