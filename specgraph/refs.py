"""References from code and tests to a model (ADR-046, REQ-REF-01 to 06).

A reference is a line holding the marker (the word ``specgraph`` and a colon) followed by labels or ids of
elements. The model and the code are given apart: the model is read only through its index (ADR-032), the
code is scanned from the configured paths, or from the Git index with `staged`. No language is parsed, no
link is followed, and Git is used only for local reading (no network, ADR-046 §5).
"""
import fnmatch
import json
import os
import re
import sqlite3
from datetime import datetime, timezone

from . import gitio, index as I

MARKER = "spec" + "graph:"            # written in two pieces so that this file does not hold a reference itself
SETTINGS = "specgraph-refs.json"
SETTING_KEYS = ("model", "paths", "tests", "exclude")
MAX_BYTES = 1024 * 1024               # larger files are skipped
SNIFF = 8192                          # a NUL byte in the first SNIFF bytes: binary, skipped
SKIP_DIRS = {"__pycache__", "node_modules"}
RETIRED = ("rejected", "deprecated")

_MARK = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(MARKER))
_WORD = re.compile(r"[ \t,]*([A-Za-z0-9][A-Za-z0-9_.\-]*)")   # a word starts with a letter or digit: not "-->"


class RefsError(Exception):
    """A usage or settings problem: nothing was checked."""


# -- settings (ADR-046 §4) -------------------------------------------------------------------------------

def _inside(root, rel):
    full = os.path.realpath(os.path.join(root, rel))
    base = os.path.realpath(root)
    return full == base or full.startswith(base.rstrip(os.sep) + os.sep)


def settings_from(data, root, source=SETTINGS):
    """Checked settings of a code tree from a dict: {model, paths, tests, exclude} with defaults."""
    if not isinstance(data, dict):
        raise RefsError("%s must hold a JSON object" % source)
    unknown = sorted(set(data) - set(SETTING_KEYS))
    if unknown:
        raise RefsError("%s: unknown key(s) %s; the keys are %s" % (source, ", ".join(map(repr, unknown)),
                                                                     ", ".join(SETTING_KEYS)))
    if data.get("model") is not None and not isinstance(data["model"], str):
        raise RefsError("%s: 'model' must be a path" % source)
    out = {"model": data.get("model"), "paths": ["."], "tests": ["tests"], "exclude": []}
    for key in ("paths", "tests", "exclude"):
        if key not in data:
            continue
        v = data[key]
        if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
            raise RefsError("%s: %r must be a list of paths" % (source, key))
        if key != "exclude":
            for x in v:
                if not _inside(root, x):
                    raise RefsError("%s: %r in %r is outside the code folder" % (source, x, key))
        out[key] = [x.replace("\\", "/").strip("/") or "." for x in v]
    return out


def load_settings(code_dir):
    """Settings of `code_dir` from its settings file, or the defaults when there is none."""
    path = os.path.join(code_dir, SETTINGS)
    if not os.path.isfile(path):
        return settings_from({}, code_dir)
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            data = json.loads(fh.read())
    except (OSError, ValueError, RecursionError) as exc:
        raise RefsError("cannot read %s: %s" % (path, exc))
    return settings_from(data, code_dir, path)


# -- what is scanned (ADR-046 §5) -------------------------------------------------------------------------

def _under(rel, base):
    return base == "." or rel == base or rel.startswith(base + "/")


def _matches(rel, pat):
    """A pattern like `**/generated/**` or `**/*_test.go`; `**/` also matches at the top."""
    return fnmatch.fnmatchcase(rel, pat) or (pat.startswith("**/") and fnmatch.fnmatchcase(rel, pat[3:]))


def _excluded(rel, patterns):
    return any(_matches(rel, pat) for pat in patterns)


def is_test(rel, settings):
    """A file under a `tests` folder, or matching a `tests` pattern (ADR-047 §10), is a test; any other is code."""
    return any(_matches(rel, t) if any(c in t for c in "*?[") else _under(rel, t) for t in settings["tests"])


def _hidden(rel):
    return any(part.startswith(".") or part in SKIP_DIRS for part in rel.split("/")[:-1])


def wanted(rel, settings):
    """True when the file at code-relative path `rel` is one to scan."""
    return any(_under(rel, p) for p in settings["paths"]) and not _hidden(rel) \
        and not _excluded(rel, settings["exclude"])


