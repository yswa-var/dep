from __future__ import annotations

from pathlib import Path
import re
import tomllib

import networkx as nx


_NAME_SPLIT_RE = re.compile(r"\s*(?:\[|;|<|>|=|!|~|\(|@|\s)\s*")
_EXTRA_RE = re.compile(r"\[[^\]]*\]")


def normalize_package_name(name: str) -> str:
    """Normalize package names the same way Python package indexes do."""
    return re.sub(r"[-_.]+", "-", name).lower()


def dependency_name(requirement: str) -> str:
    """Extract a package name from a dependency requirement string."""
    cleaned = _EXTRA_RE.sub("", requirement).strip()
    return normalize_package_name(_NAME_SPLIT_RE.split(cleaned, maxsplit=1)[0])


class DependencyGraph:
    """Build and query a dependency graph from pyproject.toml and uv.lock.

    Edges point from a package to the packages it depends on. This makes the
    normal dependency tree a straightforward successor traversal, while impact
    analysis is a predecessor traversal.
    """

    def __init__(
        self,
        project_path: str | Path = ".",
        pyproject_path: str | Path | None = None,
        lock_path: str | Path | None = None,
    ) -> None:
        self.project_path = Path(project_path)
        self.pyproject_path = (
            Path(pyproject_path) if pyproject_path is not None else self.project_path / "pyproject.toml"
        )
        self.lock_path = Path(lock_path) if lock_path is not None else self.project_path / "uv.lock"

        self.project_name: str | None = None
        self.direct_dependencies: set[str] = set()
        self.lock_packages: dict[str, dict] = {}
        self.graph = nx.DiGraph()

        self.parse_pyproject()
        self.parse_uv_lock()
        self.build_graph()

    def parse_pyproject(self) -> set[str]:
        """Parse direct runtime dependencies from pyproject.toml."""
        if not self.pyproject_path.exists():
            self.direct_dependencies = set()
            return self.direct_dependencies

        with self.pyproject_path.open("rb") as file:
            data = tomllib.load(file)

        project = data.get("project", {})
        self.project_name = (
            normalize_package_name(project["name"])
            if isinstance(project.get("name"), str)
            else None
        )
        dependencies = project.get("dependencies", [])
        self.direct_dependencies = {
            dependency_name(requirement)
            for requirement in dependencies
            if isinstance(requirement, str) and dependency_name(requirement)
        }
        return self.direct_dependencies

    def parse_uv_lock(self) -> dict[str, dict]:
        """Parse the resolved package graph from uv.lock."""
        if not self.lock_path.exists():
            self.lock_packages = {}
            return self.lock_packages

        with self.lock_path.open("rb") as file:
            data = tomllib.load(file)

        packages: dict[str, dict] = {}
        for package in data.get("package", []):
            if not isinstance(package, dict) or "name" not in package:
                continue

            name = normalize_package_name(str(package["name"]))
            if name == self.project_name:
                continue

            package_dependencies = []
            for dependency in package.get("dependencies", []):
                dependency_name_value = self._lock_dependency_name(dependency)
                if dependency_name_value:
                    package_dependencies.append(dependency_name_value)

            packages[name] = {
                **package,
                "name": name,
                "dependencies": package_dependencies,
            }

        self.lock_packages = packages
        return self.lock_packages

    def build_graph(self) -> nx.DiGraph:
        """Build a NetworkX directed graph from parsed dependency metadata."""
        graph = nx.DiGraph()

        for name, package in self.lock_packages.items():
            graph.add_node(
                name,
                version=package.get("version"),
                direct=name in self.direct_dependencies,
            )

        for direct_dependency in self.direct_dependencies:
            graph.add_node(direct_dependency, direct=True)

        for name, package in self.lock_packages.items():
            for dependency in package["dependencies"]:
                graph.add_node(dependency, direct=dependency in self.direct_dependencies)
                graph.add_edge(name, dependency)

        self.graph = graph
        return self.graph

    def explain(self, package: str) -> list[list[str]]:
        """Return dependency paths explaining why a package is present."""
        target = normalize_package_name(package)
        if target not in self.graph:
            return []

        if target in self.direct_dependencies:
            return [[target]]

        paths: list[list[str]] = []
        for direct_dependency in sorted(self.direct_dependencies):
            if direct_dependency not in self.graph:
                continue
            try:
                paths.extend(nx.all_simple_paths(self.graph, direct_dependency, target))
            except nx.NetworkXNoPath:
                continue

        return sorted(paths, key=lambda path: (len(path), path))

    def impact(self, package: str) -> list[str]:
        """Return packages that directly or transitively depend on package."""
        target = normalize_package_name(package)
        if target not in self.graph:
            return []

        impacted = nx.ancestors(self.graph, target)
        return sorted(impacted)

    def prune(self) -> list[str]:
        """Return resolved packages that are not reachable from direct deps."""
        reachable: set[str] = set()
        for direct_dependency in self.direct_dependencies:
            if direct_dependency not in self.graph:
                continue
            reachable.add(direct_dependency)
            reachable.update(nx.descendants(self.graph, direct_dependency))

        locked_packages = set(self.lock_packages)
        return sorted(locked_packages - reachable)

    def get_dependency_tree(
        self,
        package: str | None = None,
        *,
        max_depth: int | None = None,
    ) -> dict[str, dict]:
        """Build a nested dependency tree for a package or all direct deps."""
        roots = [normalize_package_name(package)] if package else sorted(self.direct_dependencies)
        return {
            root: self._tree_for(root, seen=(), max_depth=max_depth)
            for root in roots
            if root in self.graph
        }

    def _tree_for(
        self,
        package: str,
        *,
        seen: tuple[str, ...],
        max_depth: int | None,
    ) -> dict:
        node = self.graph.nodes[package]
        current_path = (*seen, package)

        tree = {
            "version": node.get("version"),
            "direct": bool(node.get("direct", False)),
            "dependencies": {},
        }

        if max_depth is not None and len(seen) >= max_depth:
            return tree

        for dependency in sorted(self.graph.successors(package)):
            if dependency in current_path:
                tree["dependencies"][dependency] = {
                    "version": self.graph.nodes[dependency].get("version"),
                    "direct": bool(self.graph.nodes[dependency].get("direct", False)),
                    "cycle": True,
                    "dependencies": {},
                }
                continue

            tree["dependencies"][dependency] = self._tree_for(
                dependency,
                seen=current_path,
                max_depth=max_depth,
            )

        return tree

    @staticmethod
    def _lock_dependency_name(dependency: object) -> str | None:
        if isinstance(dependency, str):
            return dependency_name(dependency)

        if isinstance(dependency, dict) and "name" in dependency:
            return normalize_package_name(str(dependency["name"]))

        return None


__all__ = ["DependencyGraph", "dependency_name", "normalize_package_name"]
