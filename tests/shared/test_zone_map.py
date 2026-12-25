"""The zone map is written in three places. This test fails when they stop saying the same thing."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CODEOWNERS = (ROOT / ".github/CODEOWNERS").read_text(encoding="utf-8")
# "# /path/ @TEAMMATE" counts too: those lines stay commented out until the teammate joins
PATHS = re.findall(r"^(?:# )?/(\S+/)\s+@", CODEOWNERS, flags=re.MULTILINE)


def test_both_policies_own_the_same_four_paths():
    addon = {p.replace("addon", "*") for p in PATHS if "addon" in p}
    standard = {p.replace("standard", "*") for p in PATHS if "standard" in p}
    assert addon == standard and len(addon) == 4


@pytest.mark.parametrize("path", PATHS)
def test_path_exists_and_is_in_every_map(path):
    assert (ROOT / path).is_dir()
    for doc in ("AGENTS.md", "README.md"):
        assert f"`{path}`" in (ROOT / doc).read_text(encoding="utf-8"), f"{doc} does not list {path}"


@pytest.mark.parametrize("folder", [".", "src/guardsynth/policies/addon", "src/guardsynth/policies/standard"])
def test_claude_reads_the_same_rules_as_other_tools(folder):
    """Claude Code skips AGENTS.md when a CLAUDE.md exists, so CLAUDE.md has to import it."""
    assert (ROOT / folder / "AGENTS.md").is_file()
    assert (ROOT / folder / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"
