# Software Astronomical Stack

An open-source, community-maintained census and knowledge graph of astronomical software tools — organized across **11 Science Domains** and **6 Architectural Stack Layers (`L0`–`L5`)**, with direct access to **ReadTheDocs portals**, **arXiv / NASA ADS / DOI / ASCL papers & BibTeX**, **example notebooks**, an interactive **Constellation Graph & Science Stack Web UI**, and a **Python MCP Server**.

---

## Architecture

1. **Automated Census & Enrichment Pipeline (`src/astro_stack/`)**
   - Harvests public repositories and upstream fork parents via `gh api graphql` (strictly excluding private repositories).
   - Extracts `CITATION.cff` metadata, arXiv IDs, NASA ADS bibcodes, DOIs, JOSS/ASCL citations, BibTeX blocks, ReadTheDocs links, documentation sites, `examples/` / `notebooks/` / `tutorials/` trees, build specs, and quickstart snippets.
   - Classifies tools across Science Domains and Stack Layers (`L0` Foundation → `L5` Visualization & Education) and computes an IDF-weighted similarity knowledge graph (`data/catalog.json`).

2. **Interactive Observatory Web UI (`web/`)**
   - **Constellation Graph**: HiDPI HTML5 Canvas with `d3-zoom`, domain nebula hubs, ReadTheDocs/Paper orbital rings, neighborhood highlighting, and toggleable **Stack Grid** layout.
   - **Science Stack Matrix**: Vertical `L5 → L0` layered stack view scoped by any Science Domain.
   - **Catalog Explorer & Detail Drawer**: Instant search (`/`), BibTeX 1-click copy, quickstart snippets, ReadTheDocs links, and clickable graph neighbors.

3. **Python MCP Server (`astro-stack-mcp`)**
   - Built with `mcp.server.mcpserver.MCPServer` (`mcp >= 2.0`), exposing 8 search/graph/citation/docs/pipeline tools and 4 MCP resources over `stdio` or `streamable-http`.

---

## Quickstart

### 1. Python Environment & Census Build
```bash
uv sync
uv run astro-stack harvest   # requires authenticated `gh` CLI
uv run astro-stack build     # generates data/catalog.json and web/public/data/catalog.json
uv run astro-stack validate  # validates schema, taxonomy, and graph integrity
uv run astro-stack stats
```

### 2. Interactive Web UI
```bash
cd web
npm install
npm run dev
```
Open the local Vite URL printed in the terminal (e.g. `http://localhost:5173`).

### 3. Run the MCP Server
```bash
uv run astro-stack-mcp
```

#### MCP Client Configuration (Antigravity, Claude Desktop, Cursor)
```json
{
  "mcpServers": {
    "astro-stack": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/software-astronomical-stack",
        "run",
        "astro-stack-mcp"
      ]
    }
  }
}
```

#### Available MCP Tools
- `search_astro_tools` — Search by keywords, science domain, stack layer (`L0`–`L5`), language, ecosystem, ReadTheDocs, paper, or examples.
- `get_tool_details` — Full tool dossier including README summary, quickstart snippet, ReadTheDocs/docs links, papers, BibTeX, and related tools.
- `list_science_stacks` — Overview of all 11 science domains or detailed `L0 → L5` stack for a specific domain.
- `explore_tool_graph` — BFS traversal around any tool in the knowledge graph.
- `find_papers_and_citations` — Retrieve tools with linked arXiv, NASA ADS, DOI, JOSS, ASCL references and BibTeX.
- `find_docs_and_examples` — Discover ReadTheDocs sites, documentation portals, example directories, and quickstart snippets.
- `recommend_science_pipeline` — Suggest an ordered `L1 → L5` software pipeline for a research goal.
- `get_census_statistics` — Overall census counts and distributions.

---

## Automated Monthly Census

A scheduled GitHub Actions workflow ([`.github/workflows/refresh-census.yml`](.github/workflows/refresh-census.yml)) automatically scans `mardom`'s public repositories on the **1st of every month at 04:00 UTC** using the built-in `GITHUB_TOKEN` (no extra PAT required):
1. Runs `astro-stack harvest --fresh --user mardom` to discover newly created or forked public repositories.
2. Rebuilds and validates `data/catalog.json`, then runs the `pytest` suite.
3. Commits any updates to `main` and automatically triggers GitHub Pages redeployment.

You can also trigger an immediate refresh anytime from the **Actions** tab → **Monthly GitHub Census Refresh** → **Run workflow**.

---

## Contributing

We welcome contributions from the astronomical software community! You can:
- **Add a new astronomical software package** or **enrich an existing entry** (ReadTheDocs URLs, arXiv/ADS papers, BibTeX, examples, domain/layer refinements) by adding or editing a YAML file under [`data/curated/`](data/curated/README.md).
- **Submit an Issue** using the [Add or Update Astronomical Tool](.github/ISSUE_TEMPLATE/add-tool.yml) form.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the YAML format and validation steps.
