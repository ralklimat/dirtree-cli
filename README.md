# dirtree-cli

Pruned directory tree printer. Walks a directory, skips ignore patterns, limits depth, and can filter files by size.

```
python -m dirtree.cli . --depth 3 --ignore .git,node_modules
```

Add a SQLite cache when repeated scans are useful:

```
python -m dirtree.cli . --cache .dirtree.sqlite3
```

Run the stdlib test suite:

```
python -m unittest discover -s tests
```
