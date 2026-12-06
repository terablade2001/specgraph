"""ADR-046: `sg.py refs`, references from code and tests to a model given apart (REQ-REF-01 to 07).

The model and the code are in two separate Git repositories, as in the owner's setup. The marker is written as
MK below, never literally, so that a scan of this repository does not take this file's fixtures for references.
"""
import json
import os
import sqlite3
import subprocess

import pytest

from conftest import commit, do, git
from specgraph import cli, gitio, hooks, index as I, model as M

MK = "spec" + "graph:"


@pytest.fixture
def model(ada, repo):
    """A committed model with labelled elements in each status that matters."""
    fid = do(ada, "folder.create", name="Specs")
    ids = {}
    for label, st, status in (("REQ-A-01", "REQ", "approved"), ("REQ-A-02", "REQ", "deprecated"),
                              ("REQ-A-03", "REQ", "rejected"), ("B-REQ-1", "B-REQ", "approved")):
        ids[label] = do(ada, "element.create", stereotype=st, folder=fid, topic="Topic of " + label, label=label,
                        status=status)
    commit(repo, "model")
    return {"path": ada.path, "ids": ids, "commit": git(repo, "rev-parse", "HEAD").strip()}


def write(root, rel, text, mode="w"):
    path = os.path.join(str(root), *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": "\n"})) as fh:
        fh.write(text)
    return path


@pytest.fixture
def code(tmp_path, model):
    """A code repository of its own, with references in Python, JS and Markdown."""
    root = tmp_path / "code"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "Dev")
    git(root, "config", "user.email", "dev@example.org")
    write(root, "tests/test_a.py",
          "def test_one():\n"
          "    # %s REQ-A-01, B-REQ-1\n"
          "    assert 'REQ-999' != 'TEST-E2E'          # fixture text without the marker\n"
          "\n"
          "def test_two():\n"
          "    \"\"\"%s REQ-A-01\"\"\"\n" % (MK, MK))
    write(root, "src/app.js", "// %s %s\nconst x = 1;\n" % (MK, model["ids"]["B-REQ-1"]))
    write(root, "docs/notes.md", "Notes <!-- %s REQ-A-01 -->\n" % MK)
    commit(root, "code")
    return root


@pytest.fixture
def run(capsys, model, code):
    """run(*args, file=..., code=...) -> (exit code, stdout, stderr) of `sg.py --file <model> refs --code <code> ...`."""
    def go(*args, file=model["path"], code_dir=str(code)):
        argv = (["--file", file] if file else []) + ["refs"] + (["--code", code_dir] if code_dir else []) + list(args)
        rc = cli.main(argv)
        out, err = capsys.readouterr()
        return rc, out, err
    return go


def bad(code):
    write(code, "src/bad.py",
          "# %s REQ-NEW-9\n"
          "# %s REQ-A-02\n"
          "x = 1  # %s REQ-A-03\n"
          "# %s\n" % (MK, MK, MK, MK))


def code_refs(model_path):
    con = sqlite3.connect(I.index_path(model_path))
    try:
        return (con.execute("SELECT element, label, file, line, kind FROM code_refs ORDER BY file, line, label").fetchall(),
                con.execute("SELECT code_dir, \"commit\", scanned_at FROM code_refs_source").fetchall())
    finally:
        con.close()


# -- REQ-REF-01: markers in a code tree given apart from the model ------------------------------------------

def test_ref01_markers_in_python_js_and_markdown_are_found(run, model):
    # specgraph: REQ-REF-01
    rc, out, err = run()
    assert rc == 0, err
    assert "3 files scanned, 0 skipped" in out
    assert "5 reference(s): 3 in tests, 2 in code; 2 element(s) mentioned; 0 finding(s)" in out
    assert "specmodel.json" in out and model["commit"][:7] in out
    rows = code_refs(model["path"])[0]
    assert [(r[1], r[2], r[3], r[4]) for r in rows] == [
        ("REQ-A-01", "docs/notes.md", 1, "code"),
        (model["ids"]["B-REQ-1"], "src/app.js", 1, "code"),
        ("B-REQ-1", "tests/test_a.py", 2, "test"),
        ("REQ-A-01", "tests/test_a.py", 2, "test"),
        ("REQ-A-01", "tests/test_a.py", 6, "test")]
    assert all(r[0] in model["ids"].values() for r in rows)


