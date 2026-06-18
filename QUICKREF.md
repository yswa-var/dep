# Quick Reference

## CLI

Inspect the current directory:

```bash
uv run dep info
```

Inspect another project:

```bash
uv run dep -C /path/to/project info
```

Trace why a package is installed:

```bash
uv run dep explain anyio
```

Show packages affected by a dependency:

```bash
uv run dep impact anyio
```

Find unused locked packages:

```bash
uv run dep prune
```

Show graph statistics:

```bash
uv run dep info
```

## Python API

```python
from dep.graph import DependencyGraph

graph = DependencyGraph(".")
```

Direct dependency names:

```python
graph.direct_dependencies
```

Resolved lock packages:

```python
graph.lock_packages
```

NetworkX graph:

```python
graph.graph
```

Explain a package:

```python
graph.explain("anyio")
# [["fastapi", "starlette", "anyio"]]
```

Show impact:

```python
graph.impact("anyio")
# ["fastapi", "starlette"]
```

Find prune candidates:

```python
graph.prune()
# ["unused"]
```

Build a dependency tree:

```python
graph.get_dependency_tree("fastapi")
```

Limit tree depth:

```python
graph.get_dependency_tree("fastapi", max_depth=1)
```

Normalize names:

```python
from dep.graph import dependency_name, normalize_package_name

dependency_name("FastAPI[standard]>=0.110")
# "fastapi"

normalize_package_name("Foo_Bar.Baz")
# "foo-bar-baz"
```

## Tests

Run all tests:

```bash
uv run --with pytest pytest -q
```

Run graph tests:

```bash
uv run --with pytest pytest tests/test_graph.py -q
```

Run CLI tests:

```bash
uv run --with pytest pytest tests/test_cli.py -q
```

Run with coverage:

```bash
uv run --with pytest --with pytest-cov pytest --cov=dep --cov-report=term-missing
```
