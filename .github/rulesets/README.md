# Branch ruleset

`main.json` protects the `main` branch:

- no direct pushes by contributors — changes go through a pull request
- **1 approving review** required, and the approval must come from someone other
  than the last person who pushed
- stale approvals are dismissed when new commits are pushed
- CI must pass (`hassfest` and `hacs`, from `.github/workflows/validate.yml`)
- the branch cannot be deleted or force-pushed
- **repository admins bypass everything** — that's how you keep pushing
  directly; everyone else (write/triage/read) cannot

## Apply with the GitHub UI

Settings → Rules → Rulesets → **New branch ruleset**, then:

| setting | value |
|---|---|
| Name | Protect main |
| Enforcement | Active |
| Target branches | Include default branch |
| Bypass list | Repository admin |
| Rules | Restrict deletions, Block force pushes, Require a pull request before merging, Require status checks to pass |

Under *Require a pull request*: 1 approval, dismiss stale approvals,
require approval of the most recent reviewable push, require conversation
resolution.
Under *Require status checks*: add `hassfest` and `hacs`, tick *Require branches
to be up to date*.

## Apply with the API

Needs a fine-grained token with **Administration: write** on the repository.

```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/SanderVO/notty-ha/rulesets \
  -d @.github/rulesets/main.json
```

If you install the GitHub CLI instead:

```bash
brew install gh && gh auth login
gh api --method POST repos/SanderVO/notty-ha/rulesets \
  --input .github/rulesets/main.json
```

## Verify

```bash
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/repos/SanderVO/notty-ha/rulesets
```

## Notes

- Status checks only become selectable after the workflow has run at least once
  on a pull request. If GitHub refuses the ruleset, drop the
  `required_status_checks` rule, apply, and add the checks via the UI once they
  appear in the list.
- Rulesets on **private** repositories need GitHub Pro/Team; public repositories
  are fine on the free plan.
- The admin bypass is deliberate: without it, you could lock yourself out of
  your own repository.
