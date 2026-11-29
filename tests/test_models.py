"""REQ-CHK-06 (ADR-038): the hooks check every model listed in .gitattributes."""
import os
import subprocess

import pytest

from conftest import commit, do, git, pub
from specgraph import ai as A, audit, gitio, hooks, model as M
from specgraph.cli import main
from specgraph.store import Store

ATTR = ".gitattributes"


def run(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, p.stdout + p.stderr


def hand_edit(store, text):
    m = M.load(store.path)
    m["elements"][min(m["elements"])]["topic"] = text
    M.save(store.path, m)


def unlist(repo, rel):
    lines = (repo / ATTR).read_text(encoding="utf-8").splitlines()
    (repo / ATTR).write_text("".join(x + "\n" for x in lines if not x.startswith(rel + " ")), encoding="utf-8",
                             newline="\n")


def fill(store):
    f = do(store, "folder.create", name="F")
    return do(store, "element.create", stereotype="REQ", topic="One", folder=f)


@pytest.fixture
def two(repo, ada, keys, only_key):
    """The repo's model plus a second one in a sub-folder, both listed; hooks installed for the second last."""
    only_key(keys["ada"])
    (repo / "sub").mkdir()
    b = Store(path=str(repo / "sub" / "second.json"), key=keys["ada"])
    b.init("ada")
    b.apply([{"op": "user.add", "args": {"name": "bob", "key": pub(keys["bob"])}}])
    fill(ada)
    fill(b)
    hooks.install(ada)
    hooks.install(b)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "start")
    return ada, b


@pytest.fixture
def remote(two, repo, tmp_path):
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "remote.git"))
    git(repo, "remote", "add", "origin", str(tmp_path / "remote.git"))
    git(repo, "push", "-q", "-u", "origin", "HEAD")


def test_chk06_the_list_is_read_from_gitattributes():
    text = ("* text=auto\n# a.json merge=specgraph\nspec.json text eol=lf merge=specgraph\n/sub/b.json merge=specgraph\n"
            "spec.ai.json merge=specgraph-ai\n*.json merge=specgraph\nx.json merge=union\n")
    assert hooks.listed(text) == (["spec.json", "sub/b.json"], ["*.json"])
    assert hooks.listed(None) == ([], [])


def test_chk06_a_commit_is_checked_for_every_listed_model(two, repo):
    for store, name in ((two[0], "specmodel.json"), (two[1], "sub/second.json")):
        hand_edit(store, "by hand")
        git(repo, "add", "-A")
        code, out = run(repo, "commit", "-q", "-m", "bad")
        assert code != 0 and name + ": integrity" in out and "outside the tool" in out
        git(repo, "reset", "-q", "--hard")
    (repo / "readme.txt").write_text("x")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-m", "no model touched")
    assert code == 0 and "note:" not in out
    eid = min(two[0].load()["elements"])
    do(two[0], "element.update", id=eid, topic="Good")
    git(repo, "add", "-A")
    assert run(repo, "commit", "-q", "-m", "good")[0] == 0


def test_chk06_the_second_models_log_and_ai_file_are_checked_too(two, repo):
    a, b = two
    b.apply([{"op": "element.delete", "args": {"id": min(b.load()["elements"])}}])
    git(repo, "add", "sub/second.json")
    code, out = run(repo, "commit", "-q", "-m", "log not staged")
    assert code != 0 and "sub/second.json: deleted" in out
    git(repo, "add", "-A")
    assert run(repo, "commit", "-q", "-m", "log staged")[0] == 0
    A.AIStore(a).apply([{"op": "ai.vocab.add", "args": {"label": "X", "definition": "x"}}])
    git(repo, "add", "-A")
    assert run(repo, "commit", "-q", "-m", "vocabulary")[0] == 0
    ai = A.AIStore(a).load()
    ai["vocabulary"]["x"]["definition"] = "by hand"
    M.save(A.ai_path(a.path), ai)
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "ai by hand")
    assert code != 0 and "specmodel.json: " in out and "outside the tool" in out


def test_chk06_unlisted_and_missing_models_are_ignored(two, repo, keys):
    free = Store(path=str(repo / "playground.json"), key=keys["ada"])
    free.init("ada")
    fill(free)
    hand_edit(free, "by hand")
    with open(repo / ATTR, "a", encoding="utf-8", newline="\n") as fh:
        fh.write("gone.json text eol=lf merge=specgraph\n")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-m", "playground")
    assert code == 0, out
    assert main(["--file", free.path, "audit", "--quiet"]) == 1            # named: checked


