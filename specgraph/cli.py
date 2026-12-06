"""Command line: the interface for people's terminals, git hooks and AI agents."""
import argparse
import json
import os
import re
import sys

from . import TOOL_NAME, VERSION, DEFAULT_UNDO
from . import audit as A, gitio, history as H, hooks, merge as MG, model as M
from . import ops as O, query as Q, stamp as S, templates as T, validate as V
from .store import Store, StoreError


def _plain(text):
    """Model text (labels, topics, rule descriptions, names) in a message: control characters become `?`, so a model or
    commit made by someone else cannot send escape codes to the terminal (line breaks and tabs stay)."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "?", str(text))


def _piped():
    """Text piped in: UTF-8, whatever the code page of the system."""
    try:
        return sys.stdin.buffer.read().decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise StoreError("the piped text is not UTF-8 (%s)" % exc)


def _out(obj):
    sys.stdout.write(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n")


def _resolve_id(model, ref):
    """Accept a full id, a unique id prefix, or a label."""
    els = model["elements"]
    if ref in els:
        return ref
    hits = [i for i, e in els.items() if e.get("label") == ref] or \
           [i for i in els if i.startswith(ref.lower())]
    if len(hits) != 1:
        raise StoreError("%r matches %d elements" % (ref, len(hits)))
    return hits[0]


def cmd_init(store, a):
    name = a.user or (gitio.config_get(store.root, "user.name") or "").strip().replace(" ", ".")
    store.init(name, minimal=a.minimal)
    print("created %s with administrator '%s'" % (store.path, name))
    found = store.committed()
    if found:
        rel = gitio.rel_path(store.root, store.path)
        print("%s: warning: git has an earlier version of %s with %d element(s) (commit %s); this new model replaces it. To "
              "continue the earlier one instead: git checkout %s -- %s"
              % (TOOL_NAME, rel, len(found[1].get("elements", {})), found[0][:10], found[0][:10], rel), file=sys.stderr)


def cmd_serve(store, a):
    from .server import serve
    try:
        undo = a.undo if a.undo is not None else int(os.environ.get("SPECGRAPH_UNDO") or DEFAULT_UNDO)
    except ValueError:
        raise StoreError("SPECGRAPH_UNDO must be a whole number")
    serve(store, a.port, not a.no_browser, undo, a.read_only)


def cmd_whoami(store, a):
    model = store.load()
    info = store.me(model)
    try:
        info["key"] = S.resolve_key(store.key(), model)
    except S.IdentityError:
        info["key"] = None
    _out(info)


def cmd_apply(store, a):
    text = a.ops if a.ops else _piped()
    try:
        ops = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise StoreError("operations are not valid JSON: %s" % exc)
    if isinstance(ops, dict):
        ops = [ops]
    if any(isinstance(o, dict) and o.get("op") == "element.delete" for o in ops) and not a.yes:
        model = store.load()
        for o in ops:
            if o.get("op") == "element.delete" and (o.get("args") or {}).get("id") in model["elements"]:
                _out({"confirm": "element.delete needs --yes", "usage": Q.usage(model, o["args"]["id"])})
        return 3
    if not a.yes:
        found = store.foreign_unlocks(store.load(), ops)
        if found:
            _out({"confirm": "unlocking another user's lock needs --yes", "locks": found})
            return 3
    model, results = store.apply(ops)
    _out({"ok": True, "results": results, "stamp": model["stamp"]["id"]})


def cmd_ops(store, a):
    for name in sorted(O.OPS):
        print("%-18s %s" % (name, O.OPS[name].doc))


def cmd_show(store, a):
    model = store.load()
    eid = _resolve_id(model, a.id)
    _out(dict(model["elements"][eid], id=eid, usage=Q.usage(model, eid)))


def cmd_search(store, a):
    _out(Q.search_all(store.load(), a.query, a.stereotype, a.status, a.folder, a.unused))


def cmd_trace(store, a):
    model = store.load()
    _out(Q.trace(model, _resolve_id(model, a.id), a.depth))


def cmd_impact(store, a):
    model = store.load()
    _out(Q.impact(model, _resolve_id(model, a.id)))


def cmd_matrix(store, a):
    _out(Q.matrix(store.load(), a.rows, a.cols, a.types.split(",") if a.types else None))


def cmd_history(store, a):
    model = store.load()
    _out(H.element_history(store, _resolve_id(model, a.id)))


def cmd_validate(store, a):
    model = store.load()
    problems = V.validate(model)
    for p in problems:
        print("%s [%s] %s" % (p["level"].upper(), p["code"], p["message"]))
    print("%d error(s), %d warning(s)" % (sum(p["level"] == "error" for p in problems),
                                          sum(p["level"] == "warning" for p in problems)))
    return 1 if any(p["level"] == "error" for p in problems) else 0


def cmd_index(store, a):
    from . import index as I
    try:
        info = I.build(store.path)
    except I.IndexRefused as exc:
        raise StoreError(str(exc))
    I.release(info)
    if info["private"]:
        raise StoreError("the index is in use by another process; it was not replaced. Try again.")
    del info["private"], info["built"]
    _out(info)


def _cap(value, env, default):
    """A cap of `sql`: the option, else the environment variable, else the default; 0 = no cap."""
    if value is None:
        try:
            value = int(os.environ.get(env) or default)
        except ValueError:
            raise StoreError("%s must be a whole number" % env)
    if value < 0:
        raise StoreError("%s must be 0 (no cap) or more" % env)
    return value


def _cell(v):
    """One cell of the text table: on one line, NULL visible."""
    if v is None:
        return "NULL"
    return str(v).replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")


def cmd_sql(store, a):
    from . import index as I
    if not a.schema and not a.query:
        raise StoreError('give a query, e.g. sql "SELECT count(*) FROM elements", or sql --schema')
    limit = _cap(a.limit, "SPECGRAPH_SQL_LIMIT", 50)
    width = _cap(a.width, "SPECGRAPH_SQL_WIDTH", 200)
    try:
        info = I.ensure(store.path)
    except I.IndexRefused as exc:
        raise StoreError(str(exc))
    try:
        if info.get("integrity") not in (None, "ok"):
            print("%s: warning: %s. The index shows the file as it is." % (TOOL_NAME, info["integrity"]),
                  file=sys.stderr)
        if a.schema:
            print("Index of %s (full-text search: %s). Tables and what their columns hold:"
                  % (os.path.basename(store.path), info.get("fts")))
            for table, meaning, cols in I.schema(info["path"]):
                print("%s: %s" % (table, meaning))
                for col, m in cols:
                    print("  %s: %s" % (col, m))
            return 0
        try:
            res = I.query(info["path"], a.query, limit, width)
        except I.QueryError as exc:
            raise StoreError(str(exc))
    finally:
        I.release(info)
    if a.json:
        sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
        return 0
    print(" | ".join(res["columns"]))
    for row in res["rows"]:
        print(" | ".join(_cell(v) for v in row))
    n = len(res["rows"])
    if not res["truncatedRows"]:
        print("(%d row%s)" % (n, "" if n == 1 else "s"))
    else:
        total = res["total"] if res["total"] is not None else "more than %d" % (res["totalAtLeast"] - 1)
        print("(%d of %s rows shown; refine the query or use LIMIT/OFFSET, or --limit N)" % (n, total))
    if res["truncatedCells"]:
        print("(cells longer than %d characters were cut at %d characters, marked with …; --width N, 0 = whole)"
              % (width, width))
    return 0


def _refs_place(a):
    """(model path, code folder, settings) of `refs` (ADR-046 §4): flags first, then specgraph-refs.json."""
    from . import refs as R
    code_dir = os.path.abspath(a.code) if a.code else None
    if code_dir is None:
        if not os.path.isfile(os.path.join(os.getcwd(), R.SETTINGS)):
            raise StoreError("give the code folder with --code DIR, or run where a %s is" % R.SETTINGS)
        code_dir = os.getcwd()
    if not os.path.isdir(code_dir):
        raise StoreError("the code folder %s does not exist" % code_dir)
    settings = R.load_settings(code_dir)
    if a.file:
        model = os.path.abspath(a.file)
    elif settings["model"]:
        model = os.path.normpath(os.path.join(code_dir, settings["model"]))
    else:
        model = Store().path
    return model, code_dir, settings


def cmd_template_list(store, a):
    _out(T.bundled())


def cmd_template_show(store, a):
    """Header, parts, rules and how each configuration entry meets the current model (ADR-048); reads only."""
    t = T.load(a.ref)
    try:
        model = store.load()
    except StoreError:
        model = None
    out = T.show(t, model)
    if model is None:
        out["note"] = "no model at %s: only the template is shown" % store.path
    _out(out)


def cmd_template_preview(store, a):
    """The template in a temporary, unsigned model outside the repository, opened read-only (ADR-048 §6)."""
    import shutil
    import tempfile
    from . import server
    t = T.load(a.ref)
    folder = tempfile.mkdtemp(prefix="specgraph-preview-")
    try:
        path = os.path.join(folder, t["template"]["id"] + ".preview.json")
        M.save(path, T.preview_model(t))
        print("preview of template %s (nothing of it reaches your model; removed when the viewer stops)"
              % t["template"]["id"])
        viewer = Store(path)
        viewer.preview = "template %s" % t["template"]["id"]       # its model has no stamp by design
        server.serve(viewer, a.port, not a.no_browser, 0, True)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _csv(v):
    return None if v is None else [s.strip() for s in v.split(",") if s.strip()]


def cmd_template_import(store, a):
    """One batch of existing operations, applied as one signed change (ADR-048); --dry-run only prints it."""
    t = T.load(a.ref)
    model = store.load()
    ops, report = T.build(t, model, _csv(a.parts), _csv(a.rules), a.into, a.map)
    after = T.simulate(model, ops)
    new_rules = {o["args"]["key"] for o in ops if o["op"] == "config.put" and o["args"]["kind"] == "coverageRules"}
    report["violations"] = sorted(msg for r, _, msg in V.coverage_violations(after) if r in new_rules)
    if a.dry_run:
        report["rulesOffered"] = T.rule_counts(t, model, _csv(a.parts), a.into, a.map)
        _out({"dryRun": True, "report": report, "operations": ops})
        return
    new, results = store.apply(ops, name="template.import " + t["template"]["id"])
    report["violations"] = sorted(msg for r, _, msg in V.coverage_violations(new) if r in new_rules)   # real labels
    if a.into is None:
        report["folder"] = results[next(i for i, o in enumerate(ops) if o["op"] == "folder.create")]
    _out({"ok": True, "report": report, "stamp": new["stamp"]["id"]})


def cmd_refs(store, a):
    from . import index as I, refs as R
    limit = _cap(a.limit, "SPECGRAPH_SQL_LIMIT", 50)
    width = _cap(a.width, "SPECGRAPH_SQL_WIDTH", 200)
    if a.staged and not a.check:
        raise StoreError("--staged is for --check")
    try:
        model, code_dir, settings = _refs_place(a)
        if not os.path.isfile(model):
            raise StoreError("cannot read the model %s" % model)
        res = R.scan(model, code_dir, settings, a.staged)
    except R.RefsError as exc:
        raise StoreError(str(exc))
    except I.IndexRefused as exc:
        raise StoreError(str(exc))
    try:
        integrity = res["integrity"]
        if R.broken(integrity):
            raise StoreError("%s: %s; code is not checked against a model whose stamp is broken" % (res["model"], integrity))
        if integrity not in (None, "ok"):
            print("%s: warning: %s" % (TOOL_NAME, integrity), file=sys.stderr)
        if not a.staged:
            R.write_index(res["info"], code_dir, res["refs"])
    finally:
        I.release(res["info"])

    def capped(lines, more):
        shown = lines if not limit else lines[:limit]
        for line in shown:
            line = re.sub(r"[\x00-\x1f\x7f]", "?", line)        # a file name cannot send escape codes to the terminal
            print(line[:width] + "…" if width and len(line) > width else line)
        if len(shown) < len(lines):
            print("+%d more: %s" % (len(lines) - len(shown), more))

    if a.element:
        word = a.element
        ids = {r[0] for r in res["refs"] if r[0] and (r[1] == word or r[0] == word)}
        if not ids:
            con = I._open_ro(I.index_path(model))
            try:
                hit = con.execute("SELECT id FROM elements WHERE label = ? OR id = ?", (word, word)).fetchone()
            finally:
                con.close()
            if not hit:
                raise StoreError("%r names no element in %s" % (word, res["model"]))
            ids = {hit[0]}
        lines = ["%s:%d  %s" % (r[2], r[3], r[4]) for r in res["refs"] if r[0] in ids]
        capped(lines, 'sg.py sql "SELECT file, line, kind FROM code_refs WHERE element = ..."')
        print("(%d reference(s) in %s)" % (len(lines), res["model"]))
        return 0
    if a.check:
        capped(res["findings"] + res["reports"], 'sg.py sql "SELECT * FROM code_refs WHERE element IS NULL"'
               if not a.staged else "run with --limit 0")
        if res["findings"]:
            print("%d finding(s) in the code, against %s" % (len(res["findings"]), res["model"]))
            return 1
        if res["reports"]:
            print("ok; %d gap(s) of coverage rules at level report" % len(res["reports"]))
        elif not a.staged:
            print("ok")
        return 0
    tests = sum(r[4] == "test" for r in res["refs"])
    print("model: %s" % res["model"])
    print("code: %s: %d files scanned, %d skipped (binary or over 1 MB)" % (code_dir.replace(os.sep, "/"), res["files"],
                                                                         len(res["skipped"])))
    print("%d reference(s): %d in tests, %d in code; %d element(s) mentioned; %d finding(s)%s" % (
        len(res["refs"]), tests, len(res["refs"]) - tests, len({r[0] for r in res["refs"] if r[0]}),
        len(res["findings"]), " (refs --check lists them)" if res["findings"] else ""))
    if res["code_rules"]:
        print("%d gap(s) of coverage rules on code (refs --check lists them)" % res["gaps"])
    return 0


def cmd_ai_apply(store, a):
    from . import ai as AI
    if a.ops_file:
        with open(a.ops_file, "r", encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = a.ops if a.ops else _piped()
    try:
        ops = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise StoreError("operations are not valid JSON: %s" % exc)
    if isinstance(ops, dict):
        ops = [ops]
    new, results = AI.AIStore(store).apply(ops, a.model)
    _out({"ok": True, "results": results, "stamp": (new.get("stamp") or {}).get("id")})


def cmd_ai_todo(store, a):
    from . import ai as AI
    try:
        if a.vocab:
            p = AI.AIStore(store).vocab_packet(samples=a.samples, terms=a.terms)
        else:
            p = AI.AIStore(store).todo(limit=a.limit, all_=a.all, label_new=a.label_new)
    except AI.AIError as exc:
        raise StoreError(str(exc))
    text = AI.dump_packet(p)
    if not a.out:
        sys.stdout.write(text)
        return 0
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    n = len(p.get("elements", p.get("samples", [])))
    print("%d %s written to %s (%d lines)%s" % (
        n, "sample(s)" if a.vocab else "element(s)", a.out, text.count("\n"),
        "" if a.vocab else "; %d more remain" % p["remaining"]))
    return 0


def cmd_ai_merge_driver(store, a):
    from . import ai as AI
    if not a.path:                           # configured by an older install-hooks: which model is it? (ADR-038)
        raise StoreError("the AI merge driver of this clone is outdated; run 'install-hooks', then merge again")
    root = gitio.repo_root(os.getcwd())
    rel = AI.model_of(root, a.path) if root else None
    if rel is None:
        raise StoreError("no model listed in %s has the AI file %s" % (hooks.ATTRIBUTES, a.path))
    of = Store(path=os.path.join(root, *rel.split("/")))
    try:
        texts = []
        for p in (a.base, a.ours, a.theirs):
            with open(p, "r", encoding="utf-8") as fh:
                texts.append(fh.read())
        merged, conflicts = AI.merge_texts(texts[0], texts[1], texts[2], AI.merge_users(of), store.key())
    except (M.ModelError, S.IdentityError, OSError) as exc:
        print("%s: cannot merge the AI file: %s" % (TOOL_NAME, exc), file=sys.stderr)
        return 2
    M.save(a.ours, merged)
    return _ai_conflicts(conflicts)


def _ai_conflicts(conflicts):
    for c in conflicts:
        print("%s: AI CONFLICT at %s: both sides changed it with the same vocabulary version; ours is kept"
              % (TOOL_NAME, "/".join(c["path"])), file=sys.stderr)
    if conflicts:
        print("%s: an administrator settles it with 'ai apply' (ai.vocab.update / ai.rule.set), then git add"
              % TOOL_NAME, file=sys.stderr)
        return 1
    return 0


def cmd_ai_resolve(store, a):
    from . import ai as AI
    if not store.root:
        raise StoreError("not inside a git repository")
    conflicts = AI.resolve_from_index(store)
    print("AI file rebuilt from both sides")
    return _ai_conflicts(conflicts)


def cmd_ai_review(store, a):
    from . import ai as AI
    try:
        p = AI.AIStore(store).review(label=a.label, limit=a.limit)
    except AI.AIError as exc:
        raise StoreError(str(exc))
    text = AI.dump_packet(p)
    if not a.out:
        sys.stdout.write(text)
        return 0
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("%d concept(s), %d element(s) written to %s; %d more element(s) in other packets" % (
        len(p["concepts"]), len(p["elements"]), a.out, p["remaining"]))
    return 0


def cmd_ai_status(store, a):
    from . import ai as AI
    _out(AI.AIStore(store).status())


def cmd_ai_ops(store, a):
    from . import ai as AI
    for name in sorted(AI.OPS):
        print("%-18s %s%s" % (name, "(admin) " if AI.OPS[name].admin else "", AI.OPS[name].doc))


def cmd_check(store, a):
    """validation + integrity + locks + identity, for the hooks."""
    if a.staged:
        if not store.root:
            raise StoreError("not inside a git repository")
        findings, notes = A.check_staged_models(store, named=bool(a.file))
    else:
        with open(store.path, "r", encoding="utf-8") as fh:
            text = fh.read()
        head = gitio.show(store.root, "HEAD:" + gitio.rel_path(store.root, store.path)) if store.root else None
        findings, notes = A.check_version(text, [head])
    for n in notes:
        print("note: " + _plain(n))
    for f in findings:
        print("%s: %s" % (TOOL_NAME, _plain(f)), file=sys.stderr)
    if findings:
        print("%s: %d problem(s); nothing was committed" % (TOOL_NAME, len(findings)), file=sys.stderr)
        return 1
    if not a.staged:
        print("ok")
    return 0


def cmd_audit(store, a):
    if not store.root:
        raise StoreError("not inside a git repository")
    if a.push is not None:
        pushed = A.push_revs(store, a.push, sys.stdin.read().splitlines())
        if pushed is None:
            return 0
        report = A.audit_models(store, pushed[1], pushed[0], named=bool(a.file))
    else:
        if len(a.commits) > 2:
            raise StoreError("audit takes at most two commits: <from> [<to>]")
        last = a.commits[-1] if len(a.commits) == 2 else "HEAD" if a.commits else a.rev
        if a.commits:
            revs = A.range_revs(*a.commits)
        else:
            revs = ["%s..%s" % (a.since, a.rev)] if a.since else [a.rev]
        report = A.audit_models(store, revs, [last], named=bool(a.file)) if a.all else A.audit_history(store, revs=revs)
    bad = 0
    for e in report:
        if e["findings"]:
            bad += 1
        if a.quiet and not e["findings"]:
            continue
        print(_plain("%s %s %s  %s%s" % ("FAIL" if e["findings"] else "ok  ", e["commit"][:10], e["date"][:10], e["author"],
                                         "  " + e["model"] if "model" in e else "")))
        for f in e["findings"]:
            print("      " + _plain(f))
        for n in e["notes"]:
            print("      note: " + _plain(n))
    if not a.quiet or bad:
        print("%d commit(s) checked, %d with findings" % (
            len({e["commit"] for e in report}), len({e["commit"] for e in report if e["findings"]})))
    return 1 if bad else 0


def cmd_install_hooks(store, a):
    for line in (hooks.install_code(os.getcwd(), a.force) if a.code else hooks.install(store, a.force)):
        print(line)


def cmd_merge_driver(store, a):
    try:
        texts = []
        for p in (a.base, a.ours, a.theirs):
            with open(p, "r", encoding="utf-8") as fh:
                texts.append(fh.read())
        merged, conflicts, errs = MG.merge_texts(texts[0], texts[1], texts[2], store.key())
    except (M.ModelError, S.IdentityError, OSError) as exc:
        print("%s: cannot merge model: %s" % (TOOL_NAME, exc), file=sys.stderr)
        return 2
    M.save(a.ours, merged)
    return _merge_report(conflicts, errs)


def _merge_report(conflicts, errs):
    for c in conflicts:
        print("%s: CONFLICT at %s" % (TOOL_NAME, "/".join(map(str, c["path"]))), file=sys.stderr)
    for e in errs:
        print("%s: after merge: %s" % (TOOL_NAME, e["message"]), file=sys.stderr)
    if conflicts or errs:
        print("%s: open the tool, settle these under 'Check', then git add and commit" % TOOL_NAME, file=sys.stderr)
        return 1
    return 0


def cmd_resolve(store, a):
    conflicts, errs = MG.resolve_from_index(store)
    print("model rebuilt from both sides")
    return _merge_report(conflicts, errs)


def cmd_adopt(store, a):
    store.adopt()
    print("content adopted and stamped")


def build_parser():
    p = argparse.ArgumentParser(prog=TOOL_NAME, description="%s %s - requirements model in one JSON file" % (TOOL_NAME, VERSION))
    p.add_argument("--file", help="model file (default: <repo root>/specmodel.json)")
    p.add_argument("--version", action="version", version="%s %s" % (TOOL_NAME, VERSION))
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        sp = sub.add_parser(name, help=help_)
        sp.set_defaults(fn=fn)
        return sp

    sp = add("init", cmd_init, "create a new model; you become administrator")
    sp.add_argument("--user", help="your user name (default: git user.name)")
    sp.add_argument("--minimal", action="store_true", help="start with three plain types (ITEM, NAMESPACE, DOC) "
                    "and three link types instead of the software methodology")
    sp = add("serve", cmd_serve, "start the editor in your browser")
    sp.add_argument("--port", type=int, default=8765)
    sp.add_argument("--no-browser", action="store_true")
    sp.add_argument("--read-only", action="store_true", help="look at the model without an SSH key; nothing can be changed")
    sp.add_argument("--undo", type=int, metavar="N", help="undo steps kept by the editor "
                    "(default: SPECGRAPH_UNDO or %d; 0 = off)" % DEFAULT_UNDO)
    add("whoami", cmd_whoami, "show which user your SSH key maps to")
    sp = add("apply", cmd_apply, "apply operations (JSON list) - the write path for agents")
    sp.add_argument("ops", nargs="?", help="JSON; read from stdin when omitted")
    sp.add_argument("--yes", action="store_true", help="confirm element.delete and unlocking another user's lock")
    add("ops", cmd_ops, "list all operations and their arguments")
    sp = add("show", cmd_show, "show one element and where it is used")
    sp.add_argument("id", help="id, id prefix or label")
    sp = add("search", cmd_search, "search elements and diagrams")
    sp.add_argument("query", nargs="?", default="")
    sp.add_argument("--stereotype", help="element type key, or %s for diagrams only" % Q.DIAGRAM)
    sp.add_argument("--status")
    sp.add_argument("--folder", help="folder id")
    sp.add_argument("--unused", action="store_true", help="only elements on no diagram")
    sp = add("trace", cmd_trace, "traceability of an element, both directions")
    sp.add_argument("id")
    sp.add_argument("--depth", type=int)
    sp = add("impact", cmd_impact, "everything depending on an element")
    sp.add_argument("id")
    sp = add("matrix", cmd_matrix, "traceability matrix")
    sp.add_argument("rows")
    sp.add_argument("cols")
    sp.add_argument("--types", help="comma separated link type keys")
    sp = add("history", cmd_history, "change history of an element from git")
    sp.add_argument("id")
    add("validate", cmd_validate, "validate the model")
    add("index", cmd_index, "build the read-only SQLite index of the model now (ADR-032)")
    sp = add("sql", cmd_sql, "run one read-only SQL query on the index (rebuilt first when stale)")
    sp.add_argument("query", nargs="?", help="one SELECT/WITH statement")
    sp.add_argument("--schema", action="store_true", help="print the tables and what each column holds")
    sp.add_argument("--limit", type=int, metavar="N",
                    help="rows shown (default: SPECGRAPH_SQL_LIMIT or 50; 0 = all)")
    sp.add_argument("--width", type=int, metavar="N",
                    help="characters shown of a cell (default: SPECGRAPH_SQL_WIDTH or 200; 0 = whole)")
    sp.add_argument("--json", action="store_true",
                    help="JSON: columns, rows, total, truncatedRows, truncatedCells")
    sp = add("refs", cmd_refs, "references to the model written in code and tests after the specgraph marker "
             "(ADR-046); read-only")
    sp.add_argument("element", nargs="?", help="label or id: where this element is mentioned")
    sp.add_argument("--code", metavar="DIR", help="the code folder (default: the folder of specgraph-refs.json "
                    "in the current folder)")
    sp.add_argument("--check", action="store_true", help="list the findings; exit 1 when there is one")
    sp.add_argument("--staged", action="store_true", help="with --check: only the staged files, read from the git index")
    sp.add_argument("--limit", type=int, metavar="N",
                    help="lines shown (default: SPECGRAPH_SQL_LIMIT or 50; 0 = all)")
    sp.add_argument("--width", type=int, metavar="N",
                    help="characters shown of a line (default: SPECGRAPH_SQL_WIDTH or 200; 0 = whole)")
    sp = sub.add_parser("template", help="domain templates (ADR-048): list them, show one")
    tsub = sp.add_subparsers(dest="templatecmd", required=True)
    tsub.add_parser("list", help="the templates that come with the tool").set_defaults(fn=cmd_template_list)
    tp = tsub.add_parser("show", help="a template's header, parts and rules, and how its configuration meets the model")
    tp.set_defaults(fn=cmd_template_show)
    tp.add_argument("ref", help="a bundled template's id, or the path of a template file")
    tp = tsub.add_parser("preview", help="open a template, all its parts, in a read-only viewer (a temporary model)")
    tp.set_defaults(fn=cmd_template_preview)
    tp.add_argument("ref", help="a bundled template's id, or the path of a template file")
    tp.add_argument("--port", type=int, default=8765)
    tp.add_argument("--no-browser", action="store_true", help="print the link only")
    tp = tsub.add_parser("import", help="import parts of a template into the model as one signed change")
    tp.set_defaults(fn=cmd_template_import)
    tp.add_argument("ref", help="a bundled template's id, or the path of a template file")
    tp.add_argument("--parts", help="parts to import, separated by commas (default: schema and content, those the template has)")
    tp.add_argument("--rules", help="coverage rules to import, separated by commas (default: none)")
    tp.add_argument("--into", help="folder id or path to import into (default: a new top-level folder)")
    tp.add_argument("--map", action="append", metavar="KEY=OTHER",
                    help="import the template's KEY as OTHER (or onto OTHER when it exists); kind.KEY=OTHER when "
                         "KEY is in several kinds; repeat for more")
    tp.add_argument("--dry-run", action="store_true", help="print the operations and the report; change nothing")
    sp = sub.add_parser("ai", help="AI labels (ADR-034): apply operations, status, list operations")
    aisub = sp.add_subparsers(dest="aicmd", required=True)
    ap = aisub.add_parser("apply", help="apply AI operations (JSON list) - the write path of the AI file")
    ap.set_defaults(fn=cmd_ai_apply)
    ap.add_argument("ops", nargs="?", help="JSON; read from stdin when omitted")
    ap.add_argument("--model", help="name of the language model that produced the labels (recorded)")
    ap.add_argument("--ops-file", help="read the operations from this file")
    tp = aisub.add_parser("todo", help="a work packet for an agent: elements to label, or (--vocab) material for "
                          "the vocabulary")
    tp.set_defaults(fn=cmd_ai_todo)
    tp.add_argument("--limit", type=int, default=1000, help="elements per packet (default 1000; 0 = all)")
    tp.add_argument("--all", action="store_true", help="all elements, not only those with missing or stale labels")
    tp.add_argument("--label-new", metavar="KEY", help="elements whose words match a new concept, to reconsider")
    tp.add_argument("--vocab", action="store_true", help="material for building or revising the vocabulary")
    tp.add_argument("--samples", type=int, default=400, help="--vocab: topics sampled across the model")
    tp.add_argument("--terms", type=int, default=200, help="--vocab: most frequent words")
    tp.add_argument("--out", help="write the packet to this file (one element per line) instead of stdout")
    rp = aisub.add_parser("review", help="a review packet: elements by concept, to find problems in the specs")
    rp.set_defaults(fn=cmd_ai_review)
    rp.add_argument("--label", metavar="KEY", help="one concept and its children")
    rp.add_argument("--limit", type=int, default=300, help="elements per packet (default 300; 0 = all)")
    rp.add_argument("--out", help="write the packet to this file instead of stdout")
    aisub.add_parser("status", help="counts of labelled, stale and unlabelled elements").set_defaults(fn=cmd_ai_status)
    aisub.add_parser("ops", help="list the AI operations").set_defaults(fn=cmd_ai_ops)
    aisub.add_parser("resolve", help="rebuild the AI file after a git merge conflict").set_defaults(fn=cmd_ai_resolve)
    mp = aisub.add_parser("merge-driver", help="(called by git)")
    mp.set_defaults(fn=cmd_ai_merge_driver)
    mp.add_argument("base")
    mp.add_argument("ours")
    mp.add_argument("theirs")
    mp.add_argument("path", nargs="?")
    sp = add("check", cmd_check, "all checks on the working or staged file (used by hooks)")
    sp.add_argument("--staged", action="store_true")
    sp = add("audit", cmd_audit, "check every commit of the branch history, or the commits <from> to <to> "
             "(both included; <to> defaults to HEAD)")
    sp.add_argument("commits", nargs="*", metavar="commit", help="<from> [<to>]")
    sp.add_argument("--push", metavar="REMOTE", help="(used by the pre-push hook) check only the commits "
                    "being pushed, read from stdin as git gives them")
    sp.add_argument("--all", action="store_true", help="every model listed in .gitattributes in the audited commits, "
                    "not only the one of --file; and lines removed there (ADR-038)")
    sp.add_argument("--rev", default="HEAD")
    sp.add_argument("--since", help="only commits after this revision")
    sp.add_argument("--quiet", action="store_true")
    sp = add("install-hooks", cmd_install_hooks, "one-time setup of hooks and merge driver for this clone")
    sp.add_argument("--force", action="store_true")
    sp.add_argument("--code", action="store_true", help="in a code repository: a pre-commit hook that runs "
                    "refs --check --staged (ADR-046); no merge drivers")
    sp = add("merge-driver", cmd_merge_driver, "(called by git)")
    sp.add_argument("base")
    sp.add_argument("ours")
    sp.add_argument("theirs")
    add("resolve", cmd_resolve, "rebuild the model after a git merge conflict")
    add("adopt", cmd_adopt, "accept a change made outside the tool, under your name")
    return p


def _other_models(path):
    """Listed models (ADR-038) that exist, as arguments of --file, when the model at `path` does not exist."""
    root = gitio.repo_root(os.getcwd())
    if os.path.exists(path) or not root:
        return ""
    try:
        with open(os.path.join(root, hooks.ATTRIBUTES), "r", encoding="utf-8") as fh:
            rels = hooks.listed(fh.read())[0]
    except OSError:
        return ""
    there = [os.path.join(root, *r.split("/")) for r in rels]
    names = ["--file " + os.path.relpath(p).replace(os.sep, "/") for p in there if os.path.exists(p)]
    return ". Models of this repository (the option goes before the command): " + ", ".join(names) if names else ""


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    a = build_parser().parse_args(argv)
    store = None
    try:
        store = Store(a.file)
        return a.fn(store, a) or 0
    except (StoreError, M.ModelError, gitio.GitError, S.IdentityError, T.TemplateError) as exc:
        hint = _other_models(store.path) if store and str(exc).startswith("cannot read") else ""
        print("%s: %s%s" % (TOOL_NAME, _plain(exc), hint), file=sys.stderr)
        return 2
    except RecursionError:                    # data nested deeper than Python can follow (point 39)
        print("%s: the input is nested too deeply to be read" % TOOL_NAME, file=sys.stderr)
        return 2
