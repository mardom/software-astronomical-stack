import React from 'react';
import { BookOpen, FileText, FlaskConical, Star } from 'lucide-react';
import { DomainMeta, LayerMeta, ToolEntry } from '../types';

interface Props {
  tools: ToolEntry[];
  domains: DomainMeta[];
  layers: LayerMeta[];
  selectedDomain: string | null;
  onSelectDomain: (domainId: string | null) => void;
  onSelectTool: (tool: ToolEntry) => void;
}

export const ScienceStackView: React.FC<Props> = ({
  tools,
  domains,
  layers,
  selectedDomain,
  onSelectDomain,
  onSelectTool,
}) => {
  const domainMap = new Map(domains.map((d) => [d.id, d]));

  const scopedTools = selectedDomain
    ? tools.filter(
        (t) => t.primary_domain === selectedDomain || t.secondary_domains.includes(selectedDomain)
      )
    : tools;

  // Order L5 -> L0 top-to-bottom like an architectural software stack
  const orderedLayers = [...layers].sort((a, b) => b.level - a.level);

  return (
    <div className="scroll-pane">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>Layered Astronomical Science Stack (L5 → L0)</h2>
          <p style={{ margin: '4px 0 0', fontSize: 12.5, color: '#94a3b8' }}>
            Select a science domain to inspect its vertical software stack from interactive visualization down to HPC & data foundations.
          </p>
        </div>
        {selectedDomain && (
          <button className="pill-btn active" onClick={() => onSelectDomain(null)}>
            Show All Domains
          </button>
        )}
      </div>

      {/* Domain selector strip */}
      <div className="stack-domain-grid">
        {domains.map((dom) => {
          const count = tools.filter(
            (t) => t.primary_domain === dom.id || t.secondary_domains.includes(dom.id)
          ).length;
          const isSel = selectedDomain === dom.id;
          return (
            <button
              key={dom.id}
              className={`domain-pill-card ${isSel ? 'selected' : ''}`}
              onClick={() => onSelectDomain(isSel ? null : dom.id)}
              style={{ borderLeft: `4px solid ${dom.color}` }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                <strong style={{ fontSize: 13 }}>{dom.short_name}</strong>
                <span className="mono" style={{ fontSize: 12, color: dom.color }}>
                  {count}
                </span>
              </div>
              <div style={{ fontSize: 11.5, color: '#94a3b8', marginTop: 4, lineHeight: 1.35 }}>
                {dom.description.slice(0, 95)}…
              </div>
            </button>
          );
        })}
      </div>

      {/* Vertical Stack Bands */}
      {orderedLayers.map((layer) => {
        const layerTools = scopedTools.filter((t) => t.stack_layer === layer.id);
        return (
          <div key={layer.id} className="layer-band">
            <div className="layer-header">
              <div>
                <span style={{ fontWeight: 700, fontSize: 14, color: '#e0f2fe' }}>{layer.name}</span>
                <span style={{ fontSize: 12, color: '#94a3b8', marginLeft: 10 }}>{layer.description}</span>
              </div>
              <span className="badge badge-layer">{layerTools.length} tools</span>
            </div>

            {layerTools.length === 0 ? (
              <div style={{ fontSize: 12, color: '#64748b', padding: '6px 0' }}>
                No matching tools in this layer under current filters.
              </div>
            ) : (
              <div className="tool-card-grid">
                {layerTools.slice(0, 36).map((tool) => {
                  const dom = domainMap.get(tool.primary_domain);
                  return (
                    <div
                      key={tool.id}
                      className="tool-card"
                      onClick={() => onSelectTool(tool)}
                      style={{ borderTop: `2px solid ${dom?.color || '#38bdf8'}` }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                        <strong style={{ fontSize: 13.5 }}>{tool.name}</strong>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 11.5, color: '#94a3b8' }}>
                          <Star size={12} color="#fbbf24" />
                          {tool.stars}
                        </span>
                      </div>
                      <div className="mono" style={{ fontSize: 11, color: '#64748b' }}>
                        {tool.full_name}
                        {tool.primary_language ? ` · ${tool.primary_language}` : ''}
                      </div>
                      <div style={{ fontSize: 12, color: '#cbd5e1', lineHeight: 1.4 }}>
                        {(tool.description || tool.readme_summary || 'No description provided.').slice(0, 115)}
                      </div>
                      <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap', marginTop: 'auto' }}>
                        {tool.has_readthedocs && (
                          <span className="badge badge-rtd">
                            <BookOpen size={10} /> RTD
                          </span>
                        )}
                        {tool.articles.length > 0 && (
                          <span className="badge badge-paper">
                            <FileText size={10} /> Paper
                          </span>
                        )}
                        {tool.examples.length > 0 && (
                          <span className="badge badge-ex">
                            <FlaskConical size={10} /> Examples
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
            {layerTools.length > 36 && (
              <div style={{ marginTop: 10, fontSize: 12, color: '#94a3b8' }}>
                Showing top 36 of {layerTools.length} tools in {layer.short_name}. Use Search or Catalog Explorer to view all.
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
