from __future__ import annotations

import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PROJECT = ROOT / "tests" / "fixtures" / "sample_project"


def run_dep(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "dep", "-C", str(FIXTURE_PROJECT), *args],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
    )


def test_explain_command_traces_dependency_chain() -> None:
    result = run_dep("explain", "anyio")

    assert result.returncode == 0
    assert "Why is anyio here?" in result.stdout
    assert "fastapi" in result.stdout
    assert "starlette" in result.stdout
    assert "anyio" in result.stdout


def test_impact_command_shows_dependents() -> None:
    result = run_dep("impact", "anyio")

    assert result.returncode == 0
    assert "What depends on anyio?" in result.stdout
    assert "fastapi" in result.stdout
    assert "starlette" in result.stdout


def test_prune_command_finds_unused_locked_packages() -> None:
    result = run_dep("prune")

    assert result.returncode == 0
    assert "Unused locked packages" in result.stdout
    assert "unused" in result.stdout
    assert "1.0.0" in result.stdout


def test_info_command_shows_graph_statistics() -> None:
    result = run_dep("info")

    assert result.returncode == 0
    assert "Dependency Graph" in result.stdout
    assert "Direct dependencies" in result.stdout
    assert "Resolved packages" in result.stdout
    assert "Unused packages" in result.stdout
    assert "fastapi" in result.stdout
    assert "requests" in result.stdout
