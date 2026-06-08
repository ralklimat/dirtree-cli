from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Entry:
    path: str
    is_dir: bool
    size: int


def _matches(rel: str, name: str, patterns: Sequence[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(rel, pattern):
            return True
    return False


def scan(
    root: Path,
    depth: int = 3,
    max_size: int | None = None,
    ignore: Iterable[str] = (),
) -> list[Entry]:
    if depth < 0:
        raise ValueError('depth must be non-negative')
    if max_size is not None and max_size < 0:
        raise ValueError('max_size must be non-negative')
    root = root.expanduser()
    if not root.is_dir():
        raise ValueError(f'not a directory: {root}')
    patterns = tuple(part.strip() for part in ignore if part.strip())
    entries: list[Entry] = []
    stack: list[tuple[Path, str, int]] = [(root, '', 0)]
    while stack:
        current, rel_dir, level = stack.pop()
        if level >= depth:
            continue
        try:
            with os.scandir(current) as handle:
                children = sorted(
                    handle,
                    key=lambda item: (not item.is_dir(follow_symlinks=False), item.name.lower()),
                )
        except OSError:
            continue
        for child in children:
            rel = child.name if not rel_dir else f'{rel_dir}/{child.name}'
            try:
                is_dir = child.is_dir(follow_symlinks=False)
                size = 0 if is_dir else child.stat(follow_symlinks=False).st_size
            except OSError:
                continue
            if _matches(rel, child.name, patterns):
                continue
            if not is_dir and max_size is not None and size > max_size:
                continue
            entries.append(Entry(rel, is_dir, size))
            if is_dir:
                stack.append((Path(child.path), rel, level + 1))
    entries.sort(key=lambda item: (item.path.count('/'), item.path.lower()))
    return entries


def _human_size(size: int) -> str:
    if size < 1024:
        return f'{size} B'
    value = float(size)
    for unit in ('KiB', 'MiB', 'GiB'):
        value /= 1024
        if value < 1024 or unit == 'GiB':
            return f'{value:.1f} {unit}'
    return f'{size} B'


def format_tree(root: Path, entries: Sequence[Entry]) -> str:
    lines = [str(root)]
    for entry in entries:
        indent = '  ' * entry.path.count('/')
        name = entry.path.rsplit('/', 1)[-1]
        suffix = '/' if entry.is_dir else f'  {_human_size(entry.size)}'
        lines.append(f'{indent}{name}{suffix}')
    return '\n'.join(lines)
