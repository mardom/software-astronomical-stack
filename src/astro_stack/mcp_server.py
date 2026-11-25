"""FastMCP server exposing the Software Astronomical Stack catalog, graph, papers, and docs."""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from astro_stack.models import Catalog, ToolEntry


def _default_catalog_path() -> Path:
    env_path = os.environ.get("ASTRO_STACK_CATALOG")
    if env_path:
        return Path(env_path)
    cwd = Path.cwd()
    for p in (cwd, *cwd.parents):
        cand = p / "data" / "catalog.json"
        if cand.exists():
            return cand
    # Fallback relative to source tree
    return Path(__file__).resolve().parents[2] / "data" / "catalog.json"


class CatalogIndex:
    """In-memory indexed view of catalog.json for fast MCP queries."""

    def __init__(self, catalog: Catalog) -> None:
        self.catalog = catalog
        self.by_id: dict[str, ToolEntry] = {t.id: t for t in catalog.tools}
        self.by_fullname: dict[str, ToolEntry] = {t.full_name.lower(): t for t in catalog.tools}
        self.by_name: dict[str, list[ToolEntry]] = defaultdict(list)
        for t in catalog.tools:
            self.by_name[t.name.lower()].append(t)

        self.domains_by_id: dict[str, dict[str, Any]] = {
            d["id"]: d for d in catalog.taxonomy.get("domains", [])
        }
        self.layers_by_id: dict[str, dict[str, Any]] = {
            l["id"]: l for l in catalog.taxonomy.get("layers", [])
        }

        # Adjacency list for tool-to-tool graph traversal
        self.adj: dict[str, list[str]] = defaultdict(list)
        for edge in catalog.graph.edges:
            if edge.kind == "related_tool":
                self.adj[edge.source].append(edge.target)
                self.adj[edge.target].append(edge.source)

    def resolve_tool(self, identifier: str) -> ToolEntry | None:
        key = identifier.strip().lower()
        if key in self.by_id:
            return self.by_id[key]
        if key in self.by_fullname:
            return self.by_fullname[key]
        matches = self.by_name.get(key)
        if matches:
            return sorted(matches, key=lambda t: (not t.is_astro_core, -t.stars))[0]
        # Substring fallback
        for t in self.catalog.tools:
            if key in t.id or key in t.full_name.lower():
                return t
        return None


@lru_cache(maxsize=4)
def _load_index_cached(catalog_path_str: str, mtime_ns: int) -> CatalogIndex:
    raw = Path(catalog_path_str).read_text(encoding="utf-8")
    catalog = Catalog.model_validate_json(raw)
    return CatalogIndex(catalog)


def get_index() -> CatalogIndex:
    path = _default_catalog_path()
    if not path.exists():
        raise FileNotFoundError(
            f"Catalog file not found at {path}. Run `astro-stack build` or set ASTRO_STACK_CATALOG."
        )
    stat = path.stat()
    return _load_index_cached(str(path.resolve()), stat.st_mtime_ns)


def _compact_tool(t: ToolEntry) -> dict[str, Any]:
    return {
        "id": t.id,
        "name": t.name,
        "full_name": t.full_name,
        "url": t.url,
        "fork_url": t.fork_url,
        "description": t.description or t.readme_summary,
        "primary_domain": t.primary_domain,
        "secondary_domains": t.secondary_domains,
        "stack_layer": t.stack_layer,
        "primary_language": t.primary_language,
        "ecosystems": t.ecosystems,
        "stars": t.stars,
        "is_astro_core": t.is_astro_core,
        "readthedocs_url": t.readthedocs_url,
        "docs": [d.model_dump() for d in t.docs[:3]],
        "articles": [
            {
                "title": a.title,
                "year": a.year,
                "arxiv_id": a.arxiv_id,
                "doi": a.doi,
                "ads_bibcode": a.ads_bibcode,
                "ascl_id": a.ascl_id,
                "url": a.url,
            }
            for a in t.articles[:3]
        ],
        "examples": [e.model_dump() for e in t.examples[:3]],
    }