def _text(data):
    """The text of a file's bytes, or None when it is binary or too large."""
    if len(data) > MAX_BYTES or b"\x00" in data[:SNIFF]:
        return None
    return data.decode("utf-8", "replace")


def _link(path):
    """A symbolic link or (Windows) a junction: never followed."""
    return os.path.islink(path) or bool(getattr(os.path, "isjunction", lambda _p: False)(path))


def walk(root, settings, skipped=None):
    """(rel, text) of every file to scan under `root`. Links are never followed; binary and large files are
    counted in `skipped` (a list) and left out."""
    seen = set()
    for base in settings["paths"]:
        start = os.path.join(root, *([] if base == "." else base.split("/")))
        if _link(start):
            continue
        if os.path.isfile(start):
            found = [start]
        else:
            found = []
            for folder, dirs, files in os.walk(start, followlinks=False):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS
                                 and not _link(os.path.join(folder, d)))
                found += [os.path.join(folder, f) for f in sorted(files)]
        for path in found:
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if rel in seen or _link(path) or not wanted(rel, settings):
                continue
            seen.add(rel)
            try:
                with open(path, "rb") as fh:
                    data = fh.read(MAX_BYTES + 1)
            except OSError:
                continue
            text = _text(data)
            if text is None:
                if skipped is not None:
                    skipped.append(rel)
                continue
            yield rel, text


def staged(code_dir, settings, skipped=None):
    """(rel, text) of the staged files under `code_dir`, read from the Git index, not from disk."""
    root = gitio.repo_root(code_dir)
    if not root:
        raise RefsError("--staged needs a git repository; %s is not in one" % code_dir)
    _, out = gitio.git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    prefix = gitio.rel_path(root, code_dir)
    prefix = "" if prefix == "." else prefix + "/"
    for name in sorted(n for n in out.split("\0") if n):
        if not name.startswith(prefix):
            continue
        rel = name[len(prefix):]
        if not wanted(rel, settings):
            continue
        code, text = gitio.git(root, "show", ":" + name, check=False)
        if code != 0:
            continue
        data = text.encode("utf-8")
        if len(data) > MAX_BYTES or "\x00" in text[:SNIFF]:
            if skipped is not None:
                skipped.append(rel)
            continue
        yield rel, text


# -- reading markers (ADR-046 §1) -------------------------------------------------------------------------

def markers(text):
    """[(line number, [words])] of every marker in a text; an empty list of words is a marker without labels."""
    out = []
    if MARKER not in text:
        return out
    for n, line in enumerate(text.splitlines(), 1):
        m = _MARK.search(line)
        if not m:
            continue
        words, pos = [], m.end()
        while True:
            w = _WORD.match(line, pos)
            if not w:
                break
            word = w.group(1).rstrip(".-")
            if word:
                words.append(word)
            pos = w.end()
        out.append((n, words))
    return out


# -- the model, through its index -------------------------------------------------------------------------

def model_source(model_path):
    """Words naming the model used: its path and, when it is in Git, the commit and date (ADR-046 §3)."""
    shown = model_path
    try:
        rel = os.path.relpath(model_path)
        if not rel.startswith(".."):
            shown = rel
    except ValueError:
        pass
    shown = shown.replace(os.sep, "/")
    root = gitio.repo_root(os.path.dirname(model_path))
    if not root:
        return "%s (not in git)" % shown
    rel = gitio.rel_path(root, model_path)
    code, out = gitio.git(root, "log", "-1", "--format=%H %cs", "--", rel, check=False)
    if code != 0 or not out.strip():
        return "%s (not committed)" % shown
    commit, date = out.split()
    _, changed = gitio.git(root, "status", "--porcelain", "--", rel, check=False)
    return "%s (commit %s, %s%s)" % (shown, commit[:7], date, ", with uncommitted changes" if changed.strip() else "")


def _elements(db):
    """(elements, code rule scope): rows (id, label, status, topic) and rows (rule, cover, level, description, element)."""
    con = I._open_ro(db)
    try:
        return (con.execute("SELECT id, label, status, topic FROM elements").fetchall(),
                con.execute("SELECT r.key, r.cover, r.level, r.description, s.element FROM coverage_scope s "
                            "JOIN config_coverage_rules r ON r.key = s.rule ORDER BY r.key, s.element").fetchall(),
                con.execute("SELECT count(*) FROM config_coverage_rules WHERE cover != 'link'").fetchone()[0])
    finally:
        con.close()


