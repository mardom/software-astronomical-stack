import React, { useMemo, useState } from 'react';
import { BookOpen, ExternalLink, FileText, FlaskConical, Star } from 'lucide-react';
import { DomainMeta, ToolEntry } from '../types';

interface Props {
  tools: ToolEntry[];
  domains: DomainMeta[];
  onSelectTool: (tool: ToolEntry) => void;
}

export const CatalogExplorer: React.FC<Props> = ({ tools, domains, onSelectTool }) => {
  const [sortBy, setSortBy] = useState<'stars' | 'name' | 'layer'>('stars');
  const [page, setPage] = useState(0);
  const pageSize = 48;

  const domainMap = useMemo(() => new Map(domains.map((d) => [d.id, d])), [domains]);

  const sorted = useMemo(() => {
    const arr = [...tools];
    if (sortBy === 'stars') arr.sort((a, b) => b.stars - a.stars);
    else if (sortBy === 'name') arr.sort((a, b) => a.name.localeCompare(b.name));
    else arr.sort((a, b) => a.stack_layer.localeCompare(b.stack_layer) || b.stars - a.stars);
    return arr;
  }, [tools, sortBy]);

  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize));
  const safePage = Math.min(page, pageCount - 1);
  const slice = sorted.slice(safePage * pageSize, (safePage + 1) * pageSize);

  return (
    <div className="scroll-pane">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>Catalog Explorer ({tools.length} tools)</h2>
          <p style={{ margin: '4px 0 0', fontSize: 12.5, color: '#94a3b8' }}>
            Direct access to repositories, ReadTheDocs portals, scientific papers, and example notebooks.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 12, color: '#94a3b8' }}>Sort by:</span>
          <select
            className="filter-select"
            value={sortBy}
            onChange={(e) => {
              setSortBy(e.target.value as 'stars' | 'name' | 'layer');
              setPage(0);
            }}
          >
            <option value="stars">Stars (High → Low)</option>
            <option value="name">Name (A → Z)</option>
            <option value="layer">Stack Layer (L0 → L5)</option>
          </select>
        </div>
      </div>

      <div className="tool-card-grid">
        {slice.map((tool) => {
          const dom = domainMap.get(tool.primary_domain);
          return (
            <div
              key={tool.id}
              className="tool-card"
              onClick={() => onSelectTool(tool)}
              style={{ borderLeft: `3px solid ${dom?.color || '#38bdf8'}` }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                <strong style={{ fontSize: 14 }}>{tool.name}</strong>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <span className="badge badge-layer">{tool.stack_layer}</span>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 3, fontSize: 11.5, color: '#94a3b8' }}>
                    <Star size={12} color="#fbbf24" /> {tool.stars}
                  </span>
                </div>
              </div>
              <div className="mono" style={{ fontSize: 11, color: '#64748b' }}>
                {tool.full_name}
                {tool.primary_language ? ` · ${tool.primary_language}` : ''}
              </div>
              <div style={{ fontSize: 12, color: '#cbd5e1', lineHeight: 1.45 }}>
                {(tool.description || tool.readme_summary || 'No description available.').slice(0, 140)}
              </div>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 'auto', paddingTop: 4 }}>
                <a
                  href={tool.url}
                  target="_blank"
                  rel="noreferrer"
                  onClick={(e) => e.stopPropagation()}
                  className="badge"
                  style={{ background: 'rgba(148,163,184,0.14)', color: '#e2e8f0' }}
                >
                  <ExternalLink size={10} /> GitHub
                </a>
                {tool.readthedocs_url && (
                  <a
                    href={tool.readthedocs_url}
                    target="_blank"
                    rel="noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="badge badge-rtd"
                  >
                    <BookOpen size={10} /> ReadTheDocs
                  </a>
                )}
                {tool.articles[0] && (
                  <a
                    href={tool.articles[0].url}
                    target="_blank"
                    rel="noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="badge badge-paper"
                  >
                    <FileText size={10} /> {tool.articles[0].arxiv_id ? `arXiv:${tool.articles[0].arxiv_id}` : 'Paper'}
                  </a>
                )}
                {tool.examples[0] && (
                  <a
                    href={tool.examples[0].url}
                    target="_blank"
                    rel="noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="badge badge-ex"
                  >
                    <FlaskConical size={10} /> {tool.examples[0].label}
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {pageCount > 1 && (
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 10, marginTop: 22 }}>
          <button
            className="pill-btn"
            disabled={safePage === 0}
            onClick={() => setPage((p) => Math.max(0, p - 1))}
          >
            Previous
          </button>
          <span style={{ fontSize: 12, color: '#94a3b8' }}>
            Page {safePage + 1} of {pageCount}
          </span>
          <button
            className="pill-btn"
            disabled={safePage >= pageCount - 1}
            onClick={() => setPage((p) => Math.min(pageCount - 1, p + 1))}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};
