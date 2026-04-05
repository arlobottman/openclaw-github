#!/usr/bin/env python3
"""
Arlo GitHub Tools — GitHub API helper for OpenClaw agents
Usage: python3 github_tools.py <command> [options]

Commands:
  repo list       List repos for authenticated user or an org
  repo get        Get repo details (stars, forks, description, topics)
  repo create     Create a new repository
  repo search     Search GitHub repos by query

  issue list      List issues for a repo
  issue get       Get a single issue with comments
  issue create    Create a new issue
  issue comment   Add a comment to an issue
  issue close     Close an issue

  pr list         List pull requests
  pr get          Get a single PR with diff summary
  pr create       Create a pull request
  pr merge        Merge a pull request

  file read       Read a file's contents from a repo
  file write      Create or update a file in a repo

  commit list     List recent commits on a branch
  commit get      Get a single commit's details and diff

  release list    List releases for a repo
  release create  Create a new release

  search code     Search code across GitHub
  search issues   Search issues/PRs across GitHub
"""

import argparse
import base64
import json
import os
import sys
import urllib.request
import urllib.error
import urllib.parse


def get_token():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print(json.dumps({"error": "No GitHub token found. Set GITHUB_TOKEN or GH_TOKEN env var."}))
        sys.exit(1)
    return token


def gh_request(method, path, body=None, token=None, accept=None):
    if token is None:
        token = get_token()
    if path.startswith("http"):
        url = path
    else:
        url = f"https://api.github.com{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": accept or "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        try:
            error_body = json.loads(e.read())
            msg = error_body.get("message", str(e))
        except Exception:
            msg = str(e)
        print(json.dumps({"error": msg, "status": e.code}))
        sys.exit(1)


# ── REPO ──────────────────────────────────────────────────────────────────────

def cmd_repo_list(args):
    if args.org:
        path = f"/orgs/{args.org}/repos?per_page={args.limit}&sort=updated"
    else:
        path = f"/user/repos?per_page={args.limit}&sort=updated&affiliation=owner"
    result = gh_request("GET", path)
    repos = [{
        "name": r["full_name"],
        "description": r.get("description", ""),
        "stars": r["stargazers_count"],
        "forks": r["forks_count"],
        "language": r.get("language", ""),
        "private": r["private"],
        "url": r["html_url"],
        "updated": r["updated_at"],
    } for r in result]
    print(json.dumps({"repos": repos, "count": len(repos)}, indent=2))


def cmd_repo_get(args):
    r = gh_request("GET", f"/repos/{args.repo}")
    print(json.dumps({
        "name": r["full_name"],
        "description": r.get("description", ""),
        "stars": r["stargazers_count"],
        "forks": r["forks_count"],
        "watchers": r["watchers_count"],
        "language": r.get("language", ""),
        "topics": r.get("topics", []),
        "default_branch": r["default_branch"],
        "open_issues": r["open_issues_count"],
        "private": r["private"],
        "url": r["html_url"],
        "clone_url": r["clone_url"],
        "created": r["created_at"],
        "updated": r["updated_at"],
        "license": r["license"]["name"] if r.get("license") else None,
    }, indent=2))


def cmd_repo_create(args):
    body = {
        "name": args.name,
        "description": args.description or "",
        "private": args.private,
        "auto_init": args.init,
    }
    if args.gitignore:
        body["gitignore_template"] = args.gitignore
    if args.license:
        body["license_template"] = args.license
    r = gh_request("POST", "/user/repos", body)
    print(json.dumps({
        "name": r["full_name"],
        "url": r["html_url"],
        "clone_url": r["clone_url"],
        "default_branch": r["default_branch"],
        "created": r["created_at"],
    }, indent=2))


