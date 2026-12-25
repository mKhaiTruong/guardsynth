"""Zones stay separate: imports may only go in the allowed direction.

    core  <-  llm  <-  policies/addon, policies/standard

A new folder that is not listed in ZONES fails the test, so somebody has to decide where it belongs.
"""

import ast
from pathlib import Path

import pytest

PKG = "guardsynth"
SRC = Path(__file__).resolve().parents[2] / "src"

# zone -> zones it may import, besides itself
ZONES = {
    "core": set(),
    "llm": {"core"},
    "policies.addon": {"core", "llm"},
    "policies.standard": {"core", "llm"},
}


def zone_of(module: str) -> str | None:
    """guardsynth.policies.addon.prompts -> policies.addon. None when it is outside every zone."""
    inside = module.removeprefix(f"{PKG}.")
    return next((z for z in ZONES if inside == z or inside.startswith(f"{z}.")), None)


def imported_modules(py: Path, src: Path) -> set[str]:
    """Full names of everything the file imports, with relative imports resolved."""
    package = list(py.relative_to(src).parts[:-1])
    names = set()
    for node in ast.walk(ast.parse(py.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            # "from ..policies import standard" names the zone only in the imported part
            names.update(f"{module}.{a.name}" for a in node.names)
    return names


def violations(zone: str, src: Path = SRC) -> list[str]:
    allowed = ZONES[zone] | {zone}
    bad = []
    for py in (src / PKG / zone.replace(".", "/")).rglob("*.py"):
        for name in sorted(imported_modules(py, src)):
            if name.startswith(f"{PKG}.policies") and zone_of(name) is None:
                bad.append(f"{py.name} imports {name}: import from one policy folder, not from policies")
            elif zone_of(name) and zone_of(name) not in allowed:
                bad.append(f"{py.name} imports {name}: {zone} may only import {sorted(allowed)}")
    return bad


def test_every_folder_belongs_to_a_zone():
    root = SRC / PKG
    folders = {p.name for p in root.iterdir() if (p / "__init__.py").exists()} - {"policies"}
    folders |= {f"policies.{p.name}" for p in (root / "policies").iterdir() if (p / "__init__.py").exists()}
    assert folders == set(ZONES)


@pytest.mark.parametrize("zone", ZONES)
def test_imports_stay_in_their_lane(zone):
    assert not violations(zone)


@pytest.mark.parametrize(
    "zone, line",
    [
        ("policies.addon", "from ..standard import prompts"),
        ("policies.addon", "from .. import standard"),
        ("policies.standard", "import guardsynth.policies.addon.prompts"),
        ("policies.standard", "from guardsynth.policies import addon"),
        ("core", "from ..llm import client"),
        ("llm", "from ..policies.addon import topics"),
    ],
)
def test_a_forbidden_import_is_caught(tmp_path, zone, line):
    folder = tmp_path / PKG / zone.replace(".", "/")
    folder.mkdir(parents=True)
    (folder / "bad.py").write_text(line + "\n", encoding="utf-8")
    assert violations(zone, tmp_path)
