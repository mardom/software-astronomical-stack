# Curated Overrides & Community Contributions

This directory holds curated YAML files (`*.yaml`) that either:
1. **Enrich or override** automatically harvested repositories (e.g., adding a missing paper BibTeX, ReadTheDocs link, or refining the science domain / stack layer).
2. **Add new astronomical software tools** not yet present in the automated GitHub census.

All `*.yaml` files in this directory are validated against `schema/tool.schema.json` when running `uv run astro-stack validate` or in CI on Pull Requests.

See [CONTRIBUTING.md](../../CONTRIBUTING.md) for examples and guidelines.