def cmd_repo_search(args):
    q = urllib.parse.quote(args.query)
    result = gh_request("GET", f"/search/repositories?q={q}&sort=stars&per_page={args.limit}")
    repos = [{
        "name": r["full_name"],
        "description": r.get("description", ""),
        "stars": r["stargazers_count"],
        "language": r.get("language", ""),
        "url": r["html_url"],
        "updated": r["updated_at"],
    } for r in result.get("items", [])]
    print(json.dumps({"results": repos, "total": result.get("total_count", 0)}, indent=2))


# ── ISSUE ─────────────────────────────────────────────────────────────────────

def cmd_issue_list(args):
    params = f"state={args.state}&per_page={args.limit}&sort=updated"
    if args.label:
        params += f"&labels={urllib.parse.quote(args.label)}"
    result = gh_request("GET", f"/repos/{args.repo}/issues?{params}")
    issues = [{
        "number": i["number"],
        "title": i["title"],
        "state": i["state"],
        "author": i["user"]["login"],
        "labels": [l["name"] for l in i.get("labels", [])],
        "comments": i["comments"],
        "created": i["created_at"],
        "updated": i["updated_at"],
        "url": i["html_url"],
    } for i in result if "pull_request" not in i]  # exclude PRs
    print(json.dumps({"issues": issues, "count": len(issues)}, indent=2))


def cmd_issue_get(args):
    i = gh_request("GET", f"/repos/{args.repo}/issues/{args.number}")
    comments_raw = gh_request("GET", f"/repos/{args.repo}/issues/{args.number}/comments?per_page=20")
    comments = [{"author": c["user"]["login"], "body": c["body"], "created": c["created_at"]} for c in comments_raw]
    print(json.dumps({
        "number": i["number"],
        "title": i["title"],
        "state": i["state"],
        "author": i["user"]["login"],
        "body": i.get("body", ""),
        "labels": [l["name"] for l in i.get("labels", [])],
        "assignees": [a["login"] for a in i.get("assignees", [])],
        "comments": comments,
        "url": i["html_url"],
        "created": i["created_at"],
        "updated": i["updated_at"],
    }, indent=2))


def cmd_issue_create(args):
    body = {"title": args.title, "body": args.body or ""}
    if args.labels:
        body["labels"] = [l.strip() for l in args.labels.split(",")]
    if args.assignees:
        body["assignees"] = [a.strip() for a in args.assignees.split(",")]
    i = gh_request("POST", f"/repos/{args.repo}/issues", body)
    print(json.dumps({"number": i["number"], "url": i["html_url"], "title": i["title"]}, indent=2))


def cmd_issue_comment(args):
    c = gh_request("POST", f"/repos/{args.repo}/issues/{args.number}/comments", {"body": args.body})
    print(json.dumps({"comment_id": c["id"], "url": c["html_url"]}, indent=2))


def cmd_issue_close(args):
    body = {"state": "closed"}
    if args.reason:
        body["state_reason"] = args.reason
    i = gh_request("PATCH", f"/repos/{args.repo}/issues/{args.number}", body)
    print(json.dumps({"number": i["number"], "state": i["state"], "url": i["html_url"]}, indent=2))


# ── PR ────────────────────────────────────────────────────────────────────────

def cmd_pr_list(args):
    result = gh_request("GET", f"/repos/{args.repo}/pulls?state={args.state}&per_page={args.limit}&sort=updated")
    prs = [{
        "number": p["number"],
        "title": p["title"],
        "state": p["state"],
        "author": p["user"]["login"],
        "base": p["base"]["ref"],
        "head": p["head"]["ref"],
        "draft": p.get("draft", False),
        "mergeable": p.get("mergeable"),
        "created": p["created_at"],
        "url": p["html_url"],
    } for p in result]
    print(json.dumps({"prs": prs, "count": len(prs)}, indent=2))


