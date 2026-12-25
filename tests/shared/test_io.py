import json

import pytest

from guardsynth.core.io import MANIFEST, check_manifest, file_hash, read_jsonl, write_jsonl, write_manifest
from guardsynth.core.schema import Sample


def gold(i: int, text: str = "안녕 Привет 你好 こんにちは") -> Sample:
    return Sample(id=f"g{i}", policy="addon", topic="t", lang="ko", kind="easy_negative", role="user",
                  text=text, source="gold_handwritten")  # fmt: skip


def test_jsonl_round_trip_stays_readable(tmp_path):
    path = tmp_path / "new" / "samples.jsonl"
    samples = [gold(1), gold(2, "line 1\nline 2")]
    write_jsonl(path, samples)
    assert read_jsonl(path) == samples
    raw = path.read_bytes()
    assert raw.count(b"\n") == 2 and b"\r" not in raw
    assert "안녕 Привет 你好 こんにちは" in raw.decode("utf-8")


def test_duplicate_id_is_rejected(tmp_path):
    path = tmp_path / "s.jsonl"
    with pytest.raises(ValueError, match="g1"):
        write_jsonl(path, [gold(1), gold(1)])
    assert not path.exists()
    line = json.dumps(gold(1).to_dict(), ensure_ascii=False)
    path.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="g1"):
        read_jsonl(path)


def test_read_error_names_the_line(tmp_path):
    path = tmp_path / "s.jsonl"
    good = json.dumps(gold(1).to_dict(), ensure_ascii=False)
    path.write_text(f"{good}\n\n{{broken\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"s\.jsonl:3"):
        read_jsonl(path)


def test_manifest_links_steps(tmp_path):
    a, b = tmp_path / "generate", tmp_path / "verify"
    write_jsonl(a / "samples.jsonl", [gold(1)])
    write_manifest(a, step="generate", config={"seed": 42})
    write_jsonl(b / "samples.jsonl", [gold(1)])
    write_manifest(b, step="verify", config={}, parent_dir=a)

    assert check_manifest(a)["parent"] is None
    assert check_manifest(a)["config"] == {"seed": 42}
    assert check_manifest(b)["parent"]["hash"] == file_hash(a / MANIFEST)


def test_edited_output_is_caught(tmp_path):
    write_jsonl(tmp_path / "samples.jsonl", [gold(1)])
    write_manifest(tmp_path, step="generate", config={})
    write_jsonl(tmp_path / "samples.jsonl", [gold(2)])
    with pytest.raises(ValueError, match="samples.jsonl"):
        check_manifest(tmp_path)


def test_unfinished_parent_and_empty_folder_are_rejected(tmp_path):
    out = tmp_path / "verify"
    with pytest.raises(ValueError):
        write_manifest(tmp_path, step="generate", config={})
    write_jsonl(out / "samples.jsonl", [gold(1)])
    with pytest.raises(FileNotFoundError):
        write_manifest(out, step="verify", config={}, parent_dir=tmp_path / "never_ran")