def test_chk06_a_wildcard_line_is_a_note(two, repo, capsys, monkeypatch):
    with open(repo / ATTR, "a", encoding="utf-8", newline="\n") as fh:
        fh.write("*.spec merge=specgraph\n")
    git(repo, "add", "-A")
    monkeypatch.chdir(repo)
    assert main(["check", "--staged"]) == 0
    assert "*.spec" in capsys.readouterr().out


def test_chk06_a_line_cannot_be_removed_while_its_model_is_tracked(two, repo):
    unlist(repo, "specmodel.json")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "unlist")
    assert code != 0 and "specmodel.json" in out and ATTR in out
    hand_edit(two[0], "by hand")                                           # hiding a hand edit in the same commit
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "unlist and edit")
    assert code != 0 and "outside the tool" in out
    git(repo, "checkout", "-q", "HEAD", "--", "specmodel.json")
    git(repo, "rm", "-q", "--cached", "specmodel.json")
    code, out = run(repo, "commit", "-q", "-m", "model no longer in git")
    assert code == 0, out
    assert (repo / "specmodel.json").exists()
    git(repo, "rm", "-q", ATTR)                                            # the whole file: the other model's line goes too
    code, out = run(repo, "commit", "-q", "-m", "no attributes")
    assert code != 0 and "sub/second.json" in out


def test_chk06_a_push_is_checked_for_every_listed_model(two, remote, repo):
    hand_edit(two[0], "by hand")
    commit(repo, "hand edit, hook skipped")
    code, out = run(repo, "push")
    assert code != 0 and "outside the tool" in out and "specmodel.json" in out and "push blocked" in out


def test_chk06_a_removed_line_is_found_at_push(two, remote, repo):
    unlist(repo, "specmodel.json")
    commit(repo, "unlist, hook skipped")
    code, out = run(repo, "push")
    assert code != 0 and ATTR in out and "specmodel.json" in out


def test_chk06_listed_edited_and_unlisted_in_one_push(two, remote, repo, keys, capsys):
    c = Store(path=str(repo / "third.json"), key=keys["ada"])
    c.init("ada")
    fill(c)
    with open(repo / ATTR, "a", encoding="utf-8", newline="\n") as fh:
        fh.write("third.json text eol=lf merge=specgraph\n")
    commit(repo, "list")
    hand_edit(c, "by hand")
    commit(repo, "edit")
    unlist(repo, "third.json")
    git(repo, "rm", "-q", "--cached", "third.json")
    git(repo, "add", ATTR)
    git(repo, "commit", "-q", "--no-verify", "-m", "unlist and remove")
    code, out = run(repo, "push")
    assert code != 0 and "third.json" in out and "outside the tool" in out
    assert main(["--file", two[0].path, "audit", "--quiet"]) == 0          # by hand: one model
    capsys.readouterr()
    assert main(["--file", two[0].path, "audit", "--all", "--quiet"]) == 1
    assert "third.json" in capsys.readouterr().out


def test_chk06_a_merge_must_keep_the_lines(two, remote, repo):
    git(repo, "switch", "-q", "-c", "side", "HEAD")
    (repo / "x.txt").write_text("x")
    commit(repo, "side work")
    git(repo, "switch", "-q", "docs/specifications")
    (repo / "y.txt").write_text("y")
    commit(repo, "main work")
    git(repo, "merge", "-q", "--no-commit", "--no-ff", "side")
    unlist(repo, "sub/second.json")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "merge that loses a line")
    assert code != 0 and "sub/second.json" in out
    git(repo, "commit", "-q", "--no-verify", "-m", "merge that loses a line")
    code, out = run(repo, "push")
    assert code != 0 and ATTR in out


def test_chk06_a_merge_must_keep_a_line_only_the_other_side_has(two, remote, repo, keys):
    git(repo, "switch", "-q", "-c", "side")
    c = Store(path=str(repo / "third.json"), key=keys["ada"])
    c.init("ada")
    hooks.install(c)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "third model")
    git(repo, "switch", "-q", "docs/specifications")
    git(repo, "merge", "-q", "--no-commit", "--no-ff", "side")
    unlist(repo, "third.json")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "merge")
    assert code != 0 and "third.json" in out


