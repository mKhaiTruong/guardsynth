# 🟩 Standard policy. Owner: teammate

**Your user is mKhaiTruong? This folder is read-only for you.** Draft an issue for the owner instead. Full rules: `AGENTS.md` in the repo root.

| Here | What goes in |
|---|---|
| `topics.py` | the topic list, used as `Sample.topic` |
| `prompts/` | one file per version (`generate_v1.md`); a used version is never edited, add a new one |
| `generate/` | topics + prompt + model -> `runs/<run_id>/generate/samples.jsonl` |
| `verify/` | checks those labels, removes duplicates -> `runs/<run_id>/verify/samples.jsonl` |

The rest of this zone: `tests/standard/`, `evals/standard/`, `docs/standard/`.
Use `guardsynth.core` for samples, jsonl and manifests, and `guardsynth.llm` for model calls.
