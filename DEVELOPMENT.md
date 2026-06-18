# Development

This guide covers the local workflow for changing `dep`.

## Requirements

- Python 3.11 or newer
- `uv`

Install and sync dependencies:

```bash
uv sync
```

Run the CLI from the repository:

```bash
uv run dep info
```

Run it against the sample fixture:

```bash
uv run dep -C tests/fixtures/sample_project info
```

## Project Layout

```text
src/dep/graph.py      Core parser, graph, and algorithms
src/dep/cli.py        CLI commands and Rich output
tests/test_graph.py   Unit tests for graph behavior
tests/test_cli.py     Integration tests for the installed CLI
tests/fixtures/       Sample pyproject.toml and uv.lock files
```

## Test Workflow

Run all tests:

```bash
uv run --with pytest pytest -q
```

Run one test file:

```bash
uv run --with pytest pytest tests/test_graph.py -q
uv run --with pytest pytest tests/test_cli.py -q
```

Run one test:

```bash
uv run --with pytest pytest tests/test_cli.py::test_info_command_shows_graph_statistics -q
```

## Coverage

The suite is coverage-ready. Use `pytest-cov` when you want a coverage report:

```bash
uv run --with pytest --with pytest-cov pytest --cov=dep --cov-report=term-missing
```

## Debugging

### Inspect parsed graph data

```bash
uv run python - <<'PY'
from dep.graph import DependencyGraph

graph = DependencyGraph("tests/fixtures/sample_project")
print(graph.direct_dependencies)
print(graph.lock_packages.keys())
print(graph.graph.edges())
PY
```

### Check command behavior manually

```bash
uv run dep -C tests/fixtures/sample_project explain anyio
uv run dep -C tests/fixtures/sample_project impact anyio
uv run dep -C tests/fixtures/sample_project prune
uv run dep -C tests/fixtures/sample_project info
```

### Common Issues

`ModuleNotFoundError: dep`

Use `uv run ...` from the repository root, or make sure `src` is on
`PYTHONPATH`. The pytest configuration already adds `src` for tests.

`Failed to spawn: dep`

Make sure the project has been built or run through `uv run`. The console
script is declared in `[project.scripts]`.

Unexpected prune result

Check whether the package is reachable from a direct dependency in
`pyproject.toml`. `dep` skips the local virtual project package from `uv.lock`
and starts reachability from direct third-party dependencies.

## Adding Features

When adding graph behavior:

1. Add focused tests in `tests/test_graph.py`.
2. Prefer returning plain Python data from `DependencyGraph`.
3. Keep Rich formatting in `src/dep/cli.py`.
4. Add CLI integration coverage when behavior is user-visible.
5. Update `README.md` and `QUICKREF.md` for new commands or flags.

When adding fixture cases, prefer small lock files that show one behavior
clearly. This keeps failures readable.
