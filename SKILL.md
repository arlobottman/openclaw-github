---
name: github
description: |
  Full GitHub integration — manage repos, issues, pull requests, files, commits, releases, and search code. Use when asked to interact with GitHub in any way: browsing repos, reading or creating issues and PRs, reading or writing files in a repo, reviewing commits or diffs, creating releases, or searching GitHub. Requires a GITHUB_TOKEN environment variable set to a personal access token with appropriate scopes.
---

# GitHub Skill

Manage GitHub fully using `scripts/github_tools.py`. See `references/api.md` for query syntax, search patterns, and workflow notes.

## Setup

Set `GITHUB_TOKEN=ghp_...` in the environment. Token needs scopes:
- `repo` — full repo access (issues, PRs, files, releases)
- `read:org` — if accessing org repos

## Repos

```bash
# List your repos
python3 github_tools.py repo list
python3 github_tools.py repo list --org myorg --limit 50

# Get repo details
python3 github_tools.py repo get owner/repo

# Create a repo
python3 github_tools.py repo create my-new-repo --description "Cool project" --init --license mit
python3 github_tools.py repo create secret-project --private --init

# Search GitHub repos
python3 github_tools.py repo search "openai agent python" --limit 5
```

## Issues

```bash
# List issues
python3 github_tools.py issue list owner/repo
python3 github_tools.py issue list owner/repo --state all --label "bug" --limit 10

# Read an issue with comments
python3 github_tools.py issue get owner/repo 42

# Create an issue
python3 github_tools.py issue create owner/repo \
  --title "Bug: login fails on mobile" \
  --body "Steps to reproduce..." \
  --labels "bug,mobile"

# Comment and close
python3 github_tools.py issue comment owner/repo 42 --body "Fixed in #45, closing."
python3 github_tools.py issue close owner/repo 42 --reason completed
```

## Pull Requests

```bash
# List PRs
python3 github_tools.py pr list owner/repo
python3 github_tools.py pr list owner/repo --state closed

# Review a PR (with changed files)
python3 github_tools.py pr get owner/repo 17

# Create a PR
python3 github_tools.py pr create owner/repo \
  --title "feat: add dark mode" \
  --head feature/dark-mode \
  --base main \
  --body "## What changed\n- Added dark mode toggle\n- Updated CSS vars"

# Merge a PR
python3 github_tools.py pr merge owner/repo 17 --method squash --title "feat: add dark mode"
```

## Files

```bash
# Read a file
python3 github_tools.py file read owner/repo README.md
python3 github_tools.py file read owner/repo src/   # lists directory
python3 github_tools.py file read owner/repo config.py --ref feature/branch

# Write a file (creates or updates automatically)
python3 github_tools.py file write owner/repo README.md \
  --content "# My Project\n\nAwesome stuff." \
  --message "Update README" \
  --branch main
```

## Commits

```bash
python3 github_tools.py commit list owner/repo --branch main --limit 10
python3 github_tools.py commit get owner/repo abc1234
```

## Releases

```bash
python3 github_tools.py release list owner/repo

python3 github_tools.py release create owner/repo \
  --tag v1.0.0 \
  --name "v1.0.0 — Initial Release" \
  --notes "## What's new\n- Feature A\n- Feature B\n- Bug fixes" \
  --target main
```

## Search

```bash
# Search code across GitHub
python3 github_tools.py search code "NOTION_TOKEN language:python"
python3 github_tools.py search code "openclaw skill" --limit 5

# Search issues and PRs
python3 github_tools.py search issues "is:open is:pr label:bug" --limit 10
python3 github_tools.py search issues "is:issue is:open repo:owner/repo" --limit 20
```

## Wow-Factor Patterns

**Full repo health check:**
1. `repo get owner/repo` — stars, forks, open issues
2. `issue list owner/repo --label bug` — open bugs
3. `pr list owner/repo` — pending reviews
4. `commit list owner/repo --limit 5` — recent activity
5. Synthesize into a structured summary

**Create a new project from scratch:**
1. `repo create my-project --init --license mit`
2. `file write` README, .gitignore, initial source files
3. `release create` v0.1.0 with release notes

**Automated issue triage:**
1. `issue list owner/repo --state open --limit 50`
2. `issue get` each one to read body + comments
3. Categorize, then `issue comment` with triage notes and apply labels

**Code review assist:**
1. `pr get owner/repo <number>` — get changed files
2. `file read` each changed file to understand context
3. Summarize changes and flag potential issues
