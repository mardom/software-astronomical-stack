"""Integration tests for generated data/catalog.json integrity."""

from pathlib import Path

from astro_stack.models import Catalog
from astro_stack.validate import validate_project

ROOT = Path(__file__).resolve().parents[1]


def test_validate_project_passes():
    errors = validate_project(ROOT, check_catalog=True)
    assert errors == [], f"Validation errors found: {errors}"


def test_catalog_completeness_and_privacy():
    catalog_path = ROOT / "data" / "catalog.json"
    assert catalog_path.exists()
    catalog = Catalog.model_validate_json(catalog_path.read_text(encoding="utf-8"))
    assert len(catalog.tools) >= 900
    assert all(not t.is_private for t in catalog.tools)
    assert catalog.stats["with_readthedocs"] > 0
    assert catalog.stats["with_papers"] > 0
    assert catalog.stats["with_examples"] > 0
    assert len(catalog.graph.nodes) > len(catalog.tools)
    assert len(catalog.graph.edges) > len(catalog.tools)
