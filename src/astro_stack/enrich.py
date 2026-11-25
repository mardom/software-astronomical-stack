"""Enrichment, classification, and knowledge-graph builder for the Astronomical Software Stack."""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

from astro_stack.models import (
    ArticleRef,
    Catalog,
    DocLink,
    ExampleLink,
    GraphData,
    GraphEdge,
    GraphNode,
    ToolEntry,
)

# Regex extractors
URL_RE = re.compile(r"https?://[^\s<>()\"'\]]+", re.IGNORECASE)
RTD_RE = re.compile(
    r"https?://[A-Za-z0-9_.-]+\.(?:readthedocs\.(?:io|org)|rtfd\.io)(?:/[^\s<>()\"'\]]*)?",
    re.IGNORECASE,
)
ARXIV_URL_RE = re.compile(
    r"https?://arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?|[a-z-]+/\d{7})(?:\.pdf)?",
    re.IGNORECASE,
)
ARXIV_TEXT_RE = re.compile(r"\barXiv:\s*([0-9]{4}\.[0-9]{4,5}(?:v\d+)?|[a-z-]+/\d{7})", re.IGNORECASE)
ADS_URL_RE = re.compile(
    r"https?://(?:ui\.adsabs\.harvard\.edu/abs|adsabs\.harvard\.edu/abs)/([0-9]{4}[A-Za-z0-9.&%]+)",
    re.IGNORECASE,
)
ASCL_RE = re.compile(
    r"(?:https?://ascl\.net/|ascl:)([0-9]{4}\.[0-9]{3,4})",
    re.IGNORECASE,
)
DOI_URL_RE = re.compile(
    r"https?://(?:dx\.)?doi\.org/(10\.\d{4,9}/[^\s<>()\"'\]]+)",
    re.IGNORECASE,
)
DOI_TEXT_RE = re.compile(r"\bdoi:\s*(10\.\d{4,9}/[^\s<>()\"'\]]+)", re.IGNORECASE)
JOSS_RE = re.compile(
    r"https?://joss\.theoj\.org/papers/(10\.21105/joss\.\d+)",
    re.IGNORECASE,
)
BIBTEX_RE = re.compile(r"(@(?:article|software|misc|inproceedings|book)\s*\{[\s\S]{20,1800}?\n\})", re.IGNORECASE)
COLAB_RE = re.compile(r"https?://colab\.research\.google\.com/[^\s<>()\"'\]]+", re.IGNORECASE)
BINDER_RE = re.compile(r"https?://mybinder\.org/[^\s<>()\"'\]]+", re.IGNORECASE)

BUILD_SPEC_FILES = {
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "CMakeLists.txt",
    "Makefile",
    "makefile",
    "Project.toml",
    "Cargo.toml",
    "environment.yml",
    "environment.yaml",
    "Dockerfile",
    "meson.build",
    "package.json",
    "DESCRIPTION",
    "conda.yml",
}

ASTRO_ANCHOR_KEYWORDS = {
    "astronomy",
    "astrophysics",
    "cosmology",
    "cosmological",
    "galaxy",
    "galaxies",
    "stellar",
    "star",
    "stars",
    "exoplanet",
    "planet",
    "asteroid",
    "comet",
    "solar system",
    "lsst",
    "rubin",
    "lsstdesc",
    "astropy",
    "fits",
    "healpix",
    "healsparse",
    "wcs",
    "photometry",
    "photometric",
    "spectroscopy",
    "spectroscopic",
    "spectra",
    "spectrum",
    "redshift",
    "photo-z",
    "photoz",
    "lensing",
    "shear",
    "supernova",
    "supernovae",
    "kilonova",
    "transient",
    "lightcurve",
    "light curve",
    "gravitational wave",
    "ligo",
    "n-body",
    "hydrodynamical",
    "sph",
    "illustris",
    "tng",
    "halo",
    "subhalo",
    "dark matter",
    "dark energy",
    "cmb",
    "bao",
    "quasar",
    "agn",
    "sed",
    "radiative transfer",
    "photoionization",
    "cloudy",
    "sky",
    "telescope",
    "observatory",
    "survey",
    "catalog",
    "catalogue",
    "psf",
    "deblending",
    "astrometry",
    "gaia",
    "sdss",
    "desi",
    "euclid",
    "hsc",
    "ztf",
    "chandra",
    "alma",
    "casa",
    "interferometry",
    "pulsar",
    "white dwarf",
    "galactic",
    "milky way",
    "ephemeris",
    "orbit",
    "virtual observatory",
    "ivoa",
    "tap",
    "adql",
    "ascl",
    "adsabs",
    "skykatana",
    "nugundam",
    "treecorr",
    "galsim",
    "pynbody",
    "temet",
    "dtfe",
    "astrostatistics",
    "astroquery",
    "photutils",
    "specutils",
    "reproject",
    "moc",
    "hips",
    "aladin",
    "firefly",
    "starburst99",
    "correlation function",
    "power spectrum",
    "2pcf",
    "3pcf",
    "boltzmann",
    "camb",
    "pyccl",
    "cobaya",
    "sacc",
    "microlensing",
    "parallax",
    "magnitude",
    "extinction",
    "dust",
    "nebular",
    "hubble",
    "kepler",
    "tess",
    "jwst",
    "hst",
    "roman",
}

