"""Integration tests for the FastMCP / MCPServer tools and resources."""

import json
import pytest

from astro_stack import mcp_server


def test_mcp_search_and_details():
    res = mcp_server.search_astro_tools(query="skykatana", astro_only=True, limit=5)
    assert res["total_matches"] >= 1
    assert any("skykatana" in t["name"].lower() for t in res["tools"])

    details = mcp_server.get_tool_details("skykatana")
    assert "error" not in details
    assert details["primary_domain"] == "surveys-catalogs"
    assert details["readthedocs_url"] is not None


def test_mcp_stacks_graph_papers_docs_and_pipeline():
    overview = mcp_server.list_science_stacks()
    assert len(overview["domains"]) == 11
    assert len(overview["layers"]) == 6

    cosmo = mcp_server.list_science_stacks(domain="cosmology-lss")
    assert cosmo["total_tools"] > 0

    graph = mcp_server.explore_tool_graph("nugundam", depth=1, max_neighbors=10)
    assert "error" not in graph
    assert graph["root"]["name"].lower() == "nugundam"

    papers = mcp_server.find_papers_and_citations(limit=5)
    assert papers["total_matches"] > 0
    assert len(papers["results"]) > 0

    docs = mcp_server.find_docs_and_examples(readthedocs_only=True, limit=5)
    assert docs["total_matches"] > 0
    assert all(r["has_readthedocs"] for r in docs["results"])

    pipe = mcp_server.recommend_science_pipeline("weak lensing photometric redshift mask", max_per_layer=2)
    assert len(pipe["recommended_stack"]) >= 2

    stats = mcp_server.get_census_statistics()
    assert stats["stats"]["total_tools"] > 0


def test_mcp_resources():
    summary = json.loads(mcp_server.resource_catalog_summary())
    assert summary["source_account"] == "mardom"
    tax = json.loads(mcp_server.resource_taxonomy())
    assert len(tax["domains"]) == 11
    tool_json = json.loads(mcp_server.resource_tool("samotracio-skykatana"))
    assert tool_json["name"] == "skykatana"
    dom_json = json.loads(mcp_server.resource_domain("cosmology-lss"))
    assert dom_json["domain"]["id"] == "cosmology-lss"
