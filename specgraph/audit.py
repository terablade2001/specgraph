"""Checks on committed versions (REQ-CHK-01/03). Used by the git hooks for
the commit being made, and by `audit` for the whole branch history, so a
bypassed hook is still found afterwards."""
import json
import os

from . import ai as AI, gitio, hooks, model as M, rules, stamp as S, validate as V
from .store import Store


def check_version(new_text, parent_texts):
    """Findings for one version of the file given its parent version(s).
    Returns (findings, notes): findings are rule breaks, notes are information."""
    findings, notes = [], []
    try:
        new = M.parse(new_text)
    except M.ModelError as exc:
        return ["unreadable model: %s" % exc], notes
    parents = []
    for t in parent_texts:
        if t is None:
            continue
        try:
            parents.append(M.parse(t))
        except M.ModelError:
            notes.append("a parent version is unreadable; comparison skipped for it")
    if any(M.canonical(p) == M.canonical(new) for p in parents):
        return findings, notes
    st = new.get("stamp") or {}
    actor = st.get("user")
    if parents:
        trusted = {}
        for p in parents:
            trusted.update(p.get("users", {}))
    else:
        trusted = new.get("users", {})
        notes.append("first version of the model: user list is trusted as-is (bootstrap)")
    problems = S.check_integrity(new, trusted)
    findings += ["integrity: " + p for p in problems]
    if st.get("op") == "adopt":
        notes.append("outside change adopted by %s at %s" % (actor, st.get("at")))
    if not problems:
        findings += ["rule: " + v for v in rules.check_change(parents, new, actor)]
    findings += ["invalid: " + e["message"] for e in V.errors(new)]
    return findings, notes


def _unlogged_deletes(store, head_text, staged_text):
    """ADR-018: an element may only leave the model together with its line in the log."""
    try:
        gone = set(M.parse(head_text)["elements"]) - set(M.parse(staged_text)["elements"])
    except (M.ModelError, KeyError, TypeError):
        return []
    if not gone:
        return []
    rel = M.deleted_path(gitio.rel_path(store.root, store.path))
    logged = set()
    for line in (gitio.show(store.root, ":" + rel) or "").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("event") == "deleted":
            logged.add(rec.get("id"))
    if gone - logged:
        return ["deleted: %d deleted element(s) are not recorded in the staged %s; run: git add %s"
                % (len(gone - logged), rel, rel)]
    return []


def _users(texts):
    """The users of the first readable model text (the trusted list for an AI file version)."""
    for t in texts:
        if t:
            try:
                return M.parse(t).get("users", {})
            except M.ModelError:
                continue
    return {}


def _ai_rel(store):
    return gitio.rel_path(store.root, AI.ai_path(store.path))


def check_staged_ai(store):
    """ADR-034 §8: the staged AI file against HEAD, trusted users from HEAD's model (else the staged model)."""
    rel, mrel = _ai_rel(store), gitio.rel_path(store.root, store.path)
    staged = gitio.show(store.root, ":" + rel)
    if staged is None:
        return []
    head = gitio.show(store.root, "HEAD:" + rel)
    if head == staged:
        return []
    users = _users([gitio.show(store.root, "HEAD:" + mrel), gitio.show(store.root, ":" + mrel)])
    return AI.check_version(staged, [head], users)


NOT_STAGED = "model file is not staged"


def check_staged(store):
    """Pre-commit: the staged model against HEAD. Returns (findings, notes)."""
    rel = gitio.rel_path(store.root, store.path)
    ai_findings = check_staged_ai(store)
    staged = gitio.show(store.root, ":" + rel)
    if staged is None:
        code, out = gitio.git(store.root, "ls-files", "--stage", "--", rel, check=False)
        if out.strip():
            return ["%s has unresolved git conflicts; run the 'resolve' command" % rel] + ai_findings, []
        return ai_findings, [NOT_STAGED]
    head = gitio.show(store.root, "HEAD:" + rel)
    if head == staged:
        return ai_findings, []
    findings, notes = check_version(staged, [head])
    findings += _unlogged_deletes(store, head, staged)
    return findings + ai_findings, notes


# -- every listed model (ADR-038) ------------------------------------------------------------------------

def _attributes(root, rev):
    return gitio.show(root, "%s:%s" % (rev, hooks.ATTRIBUTES))


def _store(root, rel):
    return Store(path=os.path.join(root, *rel.split("/")))


def _named(store, named):
    """Repository path of a model named with --file (an old hook, a person), as a list."""
    return [gitio.rel_path(store.root, store.path)] if named else []


def _removed_lines(root, new, parents, tracked_at):
    """Models whose line a parent's .gitattributes has and the new one has not, while they stay in git."""
    kept, gone = hooks.listed(new)[0], []
    for text in parents:
        for rel in hooks.listed(text)[0]:
            if rel not in kept and rel not in gone and \
                    gitio.git(root, "cat-file", "-e", "%s:%s" % (tracked_at, rel), check=False)[0] == 0:
                gone.append(rel)
    return ["%s: its line was removed from %s while the model is still in git, so the hooks would no longer check it. "
            "Put the line back, or stop keeping the model in git: git rm --cached %s" % (rel, hooks.ATTRIBUTES, rel)
            for rel in gone]


