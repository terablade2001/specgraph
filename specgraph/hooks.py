"""One-time setup per clone (REQ-CHK-02): git hooks + merge driver."""
import os
import re
import stat
import sys

from . import TOOL_NAME
from . import gitio, model as M

MARK = "# managed by %s" % TOOL_NAME
ATTRIBUTES = ".gitattributes"
# Never listed: git would not read the line as this path (space, wildcard, quote, # !), a shell would run part of it
# inside the hook ($ ` '), it is not inside the repository (.. and drives), or it has control characters.
_UNLISTABLE = re.compile(r"""[\s*?\[\]"'\\$`:\x00-\x1f\x7f]|^[#!]|(^|/)\.\.(/|$)""")


def listed(text):
    """Models listed in the text of the root .gitattributes (ADR-038): (exact paths, wildcard lines)."""
    paths, wild = [], []
    for line in (text or "").splitlines():
        parts = line.split()
        if not parts or parts[0].startswith("#") or "merge=" + TOOL_NAME not in parts[1:]:
            continue
        path = parts[0].lstrip("/")
        into = wild if _UNLISTABLE.search(path) else paths
        if path not in into:
            into.append(path)
    return paths, wild


def _script():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sg.py")


def _cmd(store):
    script = _script()
    try:
        rel = os.path.relpath(script, store.root)
        if not rel.startswith(".."):
            script = rel.replace(os.sep, "/")
    except ValueError:
        pass
    return '"%s" "%s"' % (sys.executable.replace("\\", "/"), script.replace("\\", "/"))


def ai_rel(rel, log=False):
    """Repository-relative path of the AI file (ADR-034) or its log, next to the model `rel`."""
    base = rel[:-5] if rel.endswith(".json") else rel
    return base + (".ai.log.jsonl" if log else ".ai.json")


def install(store, force=False):
    if not store.root:
        raise gitio.GitError("not inside a git repository")
    rel = gitio.rel_path(store.root, store.path)
    if _UNLISTABLE.search(rel):
        raise gitio.GitError("the model path %r cannot be listed in %s (spaces, quotes and the characters * ? [ ] \\ $ ` :, "
                             "or # and ! at the start, mean something else there); rename the model" % (rel, ATTRIBUTES))
    cmd = _cmd(store)
    _, hooks_dir = gitio.git(store.root, "rev-parse", "--git-path", "hooks")
    hooks_dir = os.path.join(store.root, hooks_dir.strip())
    os.makedirs(hooks_dir, exist_ok=True)
    done = []
    bodies = {
        "pre-commit": '%s --file "%s" check --staged || exit 1\n' % (cmd, rel),
        "pre-push": '%s --file "%s" audit --quiet --push "$1" || {\n  echo "%s: push blocked, see findings above" >&2\n  exit 1\n}\n' % (cmd, rel, TOOL_NAME),
    }
    for name, body in bodies.items():
        path = os.path.join(hooks_dir, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                if MARK not in fh.read() and not force:
                    done.append("SKIPPED %s: a hook already exists (use --force to replace it)" % name)
                    continue
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("#!/bin/sh\n%s\n%s" % (MARK, body))
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        done.append("installed %s hook" % name)
    gitio.git(store.root, "config", "merge.%s.name" % TOOL_NAME, "%s model merge" % TOOL_NAME)
    gitio.git(store.root, "config", "merge.%s.driver" % TOOL_NAME, "%s merge-driver %%O %%A %%B" % cmd)
    gitio.git(store.root, "config", "merge.%s-ai.name" % TOOL_NAME, "%s AI labels merge" % TOOL_NAME)
    gitio.git(store.root, "config", "merge.%s-ai.driver" % TOOL_NAME,
              "%s ai merge-driver %%O %%A %%B %%P" % cmd)
    done.append("configured merge drivers")
    attr = os.path.join(store.root, ATTRIBUTES)
    lines = [("%s text eol=lf merge=%s" % (rel, TOOL_NAME), "added merge rule to .gitattributes (commit this file)"),
             ("%s text eol=lf merge=union" % M.deleted_path(rel), "added the deleted-elements log to .gitattributes"),
             ("%s text eol=lf merge=%s-ai linguist-generated" % (ai_rel(rel), TOOL_NAME),
              "added the AI labels file to .gitattributes"),
             ("%s text eol=lf merge=union linguist-generated" % ai_rel(rel, log=True),
              "added the AI log to .gitattributes")]
    for line, note in lines:
        existing = ""
        if os.path.exists(attr):
            with open(attr, "r", encoding="utf-8") as fh:
                existing = fh.read()
        if line not in existing.splitlines():
            with open(attr, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(("" if not existing or existing.endswith("\n") else "\n") + line + "\n")
            done.append(note)
    return done
