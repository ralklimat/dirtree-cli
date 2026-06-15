from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Sequence

from .scanner import Entry


SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY,
    root TEXT NOT NULL,
    max_depth INTEGER NOT NULL,
    max_size INTEGER,
    ignore TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS entries (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    is_dir INTEGER NOT NULL,
    size INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scans_key
    ON scans(root, max_depth, max_size, ignore);
'''


def _connect(db: Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db)
    conn.execute('PRAGMA foreign_keys = ON')
    conn.executescript(SCHEMA)
    return conn


def _key(
    root: Path,
    depth: int,
    max_size: int | None,
    ignore: Sequence[str],
) -> tuple[str, int, int | None, str]:
    return (str(root.resolve()), depth, max_size, ','.join(ignore))


def save_scan(
    db: Path,
    root: Path,
    depth: int,
    max_size: int | None,
    ignore: Sequence[str],
    entries: Sequence[Entry],
) -> int:
    root_key, _, _, ignore_key = _key(root, depth, max_size, ignore)
    with _connect(db) as conn:
        cursor = conn.execute(
            'INSERT INTO scans(root, max_depth, max_size, ignore) VALUES (?, ?, ?, ?)',
            (root_key, depth, max_size, ignore_key),
        )
        scan_id = int(cursor.lastrowid)
        conn.executemany(
            'INSERT INTO entries(scan_id, path, is_dir, size) VALUES (?, ?, ?, ?)',
            [(scan_id, item.path, int(item.is_dir), item.size) for item in entries],
        )
    return scan_id


def load_latest(
    db: Path,
    root: Path,
    depth: int,
    max_size: int | None,
    ignore: Sequence[str],
) -> list[Entry] | None:
    if not db.exists():
        return None
    root_key, _, _, ignore_key = _key(root, depth, max_size, ignore)
    with _connect(db) as conn:
        row = conn.execute(
            'SELECT id FROM scans '
            'WHERE root = ? AND max_depth = ? AND max_size IS ? AND ignore = ? '
            'ORDER BY id DESC LIMIT 1',
            (root_key, depth, max_size, ignore_key),
        ).fetchone()
        if row is None:
            return None
        scan_id = int(row[0])
        rows = conn.execute(
            'SELECT path, is_dir, size FROM entries WHERE scan_id = ? ORDER BY path',
            (scan_id,),
        ).fetchall()
    return [Entry(path, bool(is_dir), size) for path, is_dir, size in rows]
