# dep

<img width="561" height="351" alt="image" src="https://github.com/user-attachments/assets/f2f0febd-487e-49a9-a7d7-5e5bc218c93b" />


`dep` explains why Python packages are installed in a project that uses
`pyproject.toml` and `uv.lock`.

It reads your direct dependencies from `pyproject.toml`, reads the fully
resolved dependency graph from `uv.lock`, then gives you answers like:

- Why is this package here?
- What would be affected if I changed or removed it?
- Which locked packages are no longer reachable from my direct dependencies?
- How large is my dependency graph?

## Install

From this repository:

```bash
uv sync
uv run dep info
```

During development, you can also run the command without syncing first:

```bash
uv run dep -C tests/fixtures/sample_project info
```

## Commands

### Explain

Trace dependency chains from direct dependencies to a package.

```bash
uv run dep explain anyio
```

Example output:

```text
Why is anyio here?
Chain 1
└── fastapi 0.110.0 (direct)
    └── starlette 0.36.3
        └── anyio 4.3.0
```

### Impact

Show every package that directly or transitively depends on a package.

```bash
uv run dep impact anyio
```

### Prune

Find packages in `uv.lock` that are not reachable from direct dependencies.

```bash
uv run dep prune
```

This is useful after dependency changes when the lock file may still contain
packages that are no longer needed.

### Info

Show overall graph statistics and direct dependency versions.

```bash
uv run dep info
```

## Project Selection

By default, `dep` reads files from the current directory. Use `-C` or
`--project` to inspect another project:

```bash
uv run dep -C /path/to/project explain urllib3
```

The target directory should contain:

- `pyproject.toml`
- `uv.lock`

## Python API

```python
from dep.graph import DependencyGraph

graph = DependencyGraph(".")

print(graph.explain("anyio"))
print(graph.impact("anyio"))
print(graph.prune())
print(graph.get_dependency_tree("fastapi"))
```

Edges point from each package to the packages it depends on. For example,
`fastapi -> starlette -> anyio`.

## Testing

```bash
uv run --with pytest pytest -q
```

The test suite includes unit tests for graph behavior, integration tests for the
CLI, and fixture projects under `tests/fixtures/`.