NAMED_IN = {"test": "no test", "code": "no code", "marker": "no test or code"}


def gaps(scope, refs, by_id):
    """ADR-047 §4: (gate lines, report lines) for the elements of code rules that no marker of the kind names."""
    seen = {"test": set(), "code": set()}
    for eid, _w, _f, _l, kind in refs:
        if eid:
            seen[kind].add(eid)
    seen["marker"] = seen["test"] | seen["code"]
    gate, report = [], []
    for rkey, cover, level, desc, eid in scope:
        if eid in seen.get(cover, ()):
            continue
        name = (by_id.get(eid) or (eid, None))[1] or eid[:8]
        if level == "gate":
            gate.append("%s is named in %s, as coverage rule %r requires: write it, or the code is older than the "
                        "model" % (name, NAMED_IN[cover], desc or rkey))
        else:
            report.append("%s is named in %s (report): coverage rule %r" % (name, NAMED_IN[cover], desc or rkey))
    return gate, report


def broken(integrity):
    """True when the stamp is broken; False when it is fine or only could not be checked."""
    return integrity not in (None, "ok") and not integrity.startswith("the stamp signature could not be checked")


# -- the scan --------------------------------------------------------------------------------------------

def scan(model_path, code_dir, settings, only_staged=False):
    """Scan a code tree against a model. Returns {model, integrity, info, files, skipped, refs, findings, code_rules,
    gaps, reports}: refs are (element id or None, word, rel, line, kind); findings are text lines, the gaps of gate
    code rules included; reports are the gaps of report code rules (a full scan only, ADR-047). `info` is the index
    (release it with index.release)."""
    info = I.ensure(model_path)
    try:
        rows, scope, code_rules = _elements(info["path"])
    except sqlite3.Error as exc:
        I.release(info)
        raise RefsError("cannot read the index of %s: %s" % (model_path, exc))
    by_label = {r[1]: r for r in rows if r[1]}
    by_id = {r[0]: r for r in rows}
    source = model_source(model_path)
    skipped, files, refs, findings = [], 0, [], []
    reader = staged(code_dir, settings, skipped) if only_staged else walk(code_dir, settings, skipped)
    for rel, text in reader:
        files += 1
        kind = "test" if is_test(rel, settings) else "code"
        for line, words in markers(text):
            if not words:
                findings.append("%s:%d: a %s marker without labels" % (rel, line, MARKER))
            for word in words:
                row = by_label.get(word) or by_id.get(word)
                refs.append((row[0] if row else None, word, rel, line, kind))
                if not row:
                    findings.append("%s:%d: %r names no element in the model: write the specification first, "
                                    "or the model copy is older than the code" % (rel, line, word))
                elif row[2] in RETIRED:
                    findings.append("%s:%d: %r is %s: %s" % (rel, line, word, row[2], row[3]))
    gate, report = ([], []) if only_staged else gaps(scope, refs, by_id)   # --staged sees too little (ADR-047)
    findings += gate
    return {"model": source, "integrity": info.get("integrity"), "info": info, "files": files,
            "skipped": skipped, "refs": refs, "findings": findings, "code_rules": 0 if only_staged else code_rules,
            "gaps": len(gate) + len(report), "reports": report}


def write_index(info, code_dir, refs):
    """Replace code_refs and code_refs_source in the index (ADR-046 §7); not for a private copy."""
    if info.get("private"):
        return False
    root = gitio.repo_root(code_dir)
    commit = None
    if root:
        code, out = gitio.git(root, "rev-parse", "HEAD", check=False)
        commit = out.strip() if code == 0 and out.strip() else None
    con = sqlite3.connect(info["path"], isolation_level=None)
    try:
        con.execute("BEGIN")
        con.execute("DELETE FROM code_refs")
        con.execute("DELETE FROM code_refs_source")
        con.executemany("INSERT INTO code_refs VALUES (?,?,?,?,?)", refs)
        con.execute("INSERT INTO code_refs_source VALUES (?,?,?)",
                    (os.path.abspath(code_dir), commit, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
        con.execute("COMMIT")
    finally:
        con.close()
    return True
