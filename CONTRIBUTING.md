# Contributing to Software Astronomical Stack

Thank you for helping grow this open-source census of astronomical software!

## Option 1: Add or Enrich a Tool via Pull Request

1. Fork this repository and create a branch.
2. Add or edit a YAML file in `data/curated/` (for example `data/curated/community_tools.yaml` or `data/curated/overrides.yaml`).
3. Follow the format validated by `schema/tool.schema.json`:

```yaml
tools:
  - full_name: "astropy/photutils"
    primary_domain: "imaging-photometry"
    secondary_domains: ["surveys-catalogs"]
    stack_layer: "L2"
    is_astro_core: true
    ecosystems: ["Astropy", "Jupyter"]
    readthedocs_url: "https://photutils.readthedocs.io/en/stable/"
    articles:
      - title: "astropy/photutils: Photometry tools"
        doi: "10.5281/zenodo.596036"
        url: "https://doi.org/10.5281/zenodo.596036"
    examples:
      - label: "Documentation Examples"
        url: "https://photutils.readthedocs.io/en/stable/user_guide/"
        kind: "tutorials_dir"
    tags: ["photometry", "psf", "source-detection"]
```

### Valid `primary_domain` / `secondary_domains` IDs
- `cosmology-lss`
- `galaxies-sed`
- `simulations-theory`
- `surveys-catalogs`
- `imaging-photometry`
- `spectroscopy-radiation`
- `time-domain-transients`
- `stars-exoplanets-solar`
- `astrostatistics-ml`
- `visualization-education`
- `computing-ai-infra`

### Valid `stack_layer` Values
- `L0` — Foundation, HPC & AI Infrastructure
- `L1` — Data Access, Surveys & Spatial Masks
- `L2` — Reduction, Imaging & Calibration
- `L3` — Simulation & Forward Modeling
- `L4` — Science Analysis & Inference
- `L5` — Visualization & Education

4. Validate and rebuild locally before opening your PR:
```bash
uv run astro-stack validate --curated-only
uv run astro-stack build
uv run astro-stack validate
uv run pytest
```

## Option 2: Suggest a Tool via GitHub Issue
Use the **Add or Update Astronomical Tool** issue template to propose a repository, ReadTheDocs link, or associated paper.