def test_ref01_text_without_the_marker_is_ignored(run):
    # specgraph: REQ-REF-01
    rc, out, err = run("--check")
    assert rc == 0 and "REQ-999" not in out + err and "TEST-E2E" not in out + err


def test_ref01_refs_of_one_element_lists_file_line_and_kind(run, model):
    # specgraph: REQ-REF-01
    rc, out, _ = run("REQ-A-01")
    assert rc == 0
    assert "tests/test_a.py:2  test" in out and "tests/test_a.py:6  test" in out and "docs/notes.md:1  code" in out
    rc, out, _ = run(model["ids"]["B-REQ-1"])
    assert rc == 0 and "src/app.js:1  code" in out and "tests/test_a.py:2  test" in out
    rc, _, err = run("REQ-NONE")
    assert rc == 2 and "REQ-NONE" in err


def test_ref01_the_model_is_read_only_through_the_index(run, monkeypatch):
    # specgraph: REQ-REF-01
    assert run()[0] == 0                                           # builds the index once

    def refuse(*_a, **_k):
        raise AssertionError("refs parsed the model itself")
    monkeypatch.setattr(M, "parse", refuse)
    monkeypatch.setattr(json, "loads", refuse)                       # no JSON of its own either (no settings file here)
    rc, out, err = run("--check")
    assert rc == 0, err


# -- REQ-REF-02: --check, and the model it used --------------------------------------------------------------

def test_ref02_check_passes_on_clean_code(run):
    # specgraph: REQ-REF-02
    rc, out, err = run("--check")
    assert rc == 0 and out.strip().endswith("ok")


def test_ref02_check_finds_unknown_retired_and_empty_markers(run, code, model):
    # specgraph: REQ-REF-02
    bad(code)
    write(code, "src/words.py", "# %s REQ-A-01 the filter\n" % MK)
    rc, out, err = run("--check")
    assert rc == 1
    lines = out.splitlines()
    assert any("src/bad.py:1" in l and "REQ-NEW-9" in l and "names no element" in l for l in lines)
    assert any("src/bad.py:2" in l and "REQ-A-02" in l and "deprecated" in l for l in lines)
    assert any("src/bad.py:3" in l and "REQ-A-03" in l and "rejected" in l for l in lines)
    assert any("src/bad.py:4" in l and "without labels" in l for l in lines)
    assert any("src/words.py:1" in l and "'the'" in l for l in lines) and any("'filter'" in l for l in lines)
    assert "older than the code" in [l for l in lines if "REQ-NEW-9" in l][0]
    assert "specmodel.json" in lines[-1] and model["commit"][:7] in lines[-1]       # the model used, once
    assert "6 finding(s)" in out
    rc, out, _ = run()                                               # without --check: listed in the summary, exit 0
    assert rc == 0 and "6 finding(s)" in out


