# Architecture

`dep` is split into two small layers:

- `src/dep/graph.py`: parsing, graph construction, and dependency algorithms
- `src/dep/cli.py`: command parsing and Rich rendering

The graph layer is intentionally independent of the CLI so it can be reused by
tests, scripts, or a future UI.

## Data Sources

### `pyproject.toml`

`DependencyGraph.parse_pyproject()` reads `[project].dependencies` and treats
those requirement strings as the direct dependency roots.

Requirement names are normalized with Python package-index semantics:

- case-insensitive
- `-`, `_`, and `.` collapse to `-`
- extras and version specifiers are removed

Example:

```text
FastAPI[standard]>=0.110 -> fastapi
foo_bar>=1.0 -> foo-bar
```

### `uv.lock`

`DependencyGraph.parse_uv_lock()` reads `[[package]]` entries from `uv.lock`.
Each lock package becomes a graph node, and each package dependency becomes a
directed edge.

`uv.lock` includes the local project as a virtual package. `dep` skips that
entry so graph analysis focuses on third-party dependencies.

## Graph Model

The core data structure is a `networkx.DiGraph`.

Edges point from a package to the packages it depends on:

```text
fastapi -> starlette -> anyio
requests -> urllib3
```

Node attributes:

- `version`: package version from `uv.lock`, when available
- `direct`: whether the package appears in `[project].dependencies`

This direction makes dependency-tree traversal a successor walk. Reverse impact
analysis uses predecessor/ancestor traversal.

## Algorithms

### `explain(package)`

Purpose: answer "Why is this package here?"

Algorithm:

1. Normalize the requested package name.
2. If the package is direct, return a single-node path.
3. For each direct dependency, find all simple paths to the target package.
4. Sort paths by length and name for stable output.

NetworkX primitive: `all_simple_paths`.

### `impact(package)`

Purpose: answer "What depends on this package?"

Algorithm:

1. Normalize the requested package name.
2. Return every graph ancestor of the target.
3. Sort names for deterministic output.

NetworkX primitive: `ancestors`.

### `prune()`

Purpose: find locked packages no longer reachable from direct dependencies.

Algorithm:

1. Start from every direct dependency.
2. Collect each root and all descendants reachable from it.
3. Return locked packages that are not in the reachable set.

NetworkX primitive: `descendants`.

### `get_dependency_tree(package=None, max_depth=None)`

Purpose: build a nested data structure suitable for tree rendering.

Algorithm:

1. Choose one package root, or all direct dependencies when no package is given.
2. Recursively walk successors.
3. Track the current path to prevent infinite recursion on cycles.
4. Optionally stop at `max_depth`.

Cycles are represented with a `cycle: True` marker in the returned tree.

## CLI Rendering

`src/dep/cli.py` uses:

- `argparse` for command parsing
- `rich.tree.Tree` for `explain`
- `rich.table.Table` for `impact`, `prune`, and `info`

The CLI returns simple status codes and keeps formatting separate from graph
logic. This makes it straightforward to add JSON output later.

## Extensibility

Likely extension points:

- Development dependencies: parse optional dependency groups and dependency
  groups as additional root sets.
- JSON output: add a global `--format json` option and render graph method
  results directly.
- More lock formats: add parser methods that populate the same
  `lock_packages` shape before `build_graph()`.
- Vulnerability or license metadata: attach more node attributes and render
  them in `info` or new commands.

The main invariant to preserve is edge direction: package to dependency.
