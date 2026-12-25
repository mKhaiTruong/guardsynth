"""Read and write samples as jsonl, plus the manifest that links pipeline steps together.

Every step writes its own folder:
    runs/<run_id>/generate/   samples.jsonl + manifest.json
    runs/<run_id>/verify/     samples.jsonl + manifest.json  (parent = hash of the generate manifest)

The manifest is written last, so a folder without manifest.json is an unfinished step and the next step refuses it.
"""

import hashlib
import json
import subprocess
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from .schema import Sample

MANIFEST = "manifest.json"


def _check_unique(samples: list[Sample], path: Path):
    seen = set()
    for s in samples:
        if s.id in seen:
            raise ValueError(f"{path.name}: duplicate id {s.id!r}")
        seen.add(s.id)


def write_jsonl(path: str | Path, samples: Iterable[Sample]):
    path, samples = Path(path), list(samples)
    _check_unique(samples, path)

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for s in samples:
            # ensure_ascii=False keeps Korean, Russian, Chinese and Japanese readable in the file
            f.write(json.dumps(s.to_dict(), ensure_ascii=False) + "\n")


def read_jsonl(path: str | Path) -> list[Sample]:
    path = Path(path)
    samples = []
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                samples.append(Sample.from_dict(json.loads(line)))
            except (ValueError, TypeError) as e:
                raise ValueError(f"{path.name}:{n}: {e}") from e

    _check_unique(samples, path)
    return samples


def file_hash(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_state() -> str:
    """Short commit, plus "-dirty" when there are uncommitted changes. No git (Kaggle) -> "unknown"."""
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "."], text=True).strip()
        return commit + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def check_manifest(step_dir: str | Path) -> dict:
    """Read a manifest and compare the hash of every output file. Edited after the run -> ValueError."""
    step_dir = Path(step_dir)
    manifest = json.loads((step_dir / MANIFEST).read_text(encoding="utf-8"))
    for name, expected in manifest["outputs"].items():
        if file_hash(step_dir / name) != expected:
            raise ValueError(f"{step_dir / name} changed after its manifest, rerun step {manifest['step']!r}")
    return manifest


def write_manifest(
    out_dir: str | Path, step: str, config: dict, parent_dir: str | Path | None = None
) -> dict:
    """Call this after every jsonl file in out_dir is written.

    config: every parameter of the step (seed, model, prompt_version, ...).
    parent_dir: folder of the previous step, None for the first one.
    """
    out_dir = Path(out_dir)
    outputs = {p.name: file_hash(p) for p in sorted(out_dir.glob("*.jsonl"))}
    if not outputs:
        raise ValueError(f"{out_dir} has no jsonl file yet, write the data before the manifest")

    parent = None
    if parent_dir is not None:
        parent_dir = Path(parent_dir)
        check_manifest(parent_dir)
        parent = {"dir": parent_dir.as_posix(), "hash": file_hash(parent_dir / MANIFEST)}

    manifest = {
        "step": step,
        "config": config,
        "outputs": outputs,
        "parent": parent,
        "commit": git_state(),
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (out_dir / MANIFEST).write_text(text, encoding="utf-8", newline="\n")
    return manifest
