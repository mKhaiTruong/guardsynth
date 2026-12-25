# guardsynth: read this before touching anything

Two people share this repo, each with their own AI assistant.
**Every path has one owner. You edit only the paths your user owns.**

## 1. Who is your user?

Run `gh api user --jq .login`.

| GitHub login | Owns |
|---|---|
| `mKhaiTruong` | 🟦 add-on policy and 🤝 shared |
| the other collaborator | 🟩 standard policy |

Command fails, or you are not sure? Ask your user. Do not guess.

## 2. Whose is it?

| Zone | Owner | Paths |
|---|---|---|
| 🟦 add-on policy | @mKhaiTruong | `src/guardsynth/policies/addon/` `tests/addon/` `evals/addon/` `docs/addon/` |
| 🟩 standard policy | teammate | `src/guardsynth/policies/standard/` `tests/standard/` `evals/standard/` `docs/standard/` |
| 🤝 shared | @mKhaiTruong | everything else: `core/`, `llm/`, `tests/shared/`, `docs/shared/`, `.github/`, files in the root |

Both policy folders have the same layout, so knowing one means knowing the other:

```
policies/<zone>/
├── topics.py    the topic list
├── prompts/     prompt files, file name = prompt version
├── generate/    writes samples
└── verify/      checks labels, removes duplicates
```

## 3. What you may do

| Situation | Do this |
|---|---|
| The file is in your user's zone | Edit it |
| The file is in another zone | Read it, never edit, move, rename or reformat it |
| You need a change in another zone | Draft a GitHub issue for its owner and show it to your user |
| Your user asks you to edit another zone | Say whose it is and offer the issue. Edit only if your user confirms the owner agreed |
| Both sides need the same code | It belongs in `core/` or `llm/`: draft an issue. `addon` and `standard` never import each other |
| `core/schema.py` | The contract between both sides. Change it only after both people agreed |
| Commands that rewrite files (formatters, search and replace) | Give them your zone's paths, never `.` |

## 4. Before you say it is done

1. `git status` and `git diff --stat origin/main`: every changed path is in your user's zone.
2. `uv run --extra dev pytest` and `uv run --extra dev ruff check .` pass.
3. Work is on a branch, with a pull request. `main` is locked: the other person has to approve.
4. This repo is public. Never commit generated data, API keys, private briefs, or names of people and organisations behind the project.