def test_chk06_hooks_of_older_versions_check_all_models(two, repo):
    path = repo / ".git" / "hooks" / "pre-commit"
    text = path.read_text(encoding="utf-8")
    assert "check --staged" in text
    import re
    old = re.sub(r'--file "[^"]*"', '--file "missing.json"', text)         # what an old hook of a removed model says
    assert old != text
    path.write_text(old, encoding="utf-8", newline="\n")
    hand_edit(two[0], "by hand")
    git(repo, "add", "-A")
    code, out = run(repo, "commit", "-q", "-m", "bad")
    assert code != 0 and "specmodel.json: integrity" in out


def test_chk06_a_missing_model_error_names_the_listed_ones(two, repo, capsys, monkeypatch):
    os.rename(repo / "specmodel.json", repo / "other.json")
    monkeypatch.chdir(repo)
    for cmd in (["sql", "--schema"], ["ai", "status"], ["validate"], ["--file", "typo.json", "search", "x"]):
        assert main(cmd) == 2
        err = capsys.readouterr().err
        assert "cannot read" in err and "--file sub/second.json" in err and "specmodel.json:" not in err.split("--file")[-1]
    monkeypatch.chdir(repo / "sub")
    assert main(["validate"]) == 2 and "--file second.json" in capsys.readouterr().err
    (repo / ATTR).unlink()
    assert main(["validate"]) == 2 and "--file" not in capsys.readouterr().err


@pytest.mark.parametrize("name", ["my model.json", "m[1].json", "#m.json", "!m.json"])
def test_chk06_paths_git_cannot_list_are_refused(repo, keys, name):
    s = Store(path=str(repo / name), key=keys["ada"])
    s.init("ada")
    before = sorted(os.listdir(repo / ".git" / "hooks"))
    with pytest.raises(gitio.GitError, match="rename"):
        hooks.install(s)
    assert sorted(os.listdir(repo / ".git" / "hooks")) == before and not (repo / ATTR).exists()


def test_chk06_ai_files_of_two_models_merge_each_with_its_own_users(two, repo, keys, only_key, tmp_path):
    a, b = two
    both = [s for s in two]
    for s in both:
        A.AIStore(s).apply([{"op": "ai.vocab.add", "args": {"label": "X", "definition": "x"}}])
    b.apply([{"op": "user.remove", "args": {"name": "bob"}}])              # bob knows only the first model
    commit(repo, "base")
    git(repo, "switch", "-q", "-c", "side")
    for s in both:
        A.AIStore(s).apply([{"op": "ai.vocab.add", "args": {"label": "Side", "definition": "s"}}])
    commit(repo, "side")
    git(repo, "switch", "-q", "docs/specifications")
    for s in both:
        A.AIStore(s).apply([{"op": "ai.vocab.add", "args": {"label": "Main", "definition": "m"}}])
    commit(repo, "main")
    code, out = run(repo, "merge", "--no-edit", "side")
    assert code == 0, out
    for s in both:
        assert set(A.AIStore(s).load()["vocabulary"]) == {"x", "side", "main"}
    assert audit.audit_history(a)[-1]["findings"] == [] and audit.audit_history(b)[-1]["findings"] == []
    git(repo, "reset", "-q", "--hard", "HEAD^")
    only_key(keys["bob"])                                                  # signs for the first, not for the second
    code, out = run(repo, "merge", "--no-edit", "side")
    assert code != 0
    stages = git(repo, "ls-files", "-u")
    assert "sub/second.ai.json" in stages and "specmodel.ai.json" not in stages


def test_chk06_the_old_ai_driver_setting_is_refused(two, repo, capsys, monkeypatch):
    a, _ = two
    cfg = git(repo, "config", "merge.specgraph-ai.driver")
    assert "%P" in cfg and "--file" not in cfg
    A.AIStore(a).apply([{"op": "ai.vocab.add", "args": {"label": "X", "definition": "x"}}])
    f = A.ai_path(a.path)
    before = open(f, encoding="utf-8").read()
    monkeypatch.chdir(repo)
    assert main(["--file", a.path, "ai", "merge-driver", f, f, f]) == 2
    assert "install-hooks" in capsys.readouterr().err
    assert main(["ai", "merge-driver", f, f, f, "other.ai.json"]) == 2     # no listed model has this file
    assert open(f, encoding="utf-8").read() == before
