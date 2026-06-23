from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .scanner import format_tree, scan
from .store import load_latest, save_scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='dirtree',
        description='Print a pruned directory tree.',
    )
    parser.add_argument('root', nargs='?', default='.', type=Path)
    parser.add_argument('--depth', type=int, default=3)
    parser.add_argument('--max-size', type=int, default=None, metavar='BYTES')
    parser.add_argument('--ignore', default='.git,node_modules,__pycache__')
    parser.add_argument('--cache', type=Path, default=None, metavar='DB')
    parser.add_argument('--refresh', action='store_true')
    return parser


def _patterns(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(',') if part.strip())


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    patterns = _patterns(args.ignore)
    root = args.root.expanduser()
    entries = None
    if args.cache and not args.refresh:
        entries = load_latest(args.cache, root, args.depth, args.max_size, patterns)
    if entries is None:
        try:
            entries = scan(root, args.depth, args.max_size, patterns)
        except ValueError as exc:
            print(f'dirtree: {exc}', file=sys.stderr)
            return 2
        if args.cache:
            save_scan(args.cache, root, args.depth, args.max_size, patterns, entries)
    print(format_tree(root, entries))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
