import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  BookOpen,
  FileText,
  FlaskConical,
  Layers,
  Network,
  Search,
  Sparkles,
  Table2,
  X,
} from 'lucide-react';
import { Catalog, ToolEntry, ViewMode } from './types';
import { ConstellationGraph } from './components/ConstellationGraph';
import { ScienceStackView } from './components/ScienceStackView';
import { CatalogExplorer } from './components/CatalogExplorer';
import { ToolDetailDrawer } from './components/ToolDetailDrawer';

export const App: React.FC = () => {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [viewMode, setViewMode] = useState<ViewMode>('graph');
  const [query, setQuery] = useState('');
  const [showAstroOnly, setShowAstroOnly] = useState(true);
  const [selectedDomain, setSelectedDomain] = useState<string | null>(null);
  const [selectedLayer, setSelectedLayer] = useState<string>('');
  const [selectedLanguage, setSelectedLanguage] = useState<string>('');
  const [onlyRtd, setOnlyRtd] = useState(false);
  const [onlyPaper, setOnlyPaper] = useState(false);
  const [onlyExamples, setOnlyExamples] = useState(false);
  const [selectedTool, setSelectedTool] = useState<ToolEntry | null>(null);

  const searchInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    fetch('./data/catalog.json')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data: Catalog) => setCatalog(data))
      .catch((err: Error) => setError(`Failed to load catalog.json: ${err.message}`));
  }, []);

  // Keyboard shortcuts: '/' focuses search, Escape closes drawer
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === '/' && document.activeElement !== searchInputRef.current) {
        e.preventDefault();
        searchInputRef.current?.focus();
      } else if (e.key === 'Escape') {
        setSelectedTool(null);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  const toolsById = useMemo(() => {
    const m = new Map<string, ToolEntry>();
    catalog?.tools.forEach((t) => m.set(t.id, t));
    return m;
  }, [catalog]);

  const domainsById = useMemo(() => {
    const m = new Map(catalog?.taxonomy.domains.map((d) => [d.id, d]) || []);
    return m;
  }, [catalog]);

  const layersById = useMemo(() => {
    const m = new Map(catalog?.taxonomy.layers.map((l) => [l.id, l]) || []);
    return m;
  }, [catalog]);

  const filteredTools = useMemo(() => {
    if (!catalog) return [];
    const terms = query
      .trim()
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);

    return catalog.tools.filter((t) => {
      if (showAstroOnly && !t.is_astro_core) return false;
      if (selectedDomain && t.primary_domain !== selectedDomain && !t.secondary_domains.includes(selectedDomain)) {
        return false;
      }
      if (selectedLayer && t.stack_layer !== selectedLayer) return false;
      if (selectedLanguage && (t.primary_language || '') !== selectedLanguage) return false;
      if (onlyRtd && !t.has_readthedocs) return false;
      if (onlyPaper && t.articles.length === 0) return false;
      if (onlyExamples && t.examples.length === 0) return false;
      if (terms.length > 0) {
        const hay = [
          t.name,
          t.full_name,
          t.description || '',
          t.readme_summary || '',
          t.topics.join(' '),
          t.tags.join(' '),
          t.ecosystems.join(' '),
          t.articles.map((a) => `${a.title || ''} ${a.arxiv_id || ''} ${a.doi || ''}`).join(' '),
        ]
          .join(' ')
          .toLowerCase();
        if (!terms.every((term) => hay.includes(term))) return false;
      }
      return true;
    });
  }, [catalog, query, showAstroOnly, selectedDomain, selectedLayer, selectedLanguage, onlyRtd, onlyPaper, onlyExamples]);

  const matchingIds = useMemo(() => new Set(filteredTools.map((t) => t.id)), [filteredTools]);
  const hasActiveFilter =
    Boolean(query.trim()) ||
    Boolean(selectedDomain) ||
    Boolean(selectedLayer) ||
    Boolean(selectedLanguage) ||
    onlyRtd ||
    onlyPaper ||
    onlyExamples;

  const availableLanguages = useMemo(() => {
    if (!catalog) return [];
    const counts = new Map<string, number>();
    catalog.tools.forEach((t) => {
      if (showAstroOnly && !t.is_astro_core) return;
      if (t.primary_language) {
        counts.set(t.primary_language, (counts.get(t.primary_language) || 0) + 1);
      }
    });
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 15)
      .map(([lang]) => lang);
  }, [catalog, showAstroOnly]);

  if (error) {
    return (
      <div style={{ padding: 40, color: '#fda4af' }}>
        <h2>Catalog Load Error</h2>
        <p>{error}</p>
        <p style={{ color: '#94a3b8' }}>
          Run <code>uv run astro-stack build</code> to generate <code>web/public/data/catalog.json</code>.
        </p>
      </div>
    );
  }

  if (!catalog) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', height: '100%', color: '#94a3b8' }}>
        <div style={{ textAlign: 'center' }}>
          <Sparkles size={28} color="#38bdf8" />
          <p>Loading Astronomical Software Observatory…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="brand-group">
          <div className="brand-icon">
            <Sparkles size={18} />
          </div>
          <div>
            <h1 className="brand-title">Astronomical Software Stack</h1>
            <div className="brand-sub">
              {filteredTools.length} shown · {catalog.stats.astro_core_tools} astro core · {catalog.stats.with_papers} papers · {catalog.stats.with_readthedocs} ReadTheDocs
            </div>
          </div>
        </div>

        <div className="search-box">
          <Search size={15} className="search-icon" />
          <input
            ref={searchInputRef}
            type="text"
            placeholder="Search tools, photo-z, HEALPix, arXiv ID, LSST... (/)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {query && (
            <button className="search-clear" onClick={() => setQuery('')} aria-label="Clear search">
              <X size={14} />
            </button>
          )}
        </div>

        <nav className="view-tabs" aria-label="Visualization mode">
          <button
            className={`view-tab ${viewMode === 'graph' ? 'active' : ''}`}
            onClick={() => setViewMode('graph')}
          >
            <Network size={14} /> Constellation
          </button>
          <button
            className={`view-tab ${viewMode === 'stack' ? 'active' : ''}`}
            onClick={() => setViewMode('stack')}
          >
            <Layers size={14} /> Science Stack
          </button>
          <button
            className={`view-tab ${viewMode === 'catalog' ? 'active' : ''}`}
            onClick={() => setViewMode('catalog')}
          >
            <Table2 size={14} /> Catalog
          </button>
        </nav>
      </header>

      <div className="filter-bar">
        <button
          className={`pill-btn ${showAstroOnly ? 'active' : ''}`}
          onClick={() => setShowAstroOnly(!showAstroOnly)}
          title="Toggle between Astronomy Core repositories and all repositories including Computing/AI infra"
        >
          {showAstroOnly ? 'Core Astronomy' : 'All (+ Computing & AI)'}
        </button>

        <select
          className="filter-select"
          value={selectedDomain || ''}
          onChange={(e) => setSelectedDomain(e.target.value || null)}
        >
          <option value="">All Science Domains</option>
          {catalog.taxonomy.domains.map((d) => (
            <option key={d.id} value={d.id}>
              {d.short_name}
            </option>
          ))}
        </select>

        <select
          className="filter-select"
          value={selectedLayer}
          onChange={(e) => setSelectedLayer(e.target.value)}
        >
          <option value="">All Stack Layers (L0–L5)</option>
          {catalog.taxonomy.layers.map((l) => (
            <option key={l.id} value={l.id}>
              {l.name}
            </option>
          ))}
        </select>

        <select
          className="filter-select"
          value={selectedLanguage}
          onChange={(e) => setSelectedLanguage(e.target.value)}
        >
          <option value="">All Languages</option>
          {availableLanguages.map((lang) => (
            <option key={lang} value={lang}>
              {lang}
            </option>
          ))}
        </select>

        <button
          className={`pill-btn ${onlyRtd ? 'active-emerald' : ''}`}
          onClick={() => setOnlyRtd(!onlyRtd)}
        >
          <BookOpen size={12} /> ReadTheDocs ({catalog.stats.with_readthedocs})
        </button>

        <button
          className={`pill-btn ${onlyPaper ? 'active-purple' : ''}`}
          onClick={() => setOnlyPaper(!onlyPaper)}
        >
          <FileText size={12} /> Has Paper ({catalog.stats.with_papers})
        </button>

        <button
          className={`pill-btn ${onlyExamples ? 'active-amber' : ''}`}
          onClick={() => setOnlyExamples(!onlyExamples)}
        >
          <FlaskConical size={12} /> Examples ({catalog.stats.with_examples})
        </button>

        {hasActiveFilter && (
          <button
            className="pill-btn"
            onClick={() => {
              setQuery('');
              setSelectedDomain(null);
              setSelectedLayer('');
              setSelectedLanguage('');
              setOnlyRtd(false);
              setOnlyPaper(false);
              setOnlyExamples(false);
            }}
          >
            Reset Filters
          </button>
        )}
      </div>

      <main className="main-stage">
        {viewMode === 'graph' && (
          <ConstellationGraph
            nodes={catalog.graph.nodes}
            edges={catalog.graph.edges}
            toolsById={toolsById}
            domains={catalog.taxonomy.domains}
            layers={catalog.taxonomy.layers}
            matchingIds={matchingIds}
            hasActiveFilter={hasActiveFilter}
            selectedToolId={selectedTool?.id || null}
            selectedDomain={selectedDomain}
            showAstroOnly={showAstroOnly}
            onSelectTool={(t) => setSelectedTool(t)}
            onSelectDomain={(did) => setSelectedDomain(did)}
          />
        )}

        {viewMode === 'stack' && (
          <ScienceStackView
            tools={filteredTools}
            domains={catalog.taxonomy.domains}
            layers={catalog.taxonomy.layers}
            selectedDomain={selectedDomain}
            onSelectDomain={(did) => setSelectedDomain(did)}
            onSelectTool={(t) => setSelectedTool(t)}
          />
        )}

        {viewMode === 'catalog' && (
          <CatalogExplorer
            tools={filteredTools}
            domains={catalog.taxonomy.domains}
            onSelectTool={(t) => setSelectedTool(t)}
          />
        )}
      </main>

      {selectedTool && (
        <ToolDetailDrawer
          tool={selectedTool}
          toolsById={toolsById}
          domainsById={domainsById}
          layersById={layersById}
          onClose={() => setSelectedTool(null)}
          onSelectTool={(t) => setSelectedTool(t)}
        />
      )}
    </div>
  );
};
