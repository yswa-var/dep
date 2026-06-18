from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from dep.graph import DependencyGraph, normalize_package_name


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dep",
        description="Inspect Python dependency graphs from pyproject.toml and uv.lock.",
    )
    parser.add_argument(
        "-C",
        "--project",
        default=".",
        type=Path,
        help="Project directory containing pyproject.toml and uv.lock.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    explain = subparsers.add_parser("explain", help="Trace dependency chains for a package.")
    explain.add_argument("package")

    impact = subparsers.add_parser("impact", help="Show packages that depend on a package.")
    impact.add_argument("package")

    subparsers.add_parser("prune", help="Find locked packages unused by direct dependencies.")
    subparsers.add_parser("info", help="Show overall dependency graph statistics.")

    return parser


def run(argv: Sequence[str] | None = None, *, console: Console | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output = console or Console()
    graph = DependencyGraph(args.project)

    if args.command == "explain":
        _render_explain(output, graph, args.package)
    elif args.command == "impact":
        _render_impact(output, graph, args.package)
    elif args.command == "prune":
        _render_prune(output, graph)
    elif args.command == "info":
        _render_info(output, graph)
    else:
        parser.error(f"unknown command: {args.command}")

    return 0


def main() -> None:
    raise SystemExit(run())


def _render_explain(console: Console, graph: DependencyGraph, package: str) -> None:
    normalized = normalize_package_name(package)
    paths = graph.explain(normalized)

    console.print(f"[bold cyan]Why is {normalized} here?[/bold cyan]")
    if not paths:
        console.print("[yellow]No dependency path found.[/yellow]")
        return

    for index, path in enumerate(paths, start=1):
        tree = Tree(f"[bold]Chain {index}[/bold]")
        branch = tree
        for item in path:
            branch = branch.add(_package_label(graph, item))
        console.print(tree)


def _render_impact(console: Console, graph: DependencyGraph, package: str) -> None:
    normalized = normalize_package_name(package)
    impacted = graph.impact(normalized)

    console.print(f"[bold cyan]What depends on {normalized}?[/bold cyan]")
    if not impacted:
        console.print("[yellow]No dependents found.[/yellow]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Package")
    table.add_column("Version")
    table.add_column("Type")
    for name in impacted:
        table.add_row(name, _version(graph, name), _dependency_type(graph, name))
    console.print(table)


def _render_prune(console: Console, graph: DependencyGraph) -> None:
    unused = graph.prune()

    console.print("[bold cyan]Unused locked packages[/bold cyan]")
    if not unused:
        console.print("[green]No unused packages found.[/green]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Package")
    table.add_column("Version")
    for name in unused:
        table.add_row(name, _version(graph, name))
    console.print(table)


def _render_info(console: Console, graph: DependencyGraph) -> None:
    direct_count = len(graph.direct_dependencies)
    resolved_count = len(graph.lock_packages)
    transitive_count = max(resolved_count - direct_count, 0)
    unused_count = len(graph.prune())

    table = Table(title="Dependency Graph", show_header=True, header_style="bold magenta")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Direct dependencies", str(direct_count))
    table.add_row("Resolved packages", str(resolved_count))
    table.add_row("Transitive packages", str(transitive_count))
    table.add_row("Dependency edges", str(graph.graph.number_of_edges()))
    table.add_row("Unused packages", str(unused_count))
    console.print(table)

    if graph.direct_dependencies:
        roots = Table(title="Direct Dependencies", show_header=True, header_style="bold magenta")
        roots.add_column("Package")
        roots.add_column("Version")
        for name in sorted(graph.direct_dependencies):
            roots.add_row(name, _version(graph, name))
        console.print(roots)


def _package_label(graph: DependencyGraph, package: str) -> str:
    version = _version(graph, package)
    marker = " [bold green](direct)[/bold green]" if package in graph.direct_dependencies else ""
    return f"[bold]{package}[/bold] [dim]{version}[/dim]{marker}"


def _dependency_type(graph: DependencyGraph, package: str) -> str:
    return "direct" if package in graph.direct_dependencies else "transitive"


def _version(graph: DependencyGraph, package: str) -> str:
    version = graph.graph.nodes.get(package, {}).get("version")
    return str(version) if version else "-"


if __name__ == "__main__":
    main()