def cmd_pr_get(args):
    p = gh_request("GET", f"/repos/{args.repo}/pulls/{args.number}")
    files = gh_request("GET", f"/repos/{args.repo}/pulls/{args.number}/files?per_page=30")
    changed_files = [{"filename": f["filename"], "status": f["status"], "additions": f["additions"], "deletions": f["deletions"]} for f in files]
    print(json.dumps({
        "number": p["number"],
        "title": p["title"],
        "state": p["state"],
        "author": p["user"]["login"],
        "body": p.get("body", ""),
        "base": p["base"]["ref"],
        "head": p["head"]["ref"],
        "draft": p.get("draft", False),
        "mergeable": p.get("mergeable"),
        "additions": p.get("additions", 0),
        "deletions": p.get("deletions", 0),
        "changed_files": changed_files,
        "url": p["html_url"],
        "created": p["created_at"],
    }, indent=2))


def cmd_pr_create(args):
    body = {
        "title": args.title,
        "body": args.body or "",
        "head": args.head,
        "base": args.base,
        "draft": args.draft,
    }
    p = gh_request("POST", f"/repos/{args.repo}/pulls", body)
    print(json.dumps({"number": p["number"], "url": p["html_url"], "title": p["title"]}, indent=2))


def cmd_pr_merge(args):
    body = {"merge_method": args.method, "commit_title": args.title or ""}
    result = gh_request("PUT", f"/repos/{args.repo}/pulls/{args.number}/merge", body)
    print(json.dumps({"merged": result.get("merged", False), "message": result.get("message", ""), "sha": result.get("sha", "")}, indent=2))


# ── FILE ──────────────────────────────────────────────────────────────────────

def cmd_file_read(args):
    ref = f"?ref={args.ref}" if args.ref else ""
    result = gh_request("GET", f"/repos/{args.repo}/contents/{args.path}{ref}")
    if result.get("type") == "dir":
        entries = [{"name": f["name"], "type": f["type"], "size": f.get("size", 0), "path": f["path"]} for f in result]
        print(json.dumps({"type": "directory", "entries": entries}, indent=2))
    else:
        content = base64.b64decode(result["content"]).decode("utf-8", errors="replace")
        print(json.dumps({
            "path": result["path"],
            "size": result["size"],
            "sha": result["sha"],
            "content": content,
            "url": result["html_url"],
        }, indent=2))


def cmd_file_write(args):
    # Get current SHA if file exists (needed for updates)
    sha = None
    try:
        ref = f"?ref={args.branch}" if args.branch else ""
        existing = gh_request("GET", f"/repos/{args.repo}/contents/{args.path}{ref}")
        sha = existing.get("sha")
    except SystemExit:
        pass  # File doesn't exist yet — create it

    content = args.content or (sys.stdin.read() if not sys.stdin.isatty() else "")
    encoded = base64.b64encode(content.encode()).decode()

    body = {
        "message": args.message or f"{'Update' if sha else 'Create'} {args.path}",
        "content": encoded,
    }
    if sha:
        body["sha"] = sha
    if args.branch:
        body["branch"] = args.branch

    result = gh_request("PUT", f"/repos/{args.repo}/contents/{args.path}", body)
    commit = result.get("commit", {})
    print(json.dumps({
        "path": args.path,
        "action": "updated" if sha else "created",
        "commit_sha": commit.get("sha", ""),
        "url": result.get("content", {}).get("html_url", ""),
    }, indent=2))


# ── COMMIT ────────────────────────────────────────────────────────────────────

def cmd_commit_list(args):
    params = f"per_page={args.limit}"
    if args.branch:
        params += f"&sha={args.branch}"
    result = gh_request("GET", f"/repos/{args.repo}/commits?{params}")
    commits = [{
        "sha": c["sha"][:7],
        "message": c["commit"]["message"].split("\n")[0],
        "author": c["commit"]["author"]["name"],
        "date": c["commit"]["author"]["date"],
        "url": c["html_url"],
    } for c in result]
    print(json.dumps({"commits": commits, "count": len(commits)}, indent=2))