NON_ASTRO_INFRA_SIGNALS = {
    "llm",
    "agent",
    "agents",
    "powershell",
    "rust",
    "openshell",
    "vibe code",
    "browser",
    "kubernetes",
    "terraform",
    "vscode",
    "neovim",
    "dotfiles",
    "resume",
    "portfolio",
    "crypto",
    "blockchain",
    "frontend",
    "nextjs",
    "react native",
    "tailwind",
}

TOKEN_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "using", "code", "tool",
    "package", "python", "library", "software", "data", "analysis", "github", "open",
    "source", "based", "documentation", "docs", "example", "examples", "fast", "simple",
    "high", "model", "models", "framework", "interface", "version", "install", "license",
}


def slugify_id(full_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", full_name.lower()).strip("-")


def _clean_url(url: str) -> str:
    cleaned = url.rstrip(".,;:!?)\"'`")
    cleaned = re.sub(r"\?badge=latest$", "", cleaned, flags=re.IGNORECASE)
    return cleaned


def _get_blob_text(node: dict[str, Any], *keys: str) -> str:
    for key in keys:
        obj = node.get(key)
        if isinstance(obj, dict) and isinstance(obj.get("text"), str) and obj["text"].strip():
            return obj["text"]
    return ""


def _pick_canonical_node(raw_record: dict[str, Any]) -> tuple[dict[str, Any], str | None, bool]:
    """Return (canonical_node, fork_url, is_fork_of_upstream)."""
    parent = raw_record.get("parent")
    if raw_record.get("isFork") and isinstance(parent, dict) and parent.get("nameWithOwner"):
        return parent, raw_record.get("url"), True
    return raw_record, None, False


def clean_readme_summary(readme_text: str, max_len: int = 560) -> str | None:
    if not readme_text:
        return None
    lines = readme_text.splitlines()
    kept_paragraphs: list[str] = []
    buf: list[str] = []

    def flush_buf() -> None:
        if buf:
            joined = " ".join(buf).strip()
            if len(joined) >= 25:
                kept_paragraphs.append(joined)
            buf.clear()

    in_code = False
    for raw_line in lines[:120]:
        line = raw_line.strip()
        if line.startswith("```"):
            in_code = not in_code
            flush_buf()
            continue
        if in_code:
            continue
        if not line:
            flush_buf()
            if len(" ".join(kept_paragraphs)) >= max_len:
                break
            continue
        # Skip headings, badges, horizontal rules, HTML-only lines, RST directives
        if (
            line.startswith("#")
            or line.startswith("===")
            or line.startswith("---")
            or line.startswith("..")
            or line.startswith("|")
            or line.startswith("![")
            or line.startswith("[![")
            or line.startswith("<img")
            or line.startswith("<p")
            or line.startswith("</p")
            or line.startswith("<div")
            or line.startswith("</div")
            or line.startswith("<a ")
            or line.startswith("<!--")
        ):
            flush_buf()
            continue

        # Strip inline markdown links/images/formatting
        cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", line)
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
        cleaned = re.sub(r"<[^>]+>", " ", cleaned)
        cleaned = re.sub(r"[`*_]{1,3}", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if cleaned and not cleaned.lower().startswith(("http://", "https://")):
            buf.append(cleaned)

    flush_buf()
    if not kept_paragraphs:
        return None
    summary = " ".join(kept_paragraphs)
    if len(summary) > max_len:
        summary = summary[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return summary


def extract_quickstart_snippet(readme_text: str, max_lines: int = 24) -> str | None:
    if not readme_text:
        return None
    lines = readme_text.splitlines()
    priority_headings = ("quickstart", "quick start", "usage", "example", "getting started", "installation", "install")
    candidate_blocks: list[tuple[int, str]] = []
    current_heading = ""
    in_block = False
    block_lines: list[str] = []

    for line in lines[:260]:
        stripped = line.strip()
        if stripped.startswith("#") and not in_block:
            current_heading = stripped.lstrip("#").strip().lower()
            continue
        if stripped.startswith("```"):
            if not in_block:
                in_block = True
                block_lines = []
            else:
                in_block = False
                code = "\n".join(block_lines).strip()
                if code and not code.lstrip().startswith("@"):
                    score = 1
                    for idx, h in enumerate(priority_headings):
                        if h in current_heading:
                            score = 10 - idx
                            break
                    if len(block_lines) <= max_lines:
                        candidate_blocks.append((score, code))
                    else:
                        candidate_blocks.append((score, "\n".join(block_lines[:max_lines]) + "\n# ..."))
            continue
        if in_block:
            block_lines.append(line.rstrip())

    if not candidate_blocks:
        return None
    candidate_blocks.sort(key=lambda x: x[0], reverse=True)
    return candidate_blocks[0][1]


def parse_citation_cff(cff_text: str) -> list[ArticleRef]:
    if not cff_text or not cff_text.strip():
        return []
    try:
        data = yaml.safe_load(cff_text)
    except Exception:  # noqa: BLE001
        return []
    if not isinstance(data, dict):
        return []

    refs: list[ArticleRef] = []

    def _parse_authors(raw_authors: Any) -> list[str]:
        out: list[str] = []
        if not isinstance(raw_authors, list):
            return out
        for item in raw_authors[:8]:
            if isinstance(item, dict):
                given = item.get("given-names", "")
                family = item.get("family-names", "")
                name = item.get("name", "")
                full = f"{given} {family}".strip() or str(name).strip()
                if full:
                    out.append(full)
        return out

    pref = data.get("preferred-citation")
    if isinstance(pref, dict):
        doi = str(pref.get("doi")).strip() if pref.get("doi") else None
        url = str(pref.get("url") or (f"https://doi.org/{doi}" if doi else "")).strip()
        year = pref.get("year")
        if url:
            refs.append(
                ArticleRef(
                    title=str(pref.get("title")).strip() if pref.get("title") else None,
                    authors=_parse_authors(pref.get("authors")),
                    year=int(year) if isinstance(year, int) else None,
                    doi=doi,
                    url=_clean_url(url),
                    source="citation_cff",
                )
            )

    top_doi = str(data.get("doi")).strip() if data.get("doi") else None
    top_url = str(data.get("url") or (f"https://doi.org/{top_doi}" if top_doi else "")).strip()
    if top_doi and top_url and not any(r.doi == top_doi for r in refs):
        refs.append(
            ArticleRef(
                title=str(data.get("title")).strip() if data.get("title") else None,
                authors=_parse_authors(data.get("authors")),
                doi=top_doi,
                url=_clean_url(top_url),
                source="citation_cff",
            )
        )
    return refs


def extract_articles_and_bibtex(
    readme_text: str, citation_text: str
) -> tuple[list[ArticleRef], str | None]:
    articles: list[ArticleRef] = []
    seen_keys: set[str] = set()

    def _add_article(ref: ArticleRef) -> None:
        key = (
            (ref.arxiv_id or "").lower()
            or (ref.doi or "").lower()
            or (ref.ads_bibcode or "").lower()
            or (ref.ascl_id or "").lower()
            or ref.url.lower()
        )
        if key and key not in seen_keys:
            seen_keys.add(key)
            articles.append(ref)

    for ref in parse_citation_cff(citation_text):
        _add_article(ref)

    combined = f"{readme_text}\n{citation_text}"

    for match in ARXIV_URL_RE.findall(combined):
        arxiv_id = match.rstrip(".")
        _add_article(
            ArticleRef(
                arxiv_id=arxiv_id,
                url=f"https://arxiv.org/abs/{arxiv_id}",
                source="readme_arxiv",
            )
        )
    for match in ARXIV_TEXT_RE.findall(combined):
        arxiv_id = match.rstrip(".")
        _add_article(
            ArticleRef(
                arxiv_id=arxiv_id,
                url=f"https://arxiv.org/abs/{arxiv_id}",
                source="readme_arxiv",
            )
        )
    for bibcode in ADS_URL_RE.findall(combined):
        bibcode_clean = _clean_url(bibcode)
        _add_article(
            ArticleRef(
                ads_bibcode=bibcode_clean,
                url=f"https://ui.adsabs.harvard.edu/abs/{bibcode_clean}",
                source="readme_ads",
            )
        )
    for joss_doi in JOSS_RE.findall(combined):
        joss_clean = _clean_url(joss_doi)
        _add_article(
            ArticleRef(
                doi=joss_clean,
                url=f"https://doi.org/{joss_clean}",
                source="readme_joss",
            )
        )
    for ascl_id in ASCL_RE.findall(combined):
        _add_article(
            ArticleRef(
                ascl_id=ascl_id,
                url=f"https://ascl.net/{ascl_id}",
                source="readme_ascl",
            )
        )
    for doi in DOI_URL_RE.findall(combined) + DOI_TEXT_RE.findall(combined):
        doi_clean = _clean_url(doi)
        # Skip generic badge shields or empty fragments
        if len(doi_clean) < 8 or "zenodo.badge" in doi_clean.lower():
            continue
        _add_article(
            ArticleRef(
                doi=doi_clean,
                url=f"https://doi.org/{doi_clean}",
                source="readme_doi",
            )
        )

    bibtex_match = BIBTEX_RE.search(readme_text)
    bibtex = bibtex_match.group(1).strip() if bibtex_match else None
    if bibtex and articles and not articles[0].bibtex:
        articles[0].bibtex = bibtex

    return articles[:8], bibtex


GENERIC_DEP_RTD_SUBDOMAINS = {
    "joblib",
    "virtualenvwrapper",
    "pip",
    "pytest",
    "sphinx",
    "numpy",
    "scipy",
    "matplotlib",
    "pandas",
    "numba",
    "cython",
    "setuptools",
    "conda",
    "packaging",
    "ipython",
}


def extract_docs(
    homepage_url: str | None,
    readme_text: str,
    root_entries: list[dict[str, Any]],
    repo_url: str,
    default_branch: str,
    repo_name: str = "",
) -> tuple[list[DocLink], bool, str | None]:
    docs: list[DocLink] = []
    seen_urls: set[str] = set()
    rtd_url: str | None = None
    repo_slug = re.sub(r"[^a-z0-9]", "", repo_name.lower())

    def _is_own_rtd(url: str) -> bool:
        m = re.match(r"https?://([A-Za-z0-9_.-]+)\.(?:readthedocs|rtfd)\.", url, re.IGNORECASE)
        if not m:
            return False
        sub = m.group(1).lower()
        sub_slug = re.sub(r"[^a-z0-9]", "", sub)
        if sub in GENERIC_DEP_RTD_SUBDOMAINS and sub_slug != repo_slug:
            return False
        return True

    def _add_doc(label: str, url: str, kind: DocLink.__annotations__["kind"], allow_set_rtd: bool = True) -> None:  # type: ignore[index]
        nonlocal rtd_url
        clean = _clean_url(url)
        if not clean or clean in seen_urls:
            return
        if "badge" in clean.lower() or "img.shields.io" in clean.lower():
            return
        if kind == "readthedocs" and not _is_own_rtd(clean):
            return
        seen_urls.add(clean)
        if kind == "readthedocs" and allow_set_rtd:
            # Prefer exact/matching subdomain over arbitrary RTD link
            sub_slug = re.sub(r"[^a-z0-9]", "", clean.split("//", 1)[-1].split(".", 1)[0].lower())
            if not rtd_url or (repo_slug and repo_slug in sub_slug):
                rtd_url = clean
        docs.append(DocLink(label=label, url=clean, kind=kind))

    if homepage_url and homepage_url.strip():
        hp = _clean_url(homepage_url.strip())
        if RTD_RE.match(hp):
            _add_doc("ReadTheDocs", hp, "readthedocs")
        elif "github.io" in hp or "/docs" in hp or "doc" in hp.lower():
            _add_doc("Documentation Site", hp, "docs_site")
        elif hp.rstrip("/") != repo_url.rstrip("/"):
            _add_doc("Project Homepage", hp, "homepage")

    for match in RTD_RE.findall(readme_text):
        _add_doc("ReadTheDocs", match, "readthedocs")

    for url in URL_RE.findall(readme_text):
        low = url.lower()
        if "github.io/" in low and not any(x in low for x in (".png", ".svg", ".jpg", ".gif")):
            _add_doc("GitHub Pages Docs", url, "docs_site")
        elif ("/docs" in low or "docs." in low) and "github.com" not in low and not any(
            x in low for x in (".png", ".svg", ".jpg", "shields.io", "badge")
        ):
            _add_doc("Documentation", url, "docs_site")

    for entry in root_entries:
        name = entry.get("name", "")
        if entry.get("type") == "tree" and name.lower() in {"docs", "doc", "documentation"}:
            _add_doc(f"GitHub /{name}", f"{repo_url}/tree/{default_branch}/{name}", "github_docs")
            break

    return docs[:6], bool(rtd_url), rtd_url


def extract_examples(
    readme_text: str,
    root_entries: list[dict[str, Any]],
    repo_url: str,
    default_branch: str,
) -> list[ExampleLink]:
    examples: list[ExampleLink] = []
    seen_urls: set[str] = set()

    def _add(label: str, url: str, kind: ExampleLink.__annotations__["kind"]) -> None:  # type: ignore[index]
        clean = _clean_url(url)
        if clean not in seen_urls:
            seen_urls.add(clean)
            examples.append(ExampleLink(label=label, url=clean, kind=kind))

    for entry in root_entries:
        name = entry.get("name", "")
        low = name.lower()
        etype = entry.get("type")
        if etype == "tree":
            if any(k in low for k in ("notebook", "nb")):
                _add(f"{name}/", f"{repo_url}/tree/{default_branch}/{name}", "notebooks_dir")
            elif any(k in low for k in ("tutorial", "workshop", "lecture", "lesson")):
                _add(f"{name}/", f"{repo_url}/tree/{default_branch}/{name}", "tutorials_dir")
            elif any(k in low for k in ("example", "demo", "sample")):
                _add(f"{name}/", f"{repo_url}/tree/{default_branch}/{name}", "examples_dir")
        elif etype == "blob" and low.endswith(".ipynb"):
            _add(name, f"{repo_url}/blob/{default_branch}/{name}", "notebooks_dir")

    for url in COLAB_RE.findall(readme_text)[:2]:
        _add("Google Colab", url, "colab")
    for url in BINDER_RE.findall(readme_text)[:2]:
        _add("Binder Notebook", url, "binder")

    return examples[:8]


def _word_match(text: str, keyword: str) -> bool:
    kw = keyword.lower().strip()
    if not kw:
        return False
    if " " in kw or "-" in kw or "." in kw:
        return kw in text
    return bool(re.search(rf"\b{re.escape(kw)}\b", text))


def classify_tool(
    name: str,
    owner: str,
    description: str,
    topics: list[str],
    readme_text: str,
    language: str | None,
    taxonomy: dict[str, Any],
) -> tuple[str, list[str], str, list[str], list[str], bool]:
    """Return (primary_domain, secondary_domains, stack_layer, ecosystems, tags, is_astro_core)."""
    name_low = name.lower()
    owner_low = owner.lower()
    desc_low = (description or "").lower()
    topics_low = " ".join(t.lower() for t in topics)
    readme_low = readme_text[:8000].lower()

    domain_scores: dict[str, float] = {}
    matched_tags: list[str] = []

    for dom in taxonomy["domains"]:
        did = dom["id"]
        score = 0.0
        for org in dom.get("org_hints", []):
            if org.lower() == owner_low or org.lower() in name_low:
                score += 4.5
        for th in dom.get("topic_hints", []):
            if _word_match(topics_low, th):
                score += 3.5
                matched_tags.append(th)
        for kw in dom.get("keywords", []):
            if _word_match(name_low, kw):
                score += 3.5
            if _word_match(desc_low, kw):
                score += 2.8
            if _word_match(topics_low, kw):
                score += 2.5
            if _word_match(readme_low, kw):
                score += 1.0
        domain_scores[did] = score

    # Check if tool has solid astronomy signal
    combined_meta = f"{name_low} {owner_low} {desc_low} {topics_low}"
    astro_meta_hits = sum(1 for kw in ASTRO_ANCHOR_KEYWORDS if _word_match(combined_meta, kw))
    astro_readme_hits = sum(1 for kw in ASTRO_ANCHOR_KEYWORDS if _word_match(readme_low, kw))
    non_astro_hits = sum(1 for kw in NON_ASTRO_INFRA_SIGNALS if _word_match(combined_meta, kw))

    astro_domain_max = max(
        (s for k, s in domain_scores.items() if k != "computing-ai-infra"),
        default=0.0,
    )

    is_astro_core = (
        astro_meta_hits >= 1
        or astro_readme_hits >= 3
        or astro_domain_max >= 3.5
        or owner_low
        in {
            "lsstdesc",
            "lsst",
            "lsst-dm",
            "lsst-sssc",
            "toros-astro",
            "astropy",
            "rubin-dp0",
            "lincc-frameworks",
            "lincc-frameworks-mask-incubator",
            "samotracio",
            "mardomastrostatisticsschool",
            "cosmoobs",
            "illustristng",
        }
    )
    if non_astro_hits >= 2 and astro_meta_hits == 0 and astro_readme_hits < 3:
        is_astro_core = False

    ranked_domains = sorted(domain_scores.items(), key=lambda x: x[1], reverse=True)
    if ranked_domains[0][1] < 1.5:
        primary_domain = "computing-ai-infra" if not is_astro_core else "surveys-catalogs"
        secondary_domains: list[str] = []
    else:
        primary_domain = ranked_domains[0][0]
        if not is_astro_core and domain_scores.get("computing-ai-infra", 0.0) >= 1.5:
            primary_domain = "computing-ai-infra"
        secondary_domains = [
            d
            for d, s in ranked_domains[1:4]
            if d != primary_domain and s >= max(2.5, ranked_domains[0][1] * 0.48)
        ][:2]

    # Stack Layer classification (L0..L5)
    layer_scores: dict[str, float] = {}
    for layer in taxonomy["layers"]:
        lid = layer["id"]
        lscore = 0.0
        for kw in layer.get("keywords", []):
            if _word_match(name_low, kw):
                lscore += 2.5
            if _word_match(desc_low, kw):
                lscore += 2.2
            if _word_match(topics_low, kw):
                lscore += 2.0
            if _word_match(readme_low, kw):
                lscore += 0.8
        layer_scores[lid] = lscore

    # Domain-informed priors so layers stay physically grounded
    domain_layer_priors = {
        "computing-ai-infra": "L0",
        "surveys-catalogs": "L1",
        "imaging-photometry": "L2",
        "spectroscopy-radiation": "L3",
        "simulations-theory": "L3",
        "cosmology-lss": "L4",
        "galaxies-sed": "L4",
        "astrostatistics-ml": "L4",
        "time-domain-transients": "L4",
        "stars-exoplanets-solar": "L4",
        "visualization-education": "L5",
    }
    prior_layer = domain_layer_priors.get(primary_domain, "L4")
    layer_scores[prior_layer] = layer_scores.get(prior_layer, 0.0) + 1.5
    best_layer, best_lscore = max(layer_scores.items(), key=lambda x: x[1])
    if best_lscore < 2.2:
        stack_layer = prior_layer
    else:
        stack_layer = best_layer

    if not is_astro_core and primary_domain == "computing-ai-infra":
        stack_layer = "L0"

    # Ecosystems detection
    ecosystems: list[str] = []
    full_search = f"{combined_meta} {readme_low} {(language or '').lower()}"
    for eco in taxonomy.get("ecosystems", []):
        if any(_word_match(full_search, kw) for kw in eco.get("keywords", [])):
            ecosystems.append(eco["name"])
    if language == "Julia" and "Julia" not in ecosystems:
        ecosystems.append("Julia")
    if language == "Jupyter Notebook" and "Jupyter" not in ecosystems:
        ecosystems.append("Jupyter")
    if language == "Rust" and "Rust" not in ecosystems:
        ecosystems.append("Rust")
    if language == "R" and "R" not in ecosystems:
        ecosystems.append("R")
    if language in {"C++", "C", "Fortran"} and "C++/Fortran/HPC" not in ecosystems:
        ecosystems.append("C++/Fortran/HPC")

    # Deduplicate tags preserving order
    unique_tags = list(dict.fromkeys([*topics, *matched_tags]))[:12]

    return primary_domain, secondary_domains, stack_layer, ecosystems[:6], unique_tags, is_astro_core


def _tokenize_for_graph(tool: ToolEntry) -> set[str]:
    text = " ".join(
        [
            tool.name,
            tool.description or "",
            " ".join(tool.topics),
            " ".join(tool.tags),
            " ".join(tool.ecosystems),
            tool.primary_domain,
            " ".join(tool.secondary_domains),
            tool.stack_layer,
        ]
    ).lower()
    tokens = {
        tok
        for tok in re.findall(r"[a-z0-9][a-z0-9_-]{2,}", text)
        if tok not in TOKEN_STOPWORDS
    }
    return tokens


def compute_graph_and_coords(tools: list[ToolEntry], taxonomy: dict[str, Any]) -> GraphData:
    domains = taxonomy["domains"]
    n_domains = len(domains)

    # Arrange Domain Hubs on an aesthetically balanced cosmic ring
    hub_coords: dict[str, tuple[float, float]] = {}
    nodes: list[GraphNode] = []
    rx, ry = 560.0, 440.0

    for idx, dom in enumerate(domains):
        angle = (2.0 * math.pi * idx / n_domains) - math.pi / 2.0
        hx = round(rx * math.cos(angle), 2)
        hy = round(ry * math.sin(angle), 2)
        hub_coords[dom["id"]] = (hx, hy)
        nodes.append(
            GraphNode(
                id=f"domain:{dom['id']}",
                label=dom["short_name"],
                kind="domain",
                domain=dom["id"],
                layer=None,
                stars=0,
                is_astro_core=True,
                x=hx,
                y=hy,
            )
        )

    # Group tools by primary domain and place in golden-angle spiral clusters
    by_domain: dict[str, list[ToolEntry]] = defaultdict(list)
    for t in tools:
        by_domain[t.primary_domain].append(t)

    layer_radius_bias = {"L0": 1.15, "L1": 0.95, "L2": 0.85, "L3": 0.9, "L4": 0.78, "L5": 1.05}
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))

    for dom_id, dom_tools in by_domain.items():
        dom_tools.sort(key=lambda t: (not t.is_astro_core, -t.stars, t.name.lower()))
        hx, hy = hub_coords.get(dom_id, (0.0, 0.0))
        for i, tool in enumerate(dom_tools):
            radius = (34.0 + 17.5 * math.sqrt(i + 1)) * layer_radius_bias.get(tool.stack_layer, 1.0)
            theta = i * golden_angle
            tx = hx + radius * math.cos(theta)
            ty = hy + radius * math.sin(theta)
            # Gentle gravitational pull toward secondary domains
            if tool.secondary_domains:
                sec_id = tool.secondary_domains[0]
                if sec_id in hub_coords:
                    sx, sy = hub_coords[sec_id]
                    tx = tx * 0.88 + sx * 0.12
                    ty = ty * 0.88 + sy * 0.12

            nodes.append(
                GraphNode(
                    id=tool.id,
                    label=tool.name,
                    kind="tool",
                    domain=tool.primary_domain,
                    layer=tool.stack_layer,
                    stars=tool.stars,
                    is_astro_core=tool.is_astro_core,
                    has_docs=bool(tool.docs),
                    has_rtd=tool.has_readthedocs,
                    has_paper=bool(tool.articles),
                    has_examples=bool(tool.examples),
                    x=round(tx, 2),
                    y=round(ty, 2),
                )
            )

    # Compute IDF-weighted similarity for related_tools edges
    token_sets = {t.id: _tokenize_for_graph(t) for t in tools}
    df: Counter[str] = Counter()
    for toks in token_sets.values():
        for tok in toks:
            df[tok] += 1
    n_tools = max(len(tools), 1)
    idf = {tok: math.log((n_tools + 1) / (cnt + 1)) + 1.0 for tok, cnt in df.items()}

    # Build inverted index to avoid O(N^2) wasted pairs
    inv_idx: dict[str, list[str]] = defaultdict(list)
    for tid, toks in token_sets.items():
        for tok in toks:
            if df[tok] <= max(80, int(n_tools * 0.15)):
                inv_idx[tok].append(tid)

    edges: list[GraphEdge] = []
    seen_tool_edges: set[tuple[str, str]] = set()
    tool_map = {t.id: t for t in tools}

    for t in tools:
        edges.append(GraphEdge(source=t.id, target=f"domain:{t.primary_domain}", kind="primary_domain", weight=1.0))
        for sec in t.secondary_domains:
            edges.append(GraphEdge(source=t.id, target=f"domain:{sec}", kind="secondary_domain", weight=0.6))

        # Curated related tools get priority
        curated_neighbors = [rid for rid in t.related_tools if rid in tool_map and rid != t.id]
        candidates: Counter[str] = Counter()
        t_toks = token_sets[t.id]
        for tok in t_toks:
            w = idf.get(tok, 1.0)
            for cand_id in inv_idx.get(tok, []):
                if cand_id != t.id:
                    candidates[cand_id] += w

        norm_t = math.sqrt(sum(idf[tok] ** 2 for tok in t_toks)) or 1.0
        scored: list[tuple[str, float]] = []
        for cand_id, dot in candidates.most_common(25):
            cand_tool = tool_map[cand_id]
            if cand_tool.is_astro_core != t.is_astro_core:
                continue
            norm_c = math.sqrt(sum(idf[tok] ** 2 for tok in token_sets[cand_id])) or 1.0
            sim = dot / (norm_t * norm_c)
            if cand_tool.primary_domain == t.primary_domain:
                sim += 0.12
            if sim >= 0.28:
                scored.append((cand_id, round(sim, 3)))

        scored.sort(key=lambda x: x[1], reverse=True)
        top_neighbors = list(dict.fromkeys([*curated_neighbors, *[cid for cid, _ in scored]]))[:4]
        t.related_tools = top_neighbors

        for nid in top_neighbors[:3]:
            pair = (min(t.id, nid), max(t.id, nid))
            if pair not in seen_tool_edges:
                seen_tool_edges.add(pair)
                edges.append(GraphEdge(source=pair[0], target=pair[1], kind="related_tool", weight=0.75))

    return GraphData(nodes=nodes, edges=edges)


def _apply_curated_overrides(
    tools_by_fullname: dict[str, ToolEntry],
    curated_dir: Path,
    taxonomy: dict[str, Any],
) -> None:
    if not curated_dir.exists():
        return
    for yaml_path in sorted(curated_dir.glob("*.yaml")):
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not isinstance(raw.get("tools"), list):
            continue
        for item in raw["tools"]:
            if not isinstance(item, dict) or not item.get("full_name"):
                continue
            fn = item["full_name"]
            fn_key = fn.lower()
            existing = tools_by_fullname.get(fn_key)
            if existing is None:
                # New curated community tool
                owner, name = fn.split("/", 1)
                tid = slugify_id(fn)
                docs = [DocLink(**d) for d in item.get("docs", [])]
                rtd_url = item.get("readthedocs_url")
                if rtd_url and not any(d.url == rtd_url for d in docs):
                    docs.insert(0, DocLink(label="ReadTheDocs", url=rtd_url, kind="readthedocs"))
                articles = [
                    ArticleRef(**{**a, "source": "curated"})
                    for a in item.get("articles", [])
                ]
                examples = [ExampleLink(**e) for e in item.get("examples", [])]
                tools_by_fullname[fn_key] = ToolEntry(
                    id=tid,
                    name=item.get("name", name),
                    full_name=fn,
                    url=item.get("url", f"https://github.com/{fn}"),
                    owner=owner,
                    description=item.get("description"),
                    primary_domain=item.get("primary_domain", "surveys-catalogs"),
                    secondary_domains=item.get("secondary_domains", []),
                    stack_layer=item.get("stack_layer", "L4"),
                    ecosystems=item.get("ecosystems", []),
                    tags=item.get("tags", []),
                    is_astro_core=item.get("is_astro_core", True),
                    docs=docs,
                    has_readthedocs=bool(rtd_url) or any(d.kind == "readthedocs" for d in docs),
                    readthedocs_url=rtd_url,
                    articles=articles,
                    bibtex=articles[0].bibtex if articles else None,
                    examples=examples,
                    quickstart_snippet=item.get("quickstart_snippet"),
                    related_tools=[slugify_id(r) if "/" in r else r for r in item.get("related_tools", [])],
                    source="curated",
                )
            else:
                # Override / enrich harvested tool
                for field in (
                    "name",
                    "description",
                    "primary_domain",
                    "secondary_domains",
                    "stack_layer",
                    "is_astro_core",
                    "quickstart_snippet",
                ):
                    if field in item and item[field] is not None:
                        setattr(existing, field, item[field])
                if item.get("ecosystems"):
                    existing.ecosystems = list(dict.fromkeys([*item["ecosystems"], *existing.ecosystems]))[:6]
                if item.get("tags"):
                    existing.tags = list(dict.fromkeys([*item["tags"], *existing.tags]))[:12]
                if item.get("readthedocs_url"):
                    rtd = item["readthedocs_url"]
                    existing.readthedocs_url = rtd
                    existing.has_readthedocs = True
                    if not any(d.url == rtd for d in existing.docs):
                        existing.docs.insert(0, DocLink(label="ReadTheDocs", url=rtd, kind="readthedocs"))
                for d in item.get("docs", []):
                    if not any(ex.url == d["url"] for ex in existing.docs):
                        existing.docs.append(DocLink(**d))
                for a in item.get("articles", []):
                    if not any(ex.url == a["url"] for ex in existing.articles):
                        existing.articles.insert(0, ArticleRef(**{**a, "source": "curated"}))
                for e in item.get("examples", []):
                    if not any(ex.url == e["url"] for ex in existing.examples):
                        existing.examples.append(ExampleLink(**e))
                if item.get("related_tools"):
                    existing.related_tools = [
                        slugify_id(r) if "/" in r else r for r in item["related_tools"]
                    ]


def build_catalog(
    raw_jsonl: Path,
    taxonomy_path: Path,
    curated_dir: Path,
    output_catalog: Path,
    web_public_catalog: Path | None = None,
) -> Catalog:
    taxonomy = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8"))
    tools_by_fullname: dict[str, ToolEntry] = {}

    if raw_jsonl.exists():
        with raw_jsonl.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                raw_rec = json.loads(line)
                if raw_rec.get("isPrivate", False):
                    continue
                canon, fork_url, is_fork_upstream = _pick_canonical_node(raw_rec)
                if canon.get("isPrivate", False):
                    continue
                full_name = canon["nameWithOwner"]
                fn_key = full_name.lower()
                if fn_key in tools_by_fullname:
                    continue

                name = canon["name"]
                owner = full_name.split("/", 1)[0]
                repo_url = canon["url"]
                default_branch = (canon.get("defaultBranchRef") or {}).get("name") or "main"
                topics = [
                    n["topic"]["name"]
                    for n in (canon.get("repositoryTopics") or {}).get("nodes", [])
                    if n and n.get("topic")
                ]
                lang_obj = canon.get("primaryLanguage") or {}
                language = lang_obj.get("name")
                language_color = lang_obj.get("color")
                license_id = (canon.get("licenseInfo") or {}).get("spdxId")

                readme_text = _get_blob_text(canon, "readmeMd", "readmeLower", "readmeRst")
                if not readme_text and is_fork_upstream:
                    readme_text = _get_blob_text(raw_rec, "readmeMd", "readmeLower", "readmeRst")
                citation_text = _get_blob_text(canon, "citation")
                if not citation_text and is_fork_upstream:
                    citation_text = _get_blob_text(raw_rec, "citation")

                root_entries = ((canon.get("rootTree") or {}).get("entries")) or []
                if not root_entries and is_fork_upstream:
                    root_entries = ((raw_rec.get("rootTree") or {}).get("entries")) or []

                description = canon.get("description") or raw_rec.get("description")
                readme_summary = clean_readme_summary(readme_text)
                quickstart = extract_quickstart_snippet(readme_text)
                articles, bibtex = extract_articles_and_bibtex(readme_text, citation_text)
                docs, has_rtd, rtd_url = extract_docs(
                    canon.get("homepageUrl") or raw_rec.get("homepageUrl"),
                    readme_text,
                    root_entries,
                    repo_url,
                    default_branch,
                    repo_name=name,
                )
                examples = extract_examples(readme_text, root_entries, repo_url, default_branch)
                build_specs = sorted(
                    {
                        e["name"]
                        for e in root_entries
                        if e.get("type") == "blob" and e.get("name") in BUILD_SPEC_FILES
                    }
                )

                primary_domain, secondary_domains, stack_layer, ecosystems, tags, is_astro_core = classify_tool(
                    name=name,
                    owner=owner,
                    description=description or "",
                    topics=topics,
                    readme_text=readme_text,
                    language=language,
                    taxonomy=taxonomy,
                )

                entry = ToolEntry(
                    id=slugify_id(full_name),
                    name=name,
                    full_name=full_name,
                    url=repo_url,
                    fork_url=fork_url,
                    is_fork_of_upstream=is_fork_upstream,
                    is_private=False,
                    owner=owner,
                    description=description,
                    readme_summary=readme_summary,
                    quickstart_snippet=quickstart,
                    primary_language=language,
                    language_color=language_color,
                    license=license_id,
                    stars=canon.get("stargazerCount", 0),
                    forks=canon.get("forkCount", 0),
                    pushed_at=canon.get("pushedAt"),
                    archived=bool(canon.get("isArchived", False)),
                    topics=topics,
                    primary_domain=primary_domain,
                    secondary_domains=secondary_domains,
                    stack_layer=stack_layer,  # type: ignore[arg-type]
                    ecosystems=ecosystems,
                    tags=tags,
                    is_astro_core=is_astro_core,
                    docs=docs,
                    has_readthedocs=has_rtd,
                    readthedocs_url=rtd_url,
                    articles=articles,
                    bibtex=bibtex,
                    examples=examples,
                    build_specs=build_specs,
                    source="github_census",
                )
                tools_by_fullname[fn_key] = entry

    _apply_curated_overrides(tools_by_fullname, curated_dir, taxonomy)

    tools = sorted(
        tools_by_fullname.values(),
        key=lambda t: (not t.is_astro_core, -t.stars, t.name.lower()),
    )

    graph = compute_graph_and_coords(tools, taxonomy)

    domain_counts = Counter(t.primary_domain for t in tools)
    astro_domain_counts = Counter(t.primary_domain for t in tools if t.is_astro_core)
    layer_counts = Counter(t.stack_layer for t in tools)
    lang_counts = Counter(t.primary_language or "Unknown" for t in tools)

    stats = {
        "total_tools": len(tools),
        "astro_core_tools": sum(1 for t in tools if t.is_astro_core),
        "with_readthedocs": sum(1 for t in tools if t.has_readthedocs),
        "with_docs": sum(1 for t in tools if t.docs),
        "with_papers": sum(1 for t in tools if t.articles),
        "with_examples": sum(1 for t in tools if t.examples),
        "with_quickstart": sum(1 for t in tools if t.quickstart_snippet),
        "domain_counts": dict(domain_counts),
        "astro_domain_counts": dict(astro_domain_counts),
        "layer_counts": dict(layer_counts),
        "top_languages": dict(lang_counts.most_common(12)),
        "graph_nodes": len(graph.nodes),
        "graph_edges": len(graph.edges),
    }

    catalog = Catalog(
        generated_at=dt.datetime.now(dt.timezone.utc).isoformat(),
        source_account="mardom",
        taxonomy=taxonomy,
        stats=stats,
        tools=tools,
        graph=graph,
    )

    output_catalog.parent.mkdir(parents=True, exist_ok=True)
    serialized = catalog.model_dump_json(indent=2)
    output_catalog.write_text(serialized, encoding="utf-8")

    if web_public_catalog is not None:
        web_public_catalog.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output_catalog, web_public_catalog)

    return catalog