def _score_query(tool: ToolEntry, query_terms: list[str]) -> float:
    if not query_terms:
        return float(tool.stars) * 0.01 + (2.0 if tool.has_readthedocs else 0.0) + (2.0 if tool.articles else 0.0)
    score = 0.0
    name_low = tool.name.lower()
    full_low = tool.full_name.lower()
    desc_low = (tool.description or "").lower()
    readme_low = (tool.readme_summary or "").lower()
    topics_low = " ".join(tool.topics + tool.tags + tool.ecosystems).lower()
    papers_low = " ".join(
        f"{a.title or ''} {a.arxiv_id or ''} {a.doi or ''} {a.ads_bibcode or ''}" for a in tool.articles
    ).lower()

    for term in query_terms:
        if term == name_low:
            score += 20.0
        elif term in name_low:
            score += 10.0
        if term in full_low:
            score += 6.0
        if term in topics_low:
            score += 5.0
        if term in desc_low:
            score += 4.5
        if term in readme_low:
            score += 2.5
        if term in papers_low:
            score += 3.5

    if score <= 0:
        return 0.0
    if tool.is_astro_core:
        score += 1.5
    score += min(3.0, tool.stars / 250.0)
    return score


mcp = MCPServer("Software Astronomical Stack")


@mcp.tool()
def search_astro_tools(
    query: str = "",
    domain: str | None = None,
    layer: str | None = None,
    language: str | None = None,
    ecosystem: str | None = None,
    has_docs: bool | None = None,
    has_readthedocs: bool | None = None,
    has_paper: bool | None = None,
    has_examples: bool | None = None,
    astro_only: bool = True,
    limit: int = 15,
) -> dict[str, Any]:
    """Search astronomical software repositories across domains, stack layers, docs, papers, and examples."""
    idx = get_index()
    terms = [t for t in re.split(r"\s+", query.strip().lower()) if t]
    limit = max(1, min(limit, 50))

    scored: list[tuple[float, ToolEntry]] = []
    for tool in idx.catalog.tools:
        if astro_only and not tool.is_astro_core:
            continue
        if domain and tool.primary_domain != domain and domain not in tool.secondary_domains:
            continue
        if layer and tool.stack_layer.upper() != layer.upper():
            continue
        if language and (tool.primary_language or "").lower() != language.lower():
            continue
        if ecosystem and not any(ecosystem.lower() == e.lower() for e in tool.ecosystems):
            continue
        if has_docs is True and not tool.docs:
            continue
        if has_readthedocs is True and not tool.has_readthedocs:
            continue
        if has_paper is True and not tool.articles:
            continue
        if has_examples is True and not tool.examples:
            continue

        sc = _score_query(tool, terms)
        if terms and sc <= 0:
            continue
        scored.append((sc, tool))

    scored.sort(key=lambda pair: (pair[0], pair[1].stars), reverse=True)
    return {
        "total_matches": len(scored),
        "returned": min(len(scored), limit),
        "tools": [_compact_tool(t) for _, t in scored[:limit]],
    }


@mcp.tool()
def get_tool_details(tool: str) -> dict[str, Any]:
    """Return full metadata, README summary, quickstart snippet, ReadTheDocs/docs links, articles/BibTeX, examples, and related tools."""
    idx = get_index()
    entry = idx.resolve_tool(tool)
    if entry is None:
        return {"error": f"Tool '{tool}' not found in catalog."}

    neighbors = [
        {
            "id": nid,
            "name": idx.by_id[nid].name,
            "full_name": idx.by_id[nid].full_name,
            "primary_domain": idx.by_id[nid].primary_domain,
            "stack_layer": idx.by_id[nid].stack_layer,
        }
        for nid in entry.related_tools
        if nid in idx.by_id
    ]
    data = entry.model_dump()
    data["related_tool_details"] = neighbors
    return data


