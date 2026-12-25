# guardsynth: rules for Claude Code

Two people work here. The zone table in `README.md` says who owns which paths.

- Find out which zone the current user owns (compare `gh api user --jq .login` with `.github/CODEOWNERS`) and edit only there.
- A change is needed in someone else's zone: draft an issue for the user, do not edit the files.
- `src/guardsynth/core/schema.py` is the contract between both sides: do not change it without the user saying both people agreed.
- `policies/addon` and `policies/standard` never import each other. Code both need goes to `core/` or `llm/`.
- Work on a branch and open a pull request. Never push to `main`, never merge without an approval from the other person.
- This repo is public. Never commit generated data, API keys, private briefs, or names of people and organisations behind the project.
- Run `uv run --extra dev pytest` and `uv run --extra dev ruff check .` before saying a change is done.