def cmd_commit_get(args):
    c = gh_request("GET", f"/repos/{args.repo}/commits/{args.sha}")
    files = [{"filename": f["filename"], "status": f["status"], "additions": f["additions"], "deletions": f["deletions"]} for f in c.get("files", [])]
    print(json.dumps({
        "sha": c["sha"][:7],
        "message": c["commit"]["message"],
        "author": c["commit"]["author"]["name"],
        "date": c["commit"]["author"]["date"],
        "additions": c["stats"]["additions"],
        "deletions": c["stats"]["deletions"],
        "files": files,
        "url": c["html_url"],
    }, indent=2))


# ── RELEASE ───────────────────────────────────────────────────────────────────

def cmd_release_list(args):
    result = gh_request("GET", f"/repos/{args.repo}/releases?per_page={args.limit}")
    releases = [{
        "tag": r["tag_name"],
        "name": r["name"],
        "draft": r["draft"],
        "prerelease": r["prerelease"],
        "published": r.get("published_at", ""),
        "url": r["html_url"],
        "body": r.get("body", "")[:200],
    } for r in result]
    print(json.dumps({"releases": releases, "count": len(releases)}, indent=2))


def cmd_release_create(args):
    body = {
        "tag_name": args.tag,
        "name": args.name or args.tag,
        "body": args.notes or "",
        "draft": args.draft,
        "prerelease": args.prerelease,
    }
    if args.target:
        body["target_commitish"] = args.target
    r = gh_request("POST", f"/repos/{args.repo}/releases", body)
    print(json.dumps({"tag": r["tag_name"], "url": r["html_url"], "id": r["id"]}, indent=2))


# ── SEARCH ────────────────────────────────────────────────────────────────────

def cmd_search_code(args):
    q = urllib.parse.quote(args.query)
    result = gh_request("GET", f"/search/code?q={q}&per_page={args.limit}")
    items = [{
        "repo": i["repository"]["full_name"],
        "path": i["path"],
        "url": i["html_url"],
    } for i in result.get("items", [])]
    print(json.dumps({"results": items, "total": result.get("total_count", 0)}, indent=2))