def test_ref02_a_broken_stamp_stops_the_check(run, model):
    # specgraph: REQ-REF-02
    with open(model["path"], "r", encoding="utf-8") as fh:
        text = fh.read()
    with open(model["path"], "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text.replace("Topic of REQ-A-01", "Topic changed by hand"))
    rc, _, err = run("--check")
    assert rc == 2 and "stamp" in err and "not checked" in err


def test_ref02_without_code_or_settings_is_a_usage_error(run, tmp_path, monkeypatch):
    # specgraph: REQ-REF-02
    monkeypatch.chdir(tmp_path)
    rc, _, err = run(code_dir=None)
    assert rc == 2 and "--code" in err and "specgraph-refs.json" in err


# -- REQ-REF-03: --staged reads the Git index of the code repository ---------------------------------------

def test_ref03_staged_sees_only_staged_changes(run, code, model):
    # specgraph: REQ-REF-03
    run()
    before = code_refs(model["path"])
    bad(code)
    rc, out, err = run("--check", "--staged")
    assert rc == 0 and out == ""                                    # not staged: not seen; quiet when fine
    git(code, "add", "src/bad.py")
    rc, out, _ = run("--check", "--staged")
    assert rc == 1 and "REQ-NEW-9" in out
    write(code, "src/bad.py", "x = 1\n")                             # fixed on disk only: the staged text still counts
    rc, out, _ = run("--check", "--staged")
    assert rc == 1 and "REQ-NEW-9" in out
    assert code_refs(model["path"]) == before                        # --staged never writes the index


def test_ref03_staged_outside_git_is_an_error(run, tmp_path):
    # specgraph: REQ-REF-03
    plain = tmp_path / "plain"
    plain.mkdir()
    rc, _, err = run("--check", "--staged", code_dir=str(plain))
    assert rc == 2 and "git" in err


# -- REQ-REF-04: settings with the code; what is scanned ---------------------------------------------------

def test_ref04_settings_file_and_flags(run, code, model, monkeypatch):
    # specgraph: REQ-REF-04
    rel = os.path.relpath(model["path"], str(code)).replace(os.sep, "/")
    write(code, "specgraph-refs.json", json.dumps({"model": rel, "paths": ["src", "tests"], "tests": ["tests"],
                                                   "exclude": ["**/skip/**"]}))
    write(code, "src/skip/x.py", "# %s REQ-NEW-1\n" % MK)
    monkeypatch.chdir(str(code))
    rc, out, err = run("--check", file=None, code_dir=None)          # model and code from the file
    assert rc == 0, out + err
    rc, out, _ = run(file=None, code_dir=None)
    assert "4 reference(s)" in out                                   # docs/ is not in paths
    write(code, "specgraph-refs.json", json.dumps({"model": "missing.json", "exclude": ["**/skip/**"]}))
    assert run("--check", file=None, code_dir=None)[0] == 2
    assert run("--check", code_dir=None)[0] == 0                     # --file wins over the file


def test_ref04_tests_take_folders_or_patterns(run, code, model):
    # specgraph: REQ-REF-04
    """ADR-047 §10: a monorepo with test folders per module, and tests beside the code (Go, TypeScript)."""
    for rel in ("services/a/tests/t.py", "services/b/x_test.go", "web/c.test.ts", "web/c.ts", "top_test.go",
                "services/a/src/main.py"):
        write(code, rel, "// %s REQ-A-01\n" % MK)
    write(code, "specgraph-refs.json", json.dumps({"tests": ["tests", "**/tests/**", "**/*_test.go", "**/*.test.ts"]}))
    rc, out, err = run()
    assert rc == 0, out + err
    kinds = {f: k for _e, _l, f, _n, k in code_refs(model["path"])[0]}
    assert kinds["services/a/tests/t.py"] == "test" and kinds["services/b/x_test.go"] == "test"
    assert kinds["web/c.test.ts"] == "test" and kinds["top_test.go"] == "test" and kinds["tests/test_a.py"] == "test"
    assert kinds["web/c.ts"] == "code" and kinds["services/a/src/main.py"] == "code" and kinds["src/app.js"] == "code"


@pytest.mark.parametrize("settings, words", [
    ({"modle": "x.json"}, "modle"),
    ({"tests": ["../**/tests/**"]}, "outside"),
    ({"paths": "src"}, "paths"),
    ({"tests": [1]}, "tests"),
    ({"paths": ["../elsewhere"]}, "outside"),
    ({"paths": ["/abs"]}, "outside"),
])
def test_ref04_settings_are_checked(run, code, settings, words):
    # specgraph: REQ-REF-04
    write(code, "specgraph-refs.json", json.dumps(settings))
    rc, _, err = run("--check")
    assert rc == 2 and words in err


def test_ref04_settings_that_are_not_json(run, code):
    # specgraph: REQ-REF-04
    write(code, "specgraph-refs.json", "{not json")
    rc, _, err = run("--check")
    assert rc == 2 and "specgraph-refs.json" in err


def test_ref04_hidden_excluded_linked_binary_and_large_files_are_skipped(run, code, tmp_path):
    # specgraph: REQ-REF-04
    write(code, ".hidden/x.py", "# %s REQ-NEW-1\n" % MK)
    write(code, "node_modules/x.js", "// %s REQ-NEW-2\n" % MK)
    write(code, "src/__pycache__/x.py", "# %s REQ-NEW-3\n" % MK)
    write(code, "src/bin.dat", b"\x00\x01# " + MK.encode() + b" REQ-NEW-4\n", "wb")
    write(code, "src/big.txt", "# %s REQ-NEW-5\n" % MK + "x" * (1024 * 1024 + 1))
    outside = write(tmp_path, "outside/y.py", "# %s REQ-NEW-6\n" % MK)
    try:
        os.symlink(os.path.dirname(outside), os.path.join(str(code), "src", "linked"), target_is_directory=True)
        os.symlink(outside, os.path.join(str(code), "src", "linked.py"))
    except (OSError, NotImplementedError):
        pass                                                         # no right to make links (Windows): the rest still counts
    rc, out, err = run("--check")
    assert rc == 0, out + err
    rc, out, _ = run()
    assert "2 skipped" in out                                        # binary and large are counted


# -- REQ-REF-05: capped output, exit code counts everything ------------------------------------------------

def test_ref05_output_is_capped_and_the_exit_code_counts_all(run, code, monkeypatch):
    # specgraph: REQ-REF-05
    write(code, "src/many.py", "".join("# %s REQ-NEW-%02d\n" % (MK, i) for i in range(60)))
    rc, out, _ = run("--check")
    lines = [l for l in out.splitlines() if "names no element" in l]
    assert rc == 1 and len(lines) == 50 and "+10 more" in out and "code_refs" in out
    rc, out, _ = run("--check", "--limit", "0")
    assert len([l for l in out.splitlines() if "names no element" in l]) == 60
    monkeypatch.setenv("SPECGRAPH_SQL_LIMIT", "5")
    rc, out, _ = run("--check")
    assert rc == 1 and len([l for l in out.splitlines() if "names no element" in l]) == 5 and "+55 more" in out
    rc, out, _ = run("--check", "--width", "30")
    assert all(len(l) <= 31 for l in out.splitlines() if "REQ-NEW" in l)


# -- REQ-REF-06: the references in the index --------------------------------------------------------------

def test_ref06_code_refs_and_its_source_in_the_index(run, code, model, capsys):
    # specgraph: REQ-REF-06
    bad(code)
    run()
    rows, source = code_refs(model["path"])
    assert ("REQ-NEW-9", "src/bad.py", 1) in [(r[1], r[2], r[3]) for r in rows]
    assert [r[0] for r in rows if r[1] == "REQ-NEW-9"] == [None]         # unknown label: no element
    assert len(source) == 1 and os.path.samefile(source[0][0], str(code))
    assert source[0][1] == git(code, "rev-parse", "HEAD").strip() and source[0][2].endswith("Z")
    rc = cli.main(["--file", model["path"], "sql", "SELECT count(*) FROM code_refs WHERE kind = 'test'"])
    assert rc == 0 and "\n3\n" in capsys.readouterr()[0]
    rc = cli.main(["--file", model["path"], "sql", "--schema"])
    assert "code_refs" in capsys.readouterr()[0]


# -- REQ-REF-07: install-hooks --code --------------------------------------------------------------------

def hook_text(root):
    _, d = gitio.git(str(root), "rev-parse", "--git-path", "hooks")
    with open(os.path.join(str(root), d.strip(), "pre-commit"), encoding="utf-8") as fh:
        return fh.read()


def test_ref07_install_hooks_code_alone(code, model, monkeypatch, capsys):
    # specgraph: REQ-REF-07
    rel = os.path.relpath(model["path"], str(code)).replace(os.sep, "/")
    write(code, "specgraph-refs.json", json.dumps({"model": rel}))
    commit(code, "settings")
    monkeypatch.chdir(str(code))
    assert cli.main(["install-hooks", "--code"]) == 0
    text = hook_text(code)
    assert "refs --check --staged" in text and "check --staged" not in text.replace("refs --check --staged", "")
    assert gitio.config_get(str(code), "merge.specgraph.driver") is None
    assert not os.path.exists(os.path.join(str(code), ".gitattributes"))
    bad(code)
    git(code, "add", "-A")
    p = subprocess.run(["git", "commit", "-q", "-m", "bad"], cwd=str(code), capture_output=True, text=True)
    assert p.returncode != 0 and "REQ-NEW-9" in p.stdout + p.stderr
    write(code, "src/bad.py", "x = 1\n")
    git(code, "add", "-A")
    p = subprocess.run(["git", "commit", "-q", "-m", "good"], cwd=str(code), capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr


def test_ref07_beside_the_model_hook(ada, repo, model, monkeypatch, capsys):
    # specgraph: REQ-REF-07
    write(repo, "specgraph-refs.json", json.dumps({"model": "specmodel.json", "paths": ["src"]}))
    monkeypatch.chdir(str(repo))
    assert cli.main(["install-hooks"]) == 0
    assert cli.main(["install-hooks", "--code"]) == 0
    text = hook_text(repo)
    assert "refs --check --staged" in text and 'check --staged' in text.replace("refs --check --staged", "")
    assert cli.main(["install-hooks", "--force"]) == 0                # the model's hook keeps the refs line
    assert "refs --check --staged" in hook_text(repo)
    assert cli.main(["install-hooks", "--code"]) == 0                # twice: one line
    assert hook_text(repo).count("refs --check --staged") == 1


def test_ref07_an_existing_foreign_hook_is_kept(code, monkeypatch, capsys):
    # specgraph: REQ-REF-07
    _, d = gitio.git(str(code), "rev-parse", "--git-path", "hooks")
    write(code, d.strip() + "/pre-commit", "#!/bin/sh\necho mine\n")
    monkeypatch.chdir(str(code))
    cli.main(["install-hooks", "--code"])
    assert "SKIPPED" in capsys.readouterr()[0] and hook_text(code) == "#!/bin/sh\necho mine\n"


# -- ADR-046 §5: no network, and fast -------------------------------------------------------------------

def test_ref04_no_network_and_no_git_network_command(run, code, monkeypatch):
    # specgraph: REQ-REF-04
    seen = []
    real = gitio.git

    def spy(cwd, *args, **kw):
        seen.append(args)
        return real(cwd, *args, **kw)
    monkeypatch.setattr(gitio, "git", spy)
    assert git(code, "remote").strip() == ""
    run("--check")
    git(code, "add", "-A")
    run("--check", "--staged")
    used = {a[0] for a in seen if a}
    assert used and not used & {"fetch", "pull", "push", "clone", "ls-remote", "remote", "submodule"}


def test_ref01_a_full_scan_of_this_repository_is_fast(tmp_path):
    # specgraph: REQ-REF-01
    import time
    from specgraph import refs as R
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    t0 = time.perf_counter()
    files = list(R.walk(here, R.settings_from({"paths": ["specgraph", "tests", "sample", "sg.py"]}, here)))
    assert len(files) > 30 and time.perf_counter() - t0 < 5.0


# -- security review of 0.8.0 --------------------------------------------------------------------------------

def test_sec_control_characters_never_reach_the_terminal(run, ada, code, model):
    # specgraph: REQ-REF-02
    do(ada, "element.update", id=model["ids"]["REQ-A-02"], topic="Old \x1b[2J\x1b]0;owned\x07 topic")
    write(code, "src/x.py", "# %s REQ-A-02\n" % MK)
    rc, out, _ = run("--check")
    assert rc == 1 and "REQ-A-02" in out and "\x1b" not in out and "\x07" not in out


@pytest.mark.skipif(os.name != "nt", reason="junctions exist on Windows only")
def test_sec_a_junction_out_of_the_code_folder_is_not_followed(run, code, tmp_path):
    # specgraph: REQ-REF-04
    outside = write(tmp_path, "far/y.py", "# %s REQ-NEW-7\n" % MK)
    link = os.path.join(str(code), "src", "far")
    os.makedirs(os.path.dirname(link), exist_ok=True)
    p = subprocess.run(["cmd", "/c", "mklink", "/J", link, os.path.dirname(outside)], capture_output=True, text=True)
    if p.returncode != 0:
        pytest.skip("could not make a junction: %s" % p.stderr)
    rc, out, err = run("--check")
    assert rc == 0, out + err
