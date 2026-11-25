import React, { useState } from 'react';
import {
  BookOpen,
  Check,
  Copy,
  ExternalLink,
  FileCode2,
  FileText,
  FlaskConical,
  GitFork,
  Network,
  Star,
  X,
} from 'lucide-react';
import { DomainMeta, LayerMeta, ToolEntry } from '../types';

interface Props {
  tool: ToolEntry;
  toolsById: Map<string, ToolEntry>;
  domainsById: Map<string, DomainMeta>;
  layersById: Map<string, LayerMeta>;
  onClose: () => void;
  onSelectTool: (tool: ToolEntry) => void;
}

export const ToolDetailDrawer: React.FC<Props> = ({
  tool,
  toolsById,
  domainsById,
  layersById,
  onClose,
  onSelectTool,
}) => {
  const [copiedBib, setCopiedBib] = useState(false);
  const [copiedQuick, setCopiedQuick] = useState(false);

  const dom = domainsById.get(tool.primary_domain);
  const layer = layersById.get(tool.stack_layer);

  const copyText = async (text: string, setter: (v: boolean) => void) => {
    try {
      await navigator.clipboard.writeText(text);
      setter(true);
      setTimeout(() => setter(false), 1800);
    } catch {
      // Ignore clipboard errors in restricted browsers
    }
  };

  return (
    <>
      <div className="drawer-backdrop" onClick={onClose} />
      <aside className="drawer" aria-label={tool.name}>
        <div className="drawer-header">
          <div style={{ minWidth: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <h2 style={{ margin: 0, fontSize: 19 }}>{tool.name}</h2>
              <span
                className="badge"
                style={{
                  background: `${dom?.color || '#38bdf8'}22`,
                  color: dom?.color || '#38bdf8',
                  borderColor: `${dom?.color || '#38bdf8'}55`,
                }}
              >
                {dom?.short_name || tool.primary_domain}
              </span>
              <span className="badge badge-layer">{layer?.short_name || tool.stack_layer}</span>
            </div>
            <div className="mono" style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>
              {tool.full_name}
              {tool.primary_language ? ` · ${tool.primary_language}` : ''}
              {tool.license ? ` · ${tool.license}` : ''}
            </div>
          </div>
          <button className="icon-btn" onClick={onClose} title="Close details">
            <X size={16} />
          </button>
        </div>

        <div className="drawer-body">
          {/* Primary Action Bar */}
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <a href={tool.url} target="_blank" rel="noreferrer" className="action-link primary">
              <ExternalLink size={14} /> GitHub Repo
            </a>
            {tool.fork_url && (
              <a href={tool.fork_url} target="_blank" rel="noreferrer" className="action-link">
                <GitFork size={14} /> mardom Fork
              </a>
            )}
            {tool.readthedocs_url && (
              <a
                href={tool.readthedocs_url}
                target="_blank"
                rel="noreferrer"
                className="action-link"
                style={{ borderColor: 'rgba(52,211,153,0.45)', color: '#6ee7b7' }}
              >
                <BookOpen size={14} /> ReadTheDocs
              </a>
            )}
            <span className="action-link" style={{ cursor: 'default' }}>
              <Star size={14} color="#fbbf24" /> {tool.stars} stars
            </span>
          </div>

          {/* Description & README Summary */}
          <div>
            <h3 className="section-title">Overview</h3>
            {tool.description && (
              <p style={{ margin: '0 0 8px', fontSize: 13.5, lineHeight: 1.5, color: '#f1f5f9' }}>
                {tool.description}
              </p>
            )}
            {tool.readme_summary && tool.readme_summary !== tool.description && (
              <p style={{ margin: 0, fontSize: 12.5, lineHeight: 1.55, color: '#94a3b8' }}>
                {tool.readme_summary}
              </p>
            )}
            {(tool.ecosystems.length > 0 || tool.tags.length > 0) && (
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 10 }}>
                {tool.ecosystems.map((eco) => (
                  <span
                    key={eco}
                    className="badge"
                    style={{ background: 'rgba(56,189,248,0.12)', color: '#7dd3fc', borderColor: 'rgba(56,189,248,0.28)' }}
                  >
                    {eco}
                  </span>
                ))}
                {tool.tags.slice(0, 8).map((tag) => (
                  <span
                    key={tag}
                    className="badge"
                    style={{ background: 'rgba(148,163,184,0.1)', color: '#cbd5e1' }}
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Documentation & Build Specs */}
          {(tool.docs.length > 0 || tool.build_specs.length > 0) && (
            <div>
              <h3 className="section-title">Documentation & Specifications</h3>
              {tool.docs.length > 0 && (
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 8 }}>
                  {tool.docs.map((d) => (
                    <a key={d.url} href={d.url} target="_blank" rel="noreferrer" className="action-link">
                      <BookOpen size={13} /> {d.label}
                    </a>
                  ))}
                </div>
              )}
              {tool.build_specs.length > 0 && (
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                  <FileCode2 size={14} color="#94a3b8" />
                  {tool.build_specs.map((spec) => (
                    <span
                      key={spec}
                      className="mono badge"
                      style={{ background: 'rgba(15,23,42,0.9)', color: '#cbd5e1', borderColor: 'rgba(148,163,184,0.24)' }}
                    >
                      {spec}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Related Articles & BibTeX */}
          {tool.articles.length > 0 && (
            <div>
              <h3 className="section-title">Related Articles & Citations</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {tool.articles.map((art, i) => (
                  <div
                    key={`${art.url}-${i}`}
                    style={{
                      background: 'rgba(15, 23, 42, 0.72)',
                      border: '1px solid rgba(192, 132, 252, 0.3)',
                      borderRadius: 10,
                      padding: '10px 12px',
                    }}
                  >
                    {art.title && (
                      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 4 }}>{art.title}</div>
                    )}
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center', fontSize: 11.5 }}>
                      {art.arxiv_id && <span className="badge badge-paper">arXiv:{art.arxiv_id}</span>}
                      {art.doi && <span className="badge badge-paper">DOI:{art.doi}</span>}
                      {art.ads_bibcode && <span className="badge badge-paper">ADS:{art.ads_bibcode}</span>}
                      {art.ascl_id && <span className="badge badge-paper">ASCL:{art.ascl_id}</span>}
                      {art.year && <span style={{ color: '#94a3b8' }}>({art.year})</span>}
                      <a
                        href={art.url}
                        target="_blank"
                        rel="noreferrer"
                        style={{ color: '#c084fc', marginLeft: 'auto', display: 'inline-flex', alignItems: 'center', gap: 4 }}
                      >
                        <FileText size={12} /> Open Article
                      </a>
                    </div>
                  </div>
                ))}
              </div>
              {tool.bibtex && (
                <div style={{ marginTop: 10 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 5 }}>
                    <span style={{ fontSize: 11.5, color: '#94a3b8' }}>BibTeX Citation</span>
                    <button className="pill-btn" onClick={() => copyText(tool.bibtex!, setCopiedBib)}>
                      {copiedBib ? <Check size={12} /> : <Copy size={12} />}
                      {copiedBib ? 'Copied' : 'Copy BibTeX'}
                    </button>
                  </div>
                  <pre className="code-block">{tool.bibtex}</pre>
                </div>
              )}
            </div>
          )}

          {/* Examples, Notebooks & Quickstart */}
          {(tool.examples.length > 0 || tool.quickstart_snippet) && (
            <div>
              <h3 className="section-title">Examples, Notebooks & Quickstart</h3>
              {tool.examples.length > 0 && (
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 10 }}>
                  {tool.examples.map((ex) => (
                    <a
                      key={ex.url}
                      href={ex.url}
                      target="_blank"
                      rel="noreferrer"
                      className="action-link"
                      style={{ borderColor: 'rgba(251,191,36,0.4)', color: '#fde68a' }}
                    >
                      <FlaskConical size={13} /> {ex.label}
                    </a>
                  ))}
                </div>
              )}
              {tool.quickstart_snippet && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 5 }}>
                    <span style={{ fontSize: 11.5, color: '#94a3b8' }}>Quickstart / Usage</span>
                    <button className="pill-btn" onClick={() => copyText(tool.quickstart_snippet!, setCopiedQuick)}>
                      {copiedQuick ? <Check size={12} /> : <Copy size={12} />}
                      {copiedQuick ? 'Copied' : 'Copy'}
                    </button>
                  </div>
                  <pre className="code-block">{tool.quickstart_snippet}</pre>
                </div>
              )}
            </div>
          )}

          {/* Related Tools */}
          {tool.related_tools.length > 0 && (
            <div>
              <h3 className="section-title">Connected Tools in Constellation</h3>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                {tool.related_tools.map((rid) => {
                  const neighbor = toolsById.get(rid);
                  if (!neighbor) return null;
                  return (
                    <button
                      key={rid}
                      className="action-link"
                      onClick={() => onSelectTool(neighbor)}
                    >
                      <Network size={13} color="#38bdf8" />
                      <span>{neighbor.name}</span>
                      <span className="mono" style={{ fontSize: 10.5, color: '#64748b' }}>
                        {neighbor.stack_layer}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Community Contribution Link */}
          <div style={{ borderTop: '1px solid rgba(148,163,184,0.16)', paddingTop: 12, fontSize: 12, color: '#94a3b8' }}>
            Want to add a missing paper, ReadTheDocs link, or refine stack classification?{' '}
            <a
              href="https://github.com/mardom/software-astronomical-stack/blob/main/CONTRIBUTING.md"
              target="_blank"
              rel="noreferrer"
              style={{ color: '#38bdf8' }}
            >
              Contribute via Pull Request →
            </a>
          </div>
        </div>
      </aside>
    </>
  );
};