def cmd_search_issues(args):
    q = urllib.parse.quote(args.query)
    result = gh_request("GET", f"/search/issues?q={q}&per_page={args.limit}&sort=updated")
    items = [{
        "number": i["number"],
        "title": i["title"],
        "repo": i["repository_url"].split("/repos/")[1] if "/repos/" in i.get("repository_url", "") else "",
        "state": i["state"],
        "author": i["user"]["login"],
        "url": i["html_url"],
        "updated": i["updated_at"],
    } for i in result.get("items", [])]
    print(json.dumps({"results": items, "total": result.get("total_count", 0)}, indent=2))


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="GitHub API tools for OpenClaw agents")
    sub = parser.add_subparsers(dest="command")

    # repo
    p_repo = sub.add_parser("repo")
    repo_sub = p_repo.add_subparsers(dest="subcommand")

    p = repo_sub.add_parser("list")
    p.add_argument("--org", help="Organization name (defaults to authenticated user)")
    p.add_argument("--limit", type=int, default=20)

    p = repo_sub.add_parser("get")
    p.add_argument("repo", help="owner/repo")

    p = repo_sub.add_parser("create")
    p.add_argument("name")
    p.add_argument("--description", default="")
    p.add_argument("--private", action="store_true")
    p.add_argument("--init", action="store_true", help="Initialize with README")
    p.add_argument("--gitignore", help="Gitignore template (e.g. Python, Node)")
    p.add_argument("--license", help="License template (e.g. mit, apache-2.0)")

    p = repo_sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)

    # issue
    p_issue = sub.add_parser("issue")
    issue_sub = p_issue.add_subparsers(dest="subcommand")

    p = issue_sub.add_parser("list")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--state", choices=["open", "closed", "all"], default="open")
    p.add_argument("--label")
    p.add_argument("--limit", type=int, default=20)

    p = issue_sub.add_parser("get")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("number", type=int)

    p = issue_sub.add_parser("create")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--title", required=True)
    p.add_argument("--body", default="")
    p.add_argument("--labels", help="Comma-separated labels")
    p.add_argument("--assignees", help="Comma-separated usernames")

    p = issue_sub.add_parser("comment")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("number", type=int)
    p.add_argument("--body", required=True)

    p = issue_sub.add_parser("close")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("number", type=int)
    p.add_argument("--reason", choices=["completed", "not_planned"], default="completed")

    # pr
    p_pr = sub.add_parser("pr")
    pr_sub = p_pr.add_subparsers(dest="subcommand")

    p = pr_sub.add_parser("list")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--state", choices=["open", "closed", "all"], default="open")
    p.add_argument("--limit", type=int, default=20)

    p = pr_sub.add_parser("get")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("number", type=int)

    p = pr_sub.add_parser("create")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--title", required=True)
    p.add_argument("--head", required=True, help="Source branch")
    p.add_argument("--base", default="main", help="Target branch")
    p.add_argument("--body", default="")
    p.add_argument("--draft", action="store_true")

    p = pr_sub.add_parser("merge")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("number", type=int)
    p.add_argument("--method", choices=["merge", "squash", "rebase"], default="squash")
    p.add_argument("--title", help="Commit title")

    # file
    p_file = sub.add_parser("file")
    file_sub = p_file.add_subparsers(dest="subcommand")

    p = file_sub.add_parser("read")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("path", help="File path in repo")
    p.add_argument("--ref", help="Branch, tag, or commit SHA")

    p = file_sub.add_parser("write")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("path", help="File path in repo")
    p.add_argument("--content", help="File content (or pipe via stdin)")
    p.add_argument("--message", help="Commit message")
    p.add_argument("--branch", help="Target branch (defaults to default branch)")

    # commit
    p_commit = sub.add_parser("commit")
    commit_sub = p_commit.add_subparsers(dest="subcommand")

    p = commit_sub.add_parser("list")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--branch")
    p.add_argument("--limit", type=int, default=20)

    p = commit_sub.add_parser("get")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("sha")

    # release
    p_release = sub.add_parser("release")
    release_sub = p_release.add_subparsers(dest="subcommand")

    p = release_sub.add_parser("list")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--limit", type=int, default=10)

    p = release_sub.add_parser("create")
    p.add_argument("repo", help="owner/repo")
    p.add_argument("--tag", required=True)
    p.add_argument("--name")
    p.add_argument("--notes", help="Release notes (markdown)")
    p.add_argument("--target", help="Target branch or commit")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--prerelease", action="store_true")

    # search
    p_search = sub.add_parser("search")
    search_sub = p_search.add_subparsers(dest="subcommand")

    p = search_sub.add_parser("code")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)

    p = search_sub.add_parser("issues")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()

    dispatch = {
        ("repo", "list"): cmd_repo_list,
        ("repo", "get"): cmd_repo_get,
        ("repo", "create"): cmd_repo_create,
        ("repo", "search"): cmd_repo_search,
        ("issue", "list"): cmd_issue_list,
        ("issue", "get"): cmd_issue_get,
        ("issue", "create"): cmd_issue_create,
        ("issue", "comment"): cmd_issue_comment,
        ("issue", "close"): cmd_issue_close,
        ("pr", "list"): cmd_pr_list,
        ("pr", "get"): cmd_pr_get,
        ("pr", "create"): cmd_pr_create,
        ("pr", "merge"): cmd_pr_merge,
        ("file", "read"): cmd_file_read,
        ("file", "write"): cmd_file_write,
        ("commit", "list"): cmd_commit_list,
        ("commit", "get"): cmd_commit_get,
        ("release", "list"): cmd_release_list,
        ("release", "create"): cmd_release_create,
        ("search", "code"): cmd_search_code,
        ("search", "issues"): cmd_search_issues,
    }

    key = (args.command, getattr(args, "subcommand", None))
    fn = dispatch.get(key)
    if not fn:
        parser.print_help()
        sys.exit(1)
    fn(args)


if __name__ == "__main__":
    main()