@mcp.tool()
def list_science_stacks(domain: str | None = None, astro_only: bool = True) -> dict[str, Any]:
    """List science domains and stack layers (L0-L5) with counts and flagship tools, or inspect a single domain's full L0->L5 stack."""
    idx = get_index()
    tools = [t for t in idx.catalog.tools if not astro_only or t.is_astro_core]

    if domain:
        dom_meta = idx.domains_by_id.get(domain)
        if not dom_meta:
            return {
                "error": f"Unknown domain '{domain}'.",
                "available_domains": list(idx.domains_by_id.keys()),
            }
        dom_tools = [t for t in tools if t.primary_domain == domain or domain in t.secondary_domains]
        by_layer: dict[str, list[dict[str, Any]]] = {}
        for layer_meta in idx.catalog.taxonomy.get("layers", []):
            lid = layer_meta["id"]
            layer_tools = sorted(
                [t for t in dom_tools if t.stack_layer == lid],
                key=lambda x: (x.primary_domain != domain, -x.stars, x.name.lower()),
            )
            by_layer[lid] = [_compact_tool(t) for t in layer_tools[:12]]
        return {
            "domain": dom_meta,
            "total_tools": len(dom_tools),
            "layers": by_layer,
        }

    domain_summaries = []
    for dom_meta in idx.catalog.taxonomy.get("domains", []):
        did = dom_meta["id"]
        dom_tools = [t for t in tools if t.primary_domain == did]
        flagships = sorted(dom_tools, key=lambda x: (-x.stars, not x.has_readthedocs))[:5]
        domain_summaries.append(
            {
                "id": did,
                "name": dom_meta["name"],
                "description": dom_meta["description"],
                "tool_count": len(dom_tools),
                "with_readthedocs": sum(1 for t in dom_tools if t.has_readthedocs),
                "with_papers": sum(1 for t in dom_tools if t.articles),
                "flagship_tools": [
                    {"id": t.id, "full_name": t.full_name, "stars": t.stars, "layer": t.stack_layer}
                    for t in flagships
                ],
            }
        )

    return {
        "domains": domain_summaries,
        "layers": idx.catalog.taxonomy.get("layers", []),
    }


@mcp.tool()
def explore_tool_graph(tool: str, depth: int = 1, max_neighbors: int = 15) -> dict[str, Any]:
    """Traverse the astronomical software knowledge graph around a tool using BFS."""
    idx = get_index()
    start = idx.resolve_tool(tool)
    if start is None:
        return {"error": f"Tool '{tool}' not found."}

    depth = max(1, min(depth, 3))
    max_neighbors = max(1, min(max_neighbors, 40))

    visited = {start.id}
    queue: deque[tuple[str, int]] = deque([(start.id, 0)])
    discovered: list[dict[str, Any]] = []

    while queue and len(discovered) < max_neighbors:
        curr_id, d = queue.popleft()
        if d >= depth:
            continue
        neighbors = list(dict.fromkeys([*idx.by_id[curr_id].related_tools, *idx.adj.get(curr_id, [])]))
        for nid in neighbors:
            if nid in visited or nid not in idx.by_id:
                continue
            visited.add(nid)
            ntool = idx.by_id[nid]
            discovered.append({"hop": d + 1, "tool": _compact_tool(ntool)})
            queue.append((nid, d + 1))
            if len(discovered) >= max_neighbors:
                break

    return {
        "root": _compact_tool(start),
        "depth": depth,
        "neighbors": discovered,
    }


@mcp.tool()
def find_papers_and_citations(
    query: str = "",
    domain: str | None = None,
    limit: int = 15,
) -> dict[str, Any]:
    """Find astronomical software tools with linked arXiv, NASA ADS, DOI, JOSS, ASCL papers, and BibTeX."""
    idx = get_index()
    terms = [t for t in re.split(r"\s+", query.strip().lower()) if t]
    limit = max(1, min(limit, 50))

    matches: list[tuple[float, ToolEntry]] = []
    for tool in idx.catalog.tools:
        if not tool.articles:
            continue
        if domain and tool.primary_domain != domain and domain not in tool.secondary_domains:
            continue
        sc = _score_query(tool, terms) if terms else float(len(tool.articles) * 2 + tool.stars / 100.0)
        if terms and sc <= 0:
            continue
        matches.append((sc, tool))

    matches.sort(key=lambda x: x[0], reverse=True)
    return {
        "total_matches": len(matches),
        "results": [
            {
                "id": t.id,
                "full_name": t.full_name,
                "url": t.url,
                "primary_domain": t.primary_domain,
                "stack_layer": t.stack_layer,
                "articles": [a.model_dump() for a in t.articles],
                "bibtex": t.bibtex,
            }
            for _, t in matches[:limit]
        ],
    }