def check_staged_models(store, named=False):
    """Pre-commit: every listed model (staged, HEAD and the side being merged), plus a named one."""
    new = _attributes(store.root, "")
    parents = [_attributes(store.root, "HEAD"), _attributes(store.root, "MERGE_HEAD")]
    rels, wild = [], []
    for text in [new] + parents:
        paths, w = hooks.listed(text)
        rels += paths
        wild += w
    rels = list(dict.fromkeys(rels + _named(store, named))) or [gitio.rel_path(store.root, store.path)]
    findings = _removed_lines(store.root, new, parents, "")
    notes = ["%s: the line of '%s' is not one exact path, so it lists no model" % (hooks.ATTRIBUTES, w)
             for w in dict.fromkeys(wild)]
    for rel in rels:
        s = _store(store.root, rel)
        f, n = check_staged(s)
        findings += ["%s: %s" % (rel, x) for x in f]
        notes += ["%s: %s" % (rel, x) for x in n if x != NOT_STAGED]
    return findings, notes


def audit_models(store, revs, tips, named=False):
    """Audit every model listed in a commit of `revs` (rev-list arguments), in its parents or at `tips`, plus a
    named one; and the lines removed. Returns the entries of audit_history with "model" set."""
    root, rels, report = store.root, [], []
    for tip in tips:
        rels += hooks.listed(_attributes(root, tip))[0]
    _, out = gitio.git(root, "rev-list", "--topo-order", "--reverse", "--full-history", "--parents", *revs,
                       "--", hooks.ATTRIBUTES)
    for commit in [line.split()[0] for line in out.splitlines()]:
        _, parents = gitio.git(root, "show", "-s", "--format=%P", commit)     # the real ones; rev-list rewrites them
        texts = [_attributes(root, p) for p in parents.split()]
        new = _attributes(root, commit)
        for text in texts + [new]:
            rels += hooks.listed(text)[0]
        gone = _removed_lines(root, new, texts, commit)
        if gone:
            report.append(dict(_entry(root, commit), findings=gone, model=hooks.ATTRIBUTES))
    rels = list(dict.fromkeys(rels + _named(store, named))) or [gitio.rel_path(root, store.path)]
    for rel in rels:
        report += [dict(e, model=rel) for e in audit_history(_store(root, rel), revs=revs)]
    return report


def range_revs(first, last="HEAD"):
    """rev-list arguments for the commits from `first` to `last`, both included (ADR-025)."""
    return [last, "--not", first + "^@"]


def push_revs(store, remote, lines):
    """(tips, rev-list arguments) of the commits a push sends that `remote` does not have yet (ADR-025).
    `lines` are what git gives the pre-push hook: <local ref> <local sha> <remote ref> <remote sha>.
    None when the push sends no commits (only deletions)."""
    tips, known = [], []
    for line in lines:
        parts = line.split()
        if len(parts) != 4 or set(parts[1]) == {"0"}:
            continue                                   # a deleted ref sends nothing
        tips.append(parts[1])
        old = parts[3]
        if set(old) != {"0"} and gitio.git(store.root, "cat-file", "-e", old + "^{commit}", check=False)[0] == 0:
            known.append(old)
    if not tips:
        return None
    return tips, tips + ["--not"] + known + (["--remotes=%s" % remote] if remote else [])


def _entry(root, commit):
    _, meta = gitio.git(root, "show", "-s", "--format=%an <%ae>%x1f%aI%x1f%s", commit)
    author, date, subject = (meta.strip().split("\x1f") + ["", "", ""])[:3]
    return {"commit": commit, "author": author, "date": date, "subject": subject, "findings": [], "notes": []}


def audit_history(store, rev="HEAD", since=None, revs=None):
    """Walk the commits that touched the model: all of `rev`, those after `since`, or those
    selected by the rev-list arguments `revs`. Returns a list of
    {commit, author, date, subject, findings, notes}."""
    rel, airel = gitio.rel_path(store.root, store.path), _ai_rel(store)
    rng = revs or (["%s..%s" % (since, rev)] if since else [rev])
    _, out = gitio.git(store.root, "rev-list", "--topo-order", "--reverse", "--full-history",
                       "--parents", *rng, "--", rel, airel)
    report = []
    for line in out.splitlines():
        commit, *parents = line.split()
        text = gitio.show(store.root, "%s:%s" % (commit, rel))
        entry = _entry(store.root, commit)
        ptexts = [gitio.show(store.root, "%s:%s" % (p, rel)) for p in parents]
        if text is None:
            if any(t is not None for t in ptexts):
                entry["notes"].append("model file deleted in this commit")
        elif not parents or text not in ptexts:
            entry["findings"], entry["notes"] = check_version(text, ptexts if parents else [])
        ai_text = gitio.show(store.root, "%s:%s" % (commit, airel))
        if ai_text is not None:
            ai_parents = [gitio.show(store.root, "%s:%s" % (p, airel)) for p in parents]
            if not parents or ai_text not in ai_parents:
                entry["findings"] += AI.check_version(ai_text, ai_parents, _users(ptexts + [text]))
        if text is None and ai_text is None and not any(t is not None for t in ptexts):
            continue                                   # a merge that rev-list gives, without any version of the model
        report.append(entry)
    return report
