"""CLI entrypoint for astro-stack."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from astro_stack.enrich import build_catalog
from astro_stack.github_harvest import harvest_github
from astro_stack.validate import validate_project


def _find_repo_root() -> Path:
    cwd = Path.cwd()
    for p in (cwd, *cwd.parents):
        if (p / "taxonomy.yaml").exists() and (p / "pyproject.toml").exists():
            return p
    return cwd


@click.group()
def main() -> None:
    """Software Astronomical Stack CLI."""


@main.command()
@click.option("--fresh", is_flag=True, help="Discard previous raw snapshot and harvest from scratch.")
@click.option("--limit", type=int, default=None, help="Maximum repositories to harvest.")
@click.option("--page-size", type=int, default=20, help="GraphQL page size.")
@click.option("--user", type=str, default=None, help="Target GitHub login (uses user(login:) instead of viewer).")
def harvest(fresh: bool, limit: int | None, page_size: int, user: str | None) -> None:
    """Harvest public repositories for a GitHub user (defaults to authenticated viewer)."""
    root = _find_repo_root()
    raw_dir = root / "data" / "raw"

    def _progress(fetched: int, total: int) -> None:
        click.echo(f"  harvested {fetched}/{total} public repositories...")

    result = harvest_github(
        raw_dir=raw_dir,
        fresh=fresh,
        limit=limit,
        page_size=page_size,
        username=user,
        progress_cb=_progress,
    )
    click.echo(json.dumps(result, indent=2))


@main.command()
def build() -> None:
    """Enrich, classify, and build data/catalog.json and web/public/data/catalog.json."""
    root = _find_repo_root()
    catalog = build_catalog(
        raw_jsonl=root / "data" / "raw" / "github_repos.jsonl",
        taxonomy_path=root / "taxonomy.yaml",
        curated_dir=root / "data" / "curated",
        output_catalog=root / "data" / "catalog.json",
        web_public_catalog=root / "web" / "public" / "data" / "catalog.json",
    )
    click.echo(f"Built catalog with {len(catalog.tools)} tools, {len(catalog.graph.edges)} graph edges.")
    click.echo(json.dumps(catalog.stats, indent=2))


@main.command()
@click.option("--curated-only", is_flag=True, help="Validate taxonomy and curated YAML files only.")
def validate(curated_only: bool) -> None:
    """Validate curated YAML schemas, taxonomy references, and catalog integrity."""
    root = _find_repo_root()
    errors = validate_project(root, check_catalog=not curated_only)
    if errors:
        for err in errors:
            click.echo(f"ERROR: {err}", err=True)
        sys.exit(1)
    click.echo("Validation passed with 0 errors.")


@main.command()
def stats() -> None:
    """Print summary statistics for data/catalog.json."""
    root = _find_repo_root()
    catalog_path = root / "data" / "catalog.json"
    if not catalog_path.exists():
        click.echo("data/catalog.json not found. Run `astro-stack build` first.", err=True)
        sys.exit(1)
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    click.echo(json.dumps(data["stats"], indent=2))


@main.command()
@click.option("--transport", type=click.Choice(["stdio", "streamable-http"]), default="stdio")
def mcp(transport: str) -> None:
    """Run the Astronomical Software Stack MCP server."""
    from astro_stack.mcp_server import run_server

    run_server(transport=transport)


if __name__ == "__main__":
    main()
