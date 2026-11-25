"""Pydantic v2 data models for the Software Astronomical Stack catalog."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class ArticleRef(BaseModel):
    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    ads_bibcode: str | None = None
    ascl_id: str | None = None
    url: str
    source: Literal[
        "citation_cff",
        "readme_arxiv",
        "readme_ads",
        "readme_doi",
        "readme_joss",
        "readme_ascl",
        "curated",
    ] = "readme_arxiv"
    bibtex: str | None = None


class DocLink(BaseModel):
    label: str
    url: str
    kind: Literal["readthedocs", "docs_site", "github_docs", "api_spec", "homepage"]


class ExampleLink(BaseModel):
    label: str
    url: str
    kind: Literal["examples_dir", "notebooks_dir", "tutorials_dir", "colab", "binder", "demo"]


class ToolEntry(BaseModel):
    id: str
    name: str
    full_name: str
    url: str
    fork_url: str | None = None
    is_fork_of_upstream: bool = False
    is_private: bool = False
    owner: str
    description: str | None = None
    readme_summary: str | None = None
    quickstart_snippet: str | None = None
    primary_language: str | None = None
    language_color: str | None = None
    license: str | None = None
    stars: int = 0
    forks: int = 0
    pushed_at: str | None = None
    archived: bool = False
    topics: list[str] = Field(default_factory=list)
    primary_domain: str
    secondary_domains: list[str] = Field(default_factory=list)
    stack_layer: Literal["L0", "L1", "L2", "L3", "L4", "L5"]
    ecosystems: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    is_astro_core: bool = True
    docs: list[DocLink] = Field(default_factory=list)
    has_readthedocs: bool = False
    readthedocs_url: str | None = None
    articles: list[ArticleRef] = Field(default_factory=list)
    bibtex: str | None = None
    examples: list[ExampleLink] = Field(default_factory=list)
    build_specs: list[str] = Field(default_factory=list)
    source: Literal["github_census", "curated"] = "github_census"
    related_tools: list[str] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    kind: Literal["domain", "tool"]
    domain: str
    layer: str | None = None
    stars: int = 0
    is_astro_core: bool = True
    has_docs: bool = False
    has_rtd: bool = False
    has_paper: bool = False
    has_examples: bool = False
    x: float
    y: float


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: Literal["primary_domain", "secondary_domain", "related_tool"]
    weight: float = 1.0


class GraphData(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class Catalog(BaseModel):
    generated_at: str
    source_account: str
    taxonomy: dict[str, Any]
    stats: dict[str, Any]
    tools: list[ToolEntry]
    graph: GraphData
