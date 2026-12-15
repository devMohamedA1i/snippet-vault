"""CLI for dev-snippet-vault."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import SnippetVault


def build_parser():
    p = argparse.ArgumentParser(
        prog="dev-snippet-vault", description="Store, search, and render code snippets."
    )
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="add a snippet")
    add.add_argument("--db", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--body", required=True)
    add.add_argument("--language", default="text")
    add.add_argument("--tags", default="")
    search = sub.add_parser("search", help="search snippets")
    search.add_argument("--db", required=True)
    search.add_argument("query")
    show = sub.add_parser("show", help="show/render a snippet")
    show.add_argument("--db", required=True)
    show.add_argument("id", type=int)
    show.add_argument("--var", action="append", default=[], help="name=value for templating")
    for cmd in (add, search, show):
        cmd.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    vault = SnippetVault(args.db)
    try:
        if args.command == "add":
            tags = [t.strip() for t in args.tags.split(",") if t.strip()]
            snippet_id = vault.add(args.title, args.body, args.language, tags)
            print(json.dumps({"id": snippet_id}) if args.json else f"id={snippet_id}")
            return 0
        if args.command == "search":
            results = vault.search(args.query)
            print(
                json.dumps(results, indent=2)
                if args.json
                else "\n".join(f"{r['id']}: {r['title']} ({r['language']})" for r in results)
                or "no results"
            )
            return 0
        variables = {}
        for spec in args.var:
            key, _, value = spec.partition("=")
            variables[key] = value
        rendered = vault.render(args.id, variables)
        if rendered is None:
            print(f"error: no snippet {args.id}", file=sys.stderr)
            return 1
        print(rendered)
        return 0
    finally:
        vault.close()


if __name__ == "__main__":
    raise SystemExit(main())
