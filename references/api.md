# GitHub API Reference

Base URL: `https://api.github.com`
Auth: `Authorization: Bearer <token>`
Version: `X-GitHub-Api-Version: 2022-11-28`

## repo format
Always `owner/repo` — e.g. `arlobottman/openclaw-notion`

## Issue & PR State
- `open` (default), `closed`, `all`

## Issue Filter by Label
```bash
github_tools.py issue list owner/repo --label "bug"
github_tools.py issue list owner/repo --label "help wanted,good first issue"
```

## PR Merge Methods
- `squash` (default) — squash all commits into one
- `merge` — standard merge commit
- `rebase` — rebase and merge linearly

## File Write via stdin
```bash
echo "# Hello World" | python3 github_tools.py file write owner/repo README.md \
  --message "Update README" --branch main
```

## Search Query Syntax

**Code search:**
```
language:python "notion_tools" repo:arlobottman/openclaw-notion
extension:py GITHUB_TOKEN
```

**Issue/PR search:**
```
is:open is:pr repo:owner/repo label:bug
is:issue is:open assignee:username
is:pr is:merged merged:>2026-01-01
```

## Release Tag Naming
Convention: `v1.0.0`, `v1.2.3-beta`, `v2.0.0-rc1`

## Common Workflows

**Repo triage:**
1. `repo get owner/repo` — overview
2. `issue list owner/repo` — open issues
3. `pr list owner/repo` — open PRs

**File operations:**
- `file read` on a directory path lists contents
- `file write` auto-detects create vs update (no SHA needed)
- Always specify `--branch` when writing to non-default branch

**Creating a release:**
1. Ensure all changes are merged to main
2. `release create owner/repo --tag v1.0.0 --name "v1.0.0" --notes "## Changes\n- Feature X\n- Fix Y"`

## Rate Limits
- Authenticated: 5,000 requests/hour
- Search API: 30 requests/minute
- If rate limited, API returns 403 with `X-RateLimit-Reset` header
