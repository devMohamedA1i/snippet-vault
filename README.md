# dev-snippet-vault

Local SQLite code-snippet manager with FTS5 full-text search (LIKE fallback), language tags, and `{{variable}}` templating. Written in Python for developer tooling, ASTs, code generators, and linters, it runs locally and its test suite is fully testable offline.

## Problem

Snippets die in chat scrollback. This vault stores them in SQLite with tags and languages, searches text instantly, and renders templates with strict variable checks.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Add and search snippets:

```bash
dev-snippet-vault add --db vault.db --title "retry helper" --body "retry(fn)" --language python --tags http
```

3. Render with variables:

```bash
dev-snippet-vault show --db vault.db 1 --var times=3
```

## Architecture

Snippets live in a table mirrored into an FTS5 virtual table when available (contentless rebuild on init); without FTS5, search falls back to case-insensitive substring matching. Rendering raises `KeyError` for missing variables.

## Usage

```python
from dev_snippet_vault import SnippetVault

vault = SnippetVault("vault.db")
vault.add("greet", "hello {{name}}", "python")
print(vault.search("greet"))
```

CLI commands: `add --db DB --title T --body B [--language L] [--tags a,b]`, `search --db DB QUERY`, and `show --db DB ID [--var k=v]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
