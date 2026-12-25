# guardsynth

Pipeline that generates labelled synthetic data for a chatbot guardrail, in Korean, Russian, Chinese and Japanese.
Each batch has positives (unsafe), hard negatives (sensitive but fine) and easy negatives.

## Who owns what

| Zone | Owner | Paths |
|---|---|---|
| 🟦 **add-on policy** | @mKhaiTruong | `src/guardsynth/policies/addon/` `tests/addon/` `evals/addon/` `docs/addon/` |
| 🟩 **standard policy** | teammate (to be added) | `src/guardsynth/policies/standard/` `tests/standard/` `evals/standard/` `docs/standard/` |
| 🤝 **shared** | @mKhaiTruong | everything else: `core/`, `llm/`, CI/CD, deployment, security, `.github/` |

- Each side generates **and** reviews its own data. Nothing in `addon/` imports `standard/`, or the other way round (a test checks this).
- Need something from the other zone, or see the other side stuck? Open an issue. Don't edit their files directly.
- Changing `core/schema.py` affects both sides: agree in an issue first.

Using an AI assistant? It gets these rules from [AGENTS.md](AGENTS.md) (Claude Code through `CLAUDE.md`).
The same map is in `.github/CODEOWNERS`; a test fails when the three disagree.

## Working on it

```bash
uv run --extra dev pytest
uv run --extra dev ruff check .
```

Every change to `main` goes through a pull request with one approval from the other person.
Details: [docs/shared/onboarding.md](docs/shared/onboarding.md).

Generated data goes to `data/` or `runs/`, which git ignores. Never commit it: it contains unsafe text.
