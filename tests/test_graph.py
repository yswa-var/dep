from __future__ import annotations

from pathlib import Path

from dep.graph import DependencyGraph, dependency_name


def write_project(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
name = "example"
version = "0.1.0"
dependencies = [
  "FastAPI[standard]>=0.110",
  "requests>=2; python_version >= '3.11'",
]
""".strip(),
        encoding="utf-8",
    )
    (tmp_path / "uv.lock").write_text(
        """
[[package]]
name = "example"
version = "0.1.0"
source = { virtual = "." }
dependencies = [
  { name = "fastapi" },
  { name = "requests" },
]

[[package]]
name = "fastapi"
version = "0.110.0"
dependencies = [
  { name = "pydantic" },
  { name = "starlette" },
]

[[package]]
name = "pydantic"
version = "2.7.0"

[[package]]
name = "requests"
version = "2.32.0"
dependencies = [
  { name = "certifi" },
  { name = "urllib3" },
]

[[package]]
name = "certifi"
version = "2024.2.2"

[[package]]
name = "urllib3"
version = "2.2.1"

[[package]]
name = "starlette"
version = "0.36.3"
dependencies = [
  { name = "anyio" },
]

[[package]]
name = "anyio"
version = "4.3.0"

[[package]]
name = "unused"
version = "1.0.0"
""".strip(),
        encoding="utf-8",
    )


def test_dependency_name_extracts_and_normalizes_requirement_names() -> None:
    assert dependency_name("Django_REST-framework[core]>=3; python_version>'3.11'") == "django-rest-framework"
    assert dependency_name("foo_bar @ https://example.test/foo.whl") == "foo-bar"


def test_builds_graph_from_pyproject_and_uv_lock(tmp_path: Path) -> None:
    write_project(tmp_path)

    graph = DependencyGraph(tmp_path)

    assert graph.direct_dependencies == {"fastapi", "requests"}
    assert set(graph.graph.nodes) == {
        "anyio",
        "certifi",
        "fastapi",
        "pydantic",
        "requests",
        "starlette",
        "urllib3",
        "unused",
    }
    assert ("fastapi", "starlette") in graph.graph.edges
    assert ("starlette", "anyio") in graph.graph.edges
    assert graph.graph.nodes["fastapi"]["direct"] is True


def test_explain_returns_paths_from_direct_dependencies(tmp_path: Path) -> None:
    write_project(tmp_path)

    graph = DependencyGraph(tmp_path)

    assert graph.explain("anyio") == [["fastapi", "starlette", "anyio"]]
    assert graph.explain("requests") == [["requests"]]
    assert graph.explain("missing") == []


def test_impact_returns_reverse_dependencies(tmp_path: Path) -> None:
    write_project(tmp_path)

    graph = DependencyGraph(tmp_path)

    assert graph.impact("anyio") == ["fastapi", "starlette"]
    assert graph.impact("certifi") == ["requests"]
    assert graph.impact("missing") == []


def test_prune_returns_locked_packages_unreachable_from_direct_deps(tmp_path: Path) -> None:
    write_project(tmp_path)

    graph = DependencyGraph(tmp_path)

    assert graph.prune() == ["unused"]


def test_get_dependency_tree_for_single_package(tmp_path: Path) -> None:
    write_project(tmp_path)

    graph = DependencyGraph(tmp_path)

    assert graph.get_dependency_tree("fastapi") == {
        "fastapi": {
            "version": "0.110.0",
            "direct": True,
            "dependencies": {
                "pydantic": {
                    "version": "2.7.0",
                    "direct": False,
                    "dependencies": {},
                },
                "starlette": {
                    "version": "0.36.3",
                    "direct": False,
                    "dependencies": {
                        "anyio": {
                            "version": "4.3.0",
                            "direct": False,
                            "dependencies": {},
                        }
                    },
                },
            },
        }
    }
