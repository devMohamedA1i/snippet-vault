"""SQLite snippet vault with FTS5 search, tags, and template variables."""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

VAR_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class SnippetVault:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS snippets ("
            " id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,"
            " body TEXT NOT NULL, language TEXT NOT NULL, tags TEXT NOT NULL,"
            " created_at REAL NOT NULL)"
        )
        self.conn.commit()
        self.has_fts = self._init_fts()

    def _init_fts(self):
        try:
            self.conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS snippets_fts USING fts5(title, body, language)"
            )
            self.conn.commit()
            return True
        except sqlite3.Error:
            return False

    def close(self):
        self.conn.close()

    def add(self, title, body, language="text", tags=(), now=None):
        stamp = time.time() if now is None else float(now)
        cursor = self.conn.execute(
            "INSERT INTO snippets(title, body, language, tags, created_at) VALUES(?, ?, ?, ?, ?)",
            (title, body, language, ",".join(tags), stamp),
        )
        snippet_id = cursor.lastrowid
        if self.has_fts:
            self.conn.execute(
                "INSERT INTO snippets_fts(rowid, title, body, language) VALUES(?, ?, ?, ?)",
                (snippet_id, title, body, language),
            )
        self.conn.commit()
        return snippet_id

    def get(self, snippet_id):
        row = self.conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
        return self._to_dict(row) if row else None

    def _to_dict(self, row):
        return {
            "id": row["id"],
            "title": row["title"],
            "body": row["body"],
            "language": row["language"],
            "tags": [t for t in row["tags"].split(",") if t],
            "created_at": row["created_at"],
        }

    def search(self, query):
        if self.has_fts:
            try:
                rows = self.conn.execute(
                    "SELECT s.* FROM snippets_fts f JOIN snippets s "
                    "ON s.id = f.rowid WHERE snippets_fts MATCH ? "
                    "ORDER BY s.id DESC",
                    (query,),
                ).fetchall()
                return [self._to_dict(r) for r in rows]
            except sqlite3.Error:
                pass
        needle = str(query).lower()
        rows = self.conn.execute("SELECT * FROM snippets ORDER BY id DESC").fetchall()
        return [self._to_dict(r) for r in rows if needle in (r["title"] + " " + r["body"]).lower()]

    def by_language(self, language):
        rows = self.conn.execute(
            "SELECT * FROM snippets WHERE language = ? ORDER BY id DESC", (language,)
        ).fetchall()
        return [self._to_dict(r) for r in rows]

    def delete(self, snippet_id):
        if self.has_fts:
            self.conn.execute("DELETE FROM snippets_fts WHERE rowid = ?", (snippet_id,))
        cursor = self.conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def render(self, snippet_id, variables):
        snippet = self.get(snippet_id)
        if snippet is None:
            return None

        def replace(match):
            name = match.group(1)
            if name not in variables:
                raise KeyError(f"missing template variable: {name}")
            return str(variables[name])

        return VAR_RE.sub(replace, snippet["body"])