@mcp.tool()
def find_docs_and_examples(
    query: str = "",
    domain: str | None = None,
    readthedocs_only: bool = False,
    limit: int = 15,
) -> dict[str, Any]:
    """Find ReadTheDocs sites, documentation portals, example/notebook directories, and quickstart snippets."""
    idx = get_index()
    terms = [t for t in re.split(r"\s+", query.strip().lower()) if t]
    limit = max(1, min(limit, 50))

    matches: list[tuple[float, ToolEntry]] = []
    for tool in idx.catalog.tools:
        if readthedocs_only and not tool.has_readthedocs:
            continue
        if not (tool.docs or tool.examples or tool.quickstart_snippet):
            continue
        if domain and tool.primary_domain != domain and domain not in tool.secondary_domains:
            continue
        sc = _score_query(tool, terms) if terms else (
            (5.0 if tool.has_readthedocs else 0.0)
            + (3.0 if tool.examples else 0.0)
            + (2.0 if tool.quickstart_snippet else 0.0)
            + tool.stars / 200.0
        )
        if terms and sc <= 0:
            continue
        matches.append((sc, tool))

    matches.sort(key=lambda x: x[0], reverse=True)
    return {
        "total_matches": len(matches),
        "results": [
            {
                "id": t.id,
                "full_name": t.full_name,
                "url": t.url,
                "primary_domain": t.primary_domain,
                "stack_layer": t.stack_layer,
                "has_readthedocs": t.has_readthedocs,
                "readthedocs_url": t.readthedocs_url,
                "docs": [d.model_dump() for d in t.docs],
                "examples": [e.model_dump() for e in t.examples],
                "build_specs": t.build_specs,
                "quickstart_snippet": t.quickstart_snippet,
            }
            for _, t in matches[:limit]
        ],
    }


@mcp.tool()
def recommend_science_pipeline(
    science_goal: str,
    languages: list[str] | None = None,
    max_per_layer: int = 3,
) -> dict[str, Any]:
    """Recommend an ordered L1 -> L5 software stack for a given astronomical research goal."""
    idx = get_index()
    terms = [t for t in re.split(r"\s+", science_goal.strip().lower()) if len(t) > 1]
    lang_set = {l.lower() for l in (languages or [])}
    max_per_layer = max(1, min(max_per_layer, 8))

    layer_order = ["L1", "L2", "L3", "L4", "L5", "L0"]
    pipeline: dict[str, list[dict[str, Any]]] = {}

    for lid in layer_order:
        candidates: list[tuple[float, ToolEntry]] = []
        for tool in idx.catalog.tools:
            if not tool.is_astro_core or tool.stack_layer != lid:
                continue
            if lang_set and (tool.primary_language or "").lower() not in lang_set:
                continue
            sc = _score_query(tool, terms)
            if terms and sc <= 0:
                continue
            if tool.has_readthedocs:
                sc += 1.5
            if tool.articles:
                sc += 1.5
            candidates.append((sc, tool))

        candidates.sort(key=lambda x: x[0], reverse=True)
        if candidates:
            pipeline[lid] = [_compact_tool(t) for _, t in candidates[:max_per_layer]]

    return {
        "science_goal": science_goal,
        "languages": languages or [],
        "recommended_stack": pipeline,
    }


@mcp.tool()
def get_census_statistics() -> dict[str, Any]:
    """Return overall census statistics across domains, stack layers, docs, papers, and languages."""
    idx = get_index()
    return {
        "generated_at": idx.catalog.generated_at,
        "source_account": idx.catalog.source_account,
        "stats": idx.catalog.stats,
    }


@mcp.resource("astro://catalog/summary")
def resource_catalog_summary() -> str:
    idx = get_index()
    return json.dumps(
        {
            "generated_at": idx.catalog.generated_at,
            "source_account": idx.catalog.source_account,
            "stats": idx.catalog.stats,
        },
        indent=2,
    )


@mcp.resource("astro://taxonomy")
def resource_taxonomy() -> str:
    idx = get_index()
    return json.dumps(idx.catalog.taxonomy, indent=2)


@mcp.resource("astro://tool/{tool_id}")
def resource_tool(tool_id: str) -> str:
    return json.dumps(get_tool_details(tool_id), indent=2)


@mcp.resource("astro://domain/{domain_id}")
def resource_domain(domain_id: str) -> str:
    return json.dumps(list_science_stacks(domain=domain_id), indent=2)


def run_server(transport: str = "stdio") -> None:
    mcp.run(transport=transport)  # type: ignore[arg-type]


def main() -> None:
    run_server(transport="stdio")


if __name__ == "__main__":
    main()
