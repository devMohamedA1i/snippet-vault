import json

from dev_snippet_vault import SnippetVault
from dev_snippet_vault.cli import main


def test_crud_search_render(tmp_path):
    vault = SnippetVault(tmp_path / "vault.db")
    first = vault.add("retry helper", "retry(fn, times={{times}})", "python", ["http"], now=1)
    vault.add("sql lookup", "SELECT * FROM t", "sql", ["db"], now=2)
    hits = vault.search("retry")
    assert len(hits) == 1 and hits[0]["id"] == first
    assert vault.render(first, {"times": 3}) == "retry(fn, times=3)"
    assert vault.by_language("sql")[0]["title"] == "sql lookup"
    assert vault.delete(first) is True
    assert vault.search("retry") == []
    vault.close()


def test_cli(tmp_path, capsys):
    db = str(tmp_path / "vault.db")
    assert main(["add", "--db", db, "--title", "greet", "--body", "hello {{name}}", "--json"]) == 0
    snippet_id = json.loads(capsys.readouterr().out)["id"]
    assert main(["show", "--db", db, str(snippet_id), "--var", "name=Ada"]) == 0
    assert "hello Ada" in capsys.readouterr().out
