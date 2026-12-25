# Adding the second person

`main` is locked by the rule in `.github/rulesets/main.json`, for the repo owner too: no direct push, no force push,
no deletion, and merging needs one approval. A new commit after the approval cancels it.
GitHub never lets authors approve their own pull request, so the approval always comes from the other person.

**1. Invite the teammate** (write access: can push branches and approve pull requests)

```bash
gh api -X PUT repos/mKhaiTruong/guardsynth/collaborators/TEAMMATE
```

**2. Open a pull request** that puts their username in `.github/CODEOWNERS` (uncomment the lines) and in the tables in `README.md` and `AGENTS.md`.
The teammate approves it. This is also the first real test of the rule.

## Changing the rule

Edit the JSON through a pull request, then the owner applies it:

```bash
gh api repos/mKhaiTruong/guardsynth/rulesets --jq '.[] | "\(.id) \(.name) \(.enforcement)"'
gh api -X PUT repos/mKhaiTruong/guardsynth/rulesets/ID --input .github/rulesets/main.json
```

The rule only works while the repo is public, or when the owner has GitHub Pro.
