"""Unit tests for README/CITATION.cff extraction and classification."""

from pathlib import Path
import yaml

from astro_stack.enrich import (
    clean_readme_summary,
    classify_tool,
    extract_articles_and_bibtex,
    extract_docs,
    extract_examples,
    extract_quickstart_snippet,
)
from astro_stack.github_harvest import build_query

ROOT = Path(__file__).resolve().parents[1]


def test_extract_articles_and_bibtex():
    readme = """
# MyAstroCode

If you use this code, please cite https://arxiv.org/abs/2305.01234 and
https://ui.adsabs.harvard.edu/abs/2023ApJ...950...12A or JOSS https://joss.theoj.org/papers/10.21105/joss.05123
and ASCL https://ascl.net/2305.001.

```bibtex
@article{Smith2023,
  title = {MyAstroCode},
  author = {Smith, Jane},
  year = {2023}
}
```
"""
    cff = """
cff-version: 1.2.0
title: MyAstroCode
preferred-citation:
  type: article
  title: "MyAstroCode: Fast Cosmology"
  authors:
    - given-names: Jane
      family-names: Smith
  year: 2023
  doi: 10.3847/1538-4357/acd123
"""
    articles, bibtex = extract_articles_and_bibtex(readme, cff)
    assert len(articles) >= 4
    assert any(a.arxiv_id == "2305.01234" for a in articles)
    assert any(a.ads_bibcode == "2023ApJ...950...12A" for a in articles)
    assert any(a.doi == "10.21105/joss.05123" for a in articles)
    assert any(a.ascl_id == "2305.001" for a in articles)
    assert any(a.source == "citation_cff" and a.title == "MyAstroCode: Fast Cosmology" for a in articles)
    assert bibtex is not None and "@article{Smith2023" in bibtex


def test_extract_docs_and_examples():
    readme = """
# py4radiation

Read the docs at https://py4radiation.readthedocs.io/en/latest/ or try on
https://colab.research.google.com/github/org/repo/blob/main/demo.ipynb

## Quickstart
```python
import py4radiation
py4radiation.run()
```
"""
    tree = [
        {"name": "docs", "type": "tree"},
        {"name": "examples", "type": "tree"},
        {"name": "demo.ipynb", "type": "blob"},
    ]
    docs, has_rtd, rtd_url = extract_docs(
        "https://py4radiation.readthedocs.io",
        readme,
        tree,
        "https://github.com/cPhysPlus/py4radiation",
        "main",
    )
    assert has_rtd is True
    assert rtd_url == "https://py4radiation.readthedocs.io"
    assert any(d.kind == "github_docs" for d in docs)

    examples = extract_examples(readme, tree, "https://github.com/cPhysPlus/py4radiation", "main")
    assert len(examples) >= 3
    assert any(e.kind == "examples_dir" for e in examples)
    assert any(e.kind == "colab" for e in examples)

    summary = clean_readme_summary(readme)
    assert summary is not None and "Read the docs" in summary
    snippet = extract_quickstart_snippet(readme)
    assert snippet is not None and "import py4radiation" in snippet


def test_classify_tool_domains_and_layers():
    taxonomy = yaml.safe_load((ROOT / "taxonomy.yaml").read_text(encoding="utf-8"))
    dom, sec, layer, ecos, _, is_astro = classify_tool(
        name="skykatana",
        owner="samotracio",
        description="A package to create pixelized spatial masks for large astronomical surveys using healsparse",
        topics=["lsst", "healpix"],
        readme_text="Creates spatial survey masks for Rubin LSST.",
        language="Python",
        taxonomy=taxonomy,
    )
    assert is_astro is True
    assert dom == "surveys-catalogs"
    assert layer == "L1"
    assert "Rubin/LSST" in ecos
    assert "HEALPix/Spherical" in ecos


def test_build_query_viewer_vs_user():
    viewer_q = build_query(page_size=10, username=None)
    assert "viewer {" in viewer_q
    assert "affiliations: [OWNER]" in viewer_q

    user_q = build_query(page_size=10, username="mardom")
    assert 'user(login: "mardom")' in user_q
    assert "ownerAffiliations: [OWNER]" in user_q
