"""Incremental GitHub GraphQL harvester for public repositories."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any


REPO_FIELDS_FRAGMENT = """
  name
  nameWithOwner
  isFork
  isPrivate
  isArchived
  description
  url
  homepageUrl
  stargazerCount
  forkCount
  createdAt
  updatedAt
  pushedAt
  licenseInfo { spdxId }
  primaryLanguage { name color }
  repositoryTopics(first: 15) { nodes { topic { name } } }
  defaultBranchRef { name }
  citation: object(expression: "HEAD:CITATION.cff") { ... on Blob { text } }
  readmeMd: object(expression: "HEAD:README.md") { ... on Blob { text } }
  readmeLower: object(expression: "HEAD:readme.md") { ... on Blob { text } }
  readmeRst: object(expression: "HEAD:README.rst") { ... on Blob { text } }
  rootTree: object(expression: "HEAD:") { ... on Tree { entries { name type } } }
"""

PARENT_FIELDS_FRAGMENT = """
  name
  nameWithOwner
  isPrivate
  isArchived
  description
  url
  homepageUrl
  stargazerCount
  forkCount
  createdAt
  updatedAt
  pushedAt
  licenseInfo { spdxId }
  primaryLanguage { name color }
  repositoryTopics(first: 15) { nodes { topic { name } } }
  defaultBranchRef { name }
  citation: object(expression: "HEAD:CITATION.cff") { ... on Blob { text } }
  readmeMd: object(expression: "HEAD:README.md") { ... on Blob { text } }
  readmeLower: object(expression: "HEAD:readme.md") { ... on Blob { text } }
  readmeRst: object(expression: "HEAD:README.rst") { ... on Blob { text } }
  rootTree: object(expression: "HEAD:") { ... on Tree { entries { name type } } }
"""


def build_query(
    page_size: int = 20,
    cursor: str | None = None,
    include_blobs: bool = True,
    username: str | None = None,
) -> str:
    after_clause = f', after: "{cursor}"' if cursor else ""
    if include_blobs:
        repo_fields = REPO_FIELDS_FRAGMENT
        parent_fields = PARENT_FIELDS_FRAGMENT
    else:
        repo_fields = """
          name nameWithOwner isFork isPrivate isArchived description url homepageUrl
          stargazerCount forkCount createdAt updatedAt pushedAt
          licenseInfo { spdxId } primaryLanguage { name color }
          repositoryTopics(first: 15) { nodes { topic { name } } }
          defaultBranchRef { name }
        """
        parent_fields = repo_fields

    if username:
        escaped_user = username.replace('"', '\\"')
        root_field = f'user(login: "{escaped_user}")'
        affiliation_arg = "ownerAffiliations: [OWNER]"
    else:
        root_field = "viewer"
        affiliation_arg = "affiliations: [OWNER]"

    return f"""
    {{
      {root_field} {{
        login
        repositories(
          {affiliation_arg},
          privacy: PUBLIC,
          first: {page_size}{after_clause},
          orderBy: {{field: UPDATED_AT, direction: DESC}}
        ) {{
          totalCount
          pageInfo {{ hasNextPage endCursor }}
          nodes {{
            {repo_fields}
            parent {{
              {parent_fields}
            }}
          }}
        }}
      }}
    }}
    """


def _run_gh_graphql(query: str) -> dict[str, Any]:
    res = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"gh api graphql failed ({res.returncode}): {res.stderr.strip()}")
    payload = json.loads(res.stdout)
    if "errors" in payload and not payload.get("data"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload


def _fetch_page_with_retry(
    page_size: int,
    cursor: str | None,
    username: str | None = None,
) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(4):
        try:
            return _run_gh_graphql(
                build_query(page_size=page_size, cursor=cursor, include_blobs=True, username=username)
            )
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(2 ** attempt)
    # Fallback: smaller page or metadata-only if a repo has enormous blob payloads
    if page_size > 5:
        return _fetch_page_with_retry(page_size=5, cursor=cursor, username=username)
    try:
        return _run_gh_graphql(
            build_query(page_size=page_size, cursor=cursor, include_blobs=False, username=username)
        )
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Failed fetching page after retries: {last_err}; fallback: {exc}") from exc


def _truncate_blob(node: dict[str, Any] | None, max_chars: int = 24000) -> dict[str, Any] | None:
    if not node:
        return node
    for key in ("readmeMd", "readmeLower", "readmeRst", "citation"):
        blob = node.get(key)
        if isinstance(blob, dict) and isinstance(blob.get("text"), str) and len(blob["text"]) > max_chars:
            blob["text"] = blob["text"][:max_chars]
    return node


def harvest_github(
    raw_dir: Path,
    fresh: bool = False,
    limit: int | None = None,
    page_size: int = 20,
    username: str | None = None,
    progress_cb: Any | None = None,
) -> dict[str, Any]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = raw_dir / "github_repos.jsonl"
    state_path = raw_dir / "harvest_state.json"

    if fresh:
        jsonl_path.unlink(missing_ok=True)
        state_path.unlink(missing_ok=True)

    cursor: str | None = None
    fetched = 0
    seen_names: set[str] = set()
    viewer_login = username or "mardom"

    if state_path.exists() and jsonl_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("completed"):
            with jsonl_path.open("r", encoding="utf-8") as fh:
                existing_count = sum(1 for _ in fh)
            return {
                "viewer_login": state.get("viewer_login", viewer_login),
                "total_count": state.get("total_count", existing_count),
                "fetched": existing_count,
                "resumed_completed": True,
                "jsonl_path": str(jsonl_path),
            }
        cursor = state.get("end_cursor")
        viewer_login = state.get("viewer_login", viewer_login)
        with jsonl_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    seen_names.add(rec["nameWithOwner"])
                    fetched += 1

    total_count = 0
    has_next = True

    with jsonl_path.open("a", encoding="utf-8") as out_fh:
        while has_next:
            current_page_size = page_size
            if limit is not None:
                remaining = limit - fetched
                if remaining <= 0:
                    break
                current_page_size = min(page_size, remaining)

            payload = _fetch_page_with_retry(page_size=current_page_size, cursor=cursor, username=username)
            account_data = payload["data"]["user"] if username else payload["data"]["viewer"]
            viewer_login = account_data["login"]
            repos_conn = account_data["repositories"]
            total_count = repos_conn["totalCount"]
            page_info = repos_conn["pageInfo"]

            for node in repos_conn["nodes"]:
                if not node or node.get("isPrivate", False):
                    continue
                name_with_owner = node["nameWithOwner"]
                if name_with_owner in seen_names:
                    continue
                node = _truncate_blob(node)
                if node and node.get("parent"):
                    if node["parent"].get("isPrivate", False):
                        node["parent"] = None
                    else:
                        node["parent"] = _truncate_blob(node["parent"])
                out_fh.write(json.dumps(node, ensure_ascii=False) + "\n")
                seen_names.add(name_with_owner)
                fetched += 1
            out_fh.flush()

            has_next = bool(page_info["hasNextPage"]) and (limit is None or fetched < limit)
            cursor = page_info["endCursor"]
            completed = not bool(page_info["hasNextPage"])

            state_path.write_text(
                json.dumps(
                    {
                        "viewer_login": viewer_login,
                        "total_count": total_count,
                        "fetched": fetched,
                        "end_cursor": cursor,
                        "completed": completed,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            if progress_cb:
                progress_cb(fetched, total_count)

            if limit is not None and fetched >= limit:
                break

    return {
        "viewer_login": viewer_login,
        "total_count": total_count,
        "fetched": fetched,
        "resumed_completed": False,
        "jsonl_path": str(jsonl_path),
    }
