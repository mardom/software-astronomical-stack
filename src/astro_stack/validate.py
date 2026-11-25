"""Validation utilities for curated YAMLs, taxonomy, and generated catalog."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import yaml

from astro_stack.models import Catalog


def validate_project(
    root: Path,
    check_catalog: bool = True,
) -> list[str]:
    errors: list[str] = []

    taxonomy_path = root / "taxonomy.yaml"
    schema_path = root / "schema" / "tool.schema.json"
    curated_dir = root / "data" / "curated"
    catalog_path = root / "data" / "catalog.json"

    if not taxonomy_path.exists():
        errors.append(f"Missing taxonomy.yaml at {taxonomy_path}")
        return errors
    taxonomy = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8"))
    domain_ids = {d["id"] for d in taxonomy.get("domains", [])}
    layer_ids = {l["id"] for l in taxonomy.get("layers", [])}

    if not schema_path.exists():
        errors.append(f"Missing JSON schema at {schema_path}")
    else:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        for yaml_file in sorted(curated_dir.glob("*.yaml")):
            try:
                data = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
                jsonschema.validate(instance=data, schema=schema)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Curated file {yaml_file.name} failed validation: {exc}")

    if check_catalog:
        if not catalog_path.exists():
            errors.append(f"Missing generated catalog at {catalog_path}")
            return errors
        try:
            catalog = Catalog.model_validate_json(catalog_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Catalog failed Pydantic validation: {exc}")
            return errors

        node_ids = {n.id for n in catalog.graph.nodes}
        tool_ids = set()
        for tool in catalog.tools:
            if tool.is_private:
                errors.append(f"Security violation: private repo leaked into catalog: {tool.full_name}")
            if tool.id in tool_ids:
                errors.append(f"Duplicate tool id: {tool.id}")
            tool_ids.add(tool.id)
            if tool.primary_domain not in domain_ids:
                errors.append(f"Tool {tool.id} has unknown primary_domain {tool.primary_domain}")
            for sec in tool.secondary_domains:
                if sec not in domain_ids:
                    errors.append(f"Tool {tool.id} has unknown secondary_domain {sec}")
            if tool.stack_layer not in layer_ids:
                errors.append(f"Tool {tool.id} has unknown stack_layer {tool.stack_layer}")

        for edge in catalog.graph.edges:
            if edge.source not in node_ids:
                errors.append(f"Dangling graph edge source: {edge.source}")
            if edge.target not in node_ids:
                errors.append(f"Dangling graph edge target: {edge.target}")

    return errors
