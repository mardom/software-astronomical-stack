import React, { useEffect, useMemo, useRef, useState } from 'react';
import { select } from 'd3-selection';
import { zoom, zoomIdentity, ZoomBehavior, ZoomTransform } from 'd3-zoom';
import { Maximize2, ZoomIn, ZoomOut, Layers, Sparkles } from 'lucide-react';
import { DomainMeta, GraphLayout, GraphNode, LayerMeta, ToolEntry } from '../types';

interface Props {
  nodes: GraphNode[];
  edges: { source: string; target: string; kind: string }[];
  toolsById: Map<string, ToolEntry>;
  domains: DomainMeta[];
  layers: LayerMeta[];
  matchingIds: Set<string>;
  hasActiveFilter: boolean;
  selectedToolId: string | null;
  selectedDomain: string | null;
  showAstroOnly: boolean;
  onSelectTool: (tool: ToolEntry) => void;
  onSelectDomain: (domainId: string | null) => void;
}

export const ConstellationGraph: React.FC<Props> = ({
  nodes,
  edges,
  toolsById,
  domains,
  layers,
  matchingIds,
  hasActiveFilter,
  selectedToolId,
  selectedDomain,
  showAstroOnly,
  onSelectTool,
  onSelectDomain,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const zoomBehaviorRef = useRef<ZoomBehavior<HTMLCanvasElement, unknown> | null>(null);
  const transformRef = useRef<ZoomTransform>(zoomIdentity);

  const [layout, setLayout] = useState<GraphLayout>('constellation');
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [mousePos, setMousePos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [size, setSize] = useState<{ width: number; height: number }>({ width: 1000, height: 700 });

  const domainMap = useMemo(() => {
    const m = new Map<string, DomainMeta>();
    domains.forEach((d) => m.set(d.id, d));
    return m;
  }, [domains]);

  const visibleNodes = useMemo(() => {
    return nodes.filter((n) => {
      if (n.kind === 'domain') return layout === 'constellation';
      if (showAstroOnly && !n.is_astro_core) return false;
      return true;
    });
  }, [nodes, layout, showAstroOnly]);

  // Compute coordinates depending on Constellation vs Layers Grid layout
  const positionedNodes = useMemo(() => {
    if (layout === 'constellation') {
      return visibleNodes.map((n) => ({ ...n }));
    }
    // Layers grid: X = Domain index, Y = Stack Layer L0..L5
    const domainIdx = new Map<string, number>();
    domains.forEach((d, idx) => domainIdx.set(d.id, idx));
    const layerIdx = new Map<string, number>();
    layers.forEach((l, idx) => layerIdx.set(l.id, idx));

    const buckets = new Map<string, GraphNode[]>();
    for (const n of visibleNodes) {
      const key = `${n.domain}:${n.layer || 'L4'}`;
      const arr = buckets.get(key) || [];
      arr.push(n);
      buckets.set(key, arr);
    }

    const colWidth = 155;
    const rowHeight = 145;
    const startX = -((domains.length - 1) * colWidth) / 2;
    const startY = ((layers.length - 1) * rowHeight) / 2;

    const out: GraphNode[] = [];
    for (const [, bucket] of buckets.entries()) {
      const cols = Math.max(1, Math.ceil(Math.sqrt(bucket.length)));
      bucket.forEach((n, idx) => {
        const dIdx = domainIdx.get(n.domain) ?? 0;
        const lIdx = layerIdx.get(n.layer || 'L4') ?? 4;
        const cx = startX + dIdx * colWidth;
        const cy = startY - lIdx * rowHeight;
        const row = Math.floor(idx / cols);
        const col = idx % cols;
        const ox = (col - (cols - 1) / 2) * 16;
        const oy = (row - (Math.ceil(bucket.length / cols) - 1) / 2) * 16;
        out.push({ ...n, x: cx + ox, y: cy + oy });
      });
    }
    return out;
  }, [visibleNodes, layout, domains, layers]);

  const positionedById = useMemo(() => {
    const m = new Map<string, GraphNode>();
    positionedNodes.forEach((n) => m.set(n.id, n));
    return m;
  }, [positionedNodes]);

  const activeFocusId = hoveredNode?.id || selectedToolId;

  const neighborSet = useMemo(() => {
    const set = new Set<string>();
    if (!activeFocusId) return set;
    set.add(activeFocusId);
    for (const e of edges) {
      if (e.source === activeFocusId) set.add(e.target);
      if (e.target === activeFocusId) set.add(e.source);
    }
    return set;
  }, [activeFocusId, edges]);

  // Observe container resize
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const obs = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        if (width > 0 && height > 0) {
          setSize({ width, height });
        }
      }
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  const fitView = () => {
    const canvas = canvasRef.current;
    const zb = zoomBehaviorRef.current;
    if (!canvas || !zb || positionedNodes.length === 0) return;

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const n of positionedNodes) {
      if (n.x < minX) minX = n.x;
      if (n.x > maxX) maxX = n.x;
      if (n.y < minY) minY = n.y;
      if (n.y > maxY) maxY = n.y;
    }
    const graphW = Math.max(200, maxX - minX + 180);
    const graphH = Math.max(200, maxY - minY + 180);
    const scale = Math.min(size.width / graphW, size.height / graphH, 1.45) * 0.92;
    const cx = (minX + maxX) / 2;
    const cy = (minY + maxY) / 2;
    const tx = size.width / 2 - cx * scale;
    const ty = size.height / 2 - cy * scale;

    select(canvas).call(zb.transform, zoomIdentity.translate(tx, ty).scale(scale));
  };

  // Setup d3-zoom
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const zb = zoom<HTMLCanvasElement, unknown>()
      .scaleExtent([0.2, 6])
      .on('zoom', (event) => {
        transformRef.current = event.transform;
        draw();
      });
    zoomBehaviorRef.current = zb;
    select(canvas).call(zb);
    return () => {
      select(canvas).on('.zoom', null);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Re-fit when layout or size initializes
  useEffect(() => {
    fitView();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [layout, size.width > 100]);

  const draw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = size.width * dpr;
    canvas.height = size.height * dpr;

    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, size.width, size.height);

    const t = transformRef.current;
    ctx.translate(t.x, t.y);
    ctx.scale(t.k, t.k);

    // Draw layer bands in layer layout mode
    if (layout === 'layers') {
      const colWidth = 155;
      const rowHeight = 145;
      const startX = -((domains.length - 1) * colWidth) / 2;
      const startY = ((layers.length - 1) * rowHeight) / 2;

      ctx.font = '600 11px Inter, sans-serif';
      ctx.textAlign = 'center';
      domains.forEach((d, idx) => {
        const cx = startX + idx * colWidth;
        ctx.fillStyle = d.color;
        ctx.fillText(d.short_name, cx, startY - (layers.length - 1) * rowHeight - 90);
      });

      ctx.textAlign = 'right';
      layers.forEach((l, idx) => {
        const cy = startY - idx * rowHeight;
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.12)';
        ctx.lineWidth = 1 / t.k;
        ctx.beginPath();
        ctx.moveTo(startX - 95, cy + rowHeight / 2);
        ctx.lineTo(startX + (domains.length - 1) * colWidth + 95, cy + rowHeight / 2);
        ctx.stroke();

        ctx.fillStyle = '#94a3b8';
        ctx.fillText(l.short_name, startX - 105, cy + 4);
      });
    }

    // Draw edges
    for (const e of edges) {
      const src = positionedById.get(e.source);
      const dst = positionedById.get(e.target);
      if (!src || !dst) continue;

      const isFocusEdge =
        activeFocusId && (e.source === activeFocusId || e.target === activeFocusId);

      if (e.kind === 'secondary_domain' && !isFocusEdge) continue;
      if (e.kind === 'related_tool' && !isFocusEdge && t.k < 0.75) continue;

      const domColor = domainMap.get(src.domain)?.color || '#38bdf8';

      if (isFocusEdge) {
        ctx.strokeStyle = e.kind === 'related_tool' ? '#fbbf24' : domColor;
        ctx.globalAlpha = 0.85;
        ctx.lineWidth = 1.6 / Math.sqrt(t.k);
      } else {
        ctx.strokeStyle = e.kind === 'related_tool' ? 'rgba(148, 163, 184, 0.2)' : domColor;
        ctx.globalAlpha = hasActiveFilter ? 0.05 : e.kind === 'related_tool' ? 0.14 : 0.11;
        ctx.lineWidth = 0.7 / Math.sqrt(t.k);
      }

      ctx.beginPath();
      ctx.moveTo(src.x, src.y);
      ctx.lineTo(dst.x, dst.y);
      ctx.stroke();
    }

    ctx.globalAlpha = 1;

    // Draw tool nodes first, then domain hubs on top
    for (const n of positionedNodes) {
      if (n.kind !== 'tool') continue;
      const domColor = domainMap.get(n.domain)?.color || '#38bdf8';

      const matchesFilter = !hasActiveFilter || matchingIds.has(n.id);
      const inSelectedDomain = !selectedDomain || n.domain === selectedDomain;
      const isFocused = n.id === activeFocusId || neighborSet.has(n.id);

      let alpha = 0.92;
      if (!matchesFilter || !inSelectedDomain) alpha = 0.1;
      if (activeFocusId && !isFocused) alpha = Math.min(alpha, 0.18);
      if (isFocused) alpha = 1;

      const baseR = 2.6 + Math.min(5.5, Math.log10((n.stars || 0) + 1) * 1.45);
      const r = n.id === activeFocusId ? baseR * 1.55 : baseR;

      ctx.globalAlpha = alpha;
      ctx.fillStyle = domColor;
      ctx.beginPath();
      ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
      ctx.fill();

      // Subtle outer halo for tools with ReadTheDocs or Paper
      if ((n.has_rtd || n.has_paper) && alpha > 0.35) {
        ctx.strokeStyle = n.has_rtd ? '#34d399' : '#c084fc';
        ctx.lineWidth = 1.1 / Math.sqrt(t.k);
        ctx.beginPath();
        ctx.arc(n.x, n.y, r + 1.8, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Labels when zoomed in or focused
      if (isFocused || (matchesFilter && (t.k > 1.75 || (t.k > 1.05 && n.stars > 250)))) {
        ctx.font = `${isFocused ? '600' : '500'} ${Math.max(8, 11 / Math.sqrt(t.k))}px Inter, sans-serif`;
        ctx.fillStyle = '#f8fafc';
        ctx.textAlign = 'left';
        ctx.fillText(n.label, n.x + r + 4, n.y + 3);
      }
    }

    // Draw Domain Hubs
    for (const n of positionedNodes) {
      if (n.kind !== 'domain') continue;
      const domColor = domainMap.get(n.domain)?.color || '#38bdf8';
      const isDomActive = !selectedDomain || selectedDomain === n.domain;

      ctx.globalAlpha = isDomActive ? 1 : 0.25;
      // Nebula glow
      const grad = ctx.createRadialGradient(n.x, n.y, 4, n.x, n.y, 34);
      grad.addColorStop(0, domColor + '88');
      grad.addColorStop(1, domColor + '00');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(n.x, n.y, 34, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#090e1d';
      ctx.strokeStyle = domColor;
      ctx.lineWidth = 2.2 / Math.sqrt(t.k);
      ctx.beginPath();
      ctx.arc(n.x, n.y, 13, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.font = '700 11.5px Inter, sans-serif';
      ctx.fillStyle = '#f1f5f9';
      ctx.textAlign = 'center';
      ctx.fillText(n.label, n.x, n.y - 19);
    }

    ctx.restore();
  };

  useEffect(() => {
    draw();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [positionedNodes, edges, matchingIds, hasActiveFilter, activeFocusId, selectedDomain, size, layout]);

  const findNodeAt = (clientX: number, clientY: number): GraphNode | null => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    const sx = clientX - rect.left;
    const sy = clientY - rect.top;
    const t = transformRef.current;
    const gx = (sx - t.x) / t.k;
    const gy = (sy - t.y) / t.k;

    const hitRadius = 12 / Math.sqrt(t.k);
    let best: GraphNode | null = null;
    let bestDist = Infinity;

    for (const n of positionedNodes) {
      const dx = n.x - gx;
      const dy = n.y - gy;
      const d = Math.hypot(dx, dy);
      const r = n.kind === 'domain' ? 18 : hitRadius;
      if (d <= r && d < bestDist) {
        best = n;
        bestDist = d;
      }
    }
    return best;
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    setMousePos({ x: e.clientX, y: e.clientY });
    const hit = findNodeAt(e.clientX, e.clientY);
    if ((hit?.id || null) !== (hoveredNode?.id || null)) {
      setHoveredNode(hit);
    }
  };

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const hit = findNodeAt(e.clientX, e.clientY);
    if (!hit) return;
    if (hit.kind === 'domain') {
      onSelectDomain(selectedDomain === hit.domain ? null : hit.domain);
    } else {
      const tool = toolsById.get(hit.id);
      if (tool) onSelectTool(tool);
    }
  };

  const hoveredTool = hoveredNode?.kind === 'tool' ? toolsById.get(hoveredNode.id) : null;

  return (
    <div ref={containerRef} className="canvas-host">
      <canvas
        ref={canvasRef}
        style={{ width: '100%', height: '100%', cursor: hoveredNode ? 'pointer' : 'grab', display: 'block' }}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setHoveredNode(null)}
        onClick={handleClick}
      />

      {/* Domain Legend HUD */}
      <div className="canvas-hud-top-left">
        <div className="hud-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
            <span style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', color: '#94a3b8' }}>
              Science Domains
            </span>
            {selectedDomain && (
              <button
                onClick={() => onSelectDomain(null)}
                style={{ background: 'none', border: 'none', color: '#38bdf8', fontSize: 11, cursor: 'pointer' }}
              >
                Reset
              </button>
            )}
          </div>
          {domains.map((d) => (
            <button
              key={d.id}
              className={`domain-legend-item ${selectedDomain === d.id ? 'active' : ''}`}
              onClick={() => onSelectDomain(selectedDomain === d.id ? null : d.id)}
            >
              <span style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: d.color, flexShrink: 0 }} />
                <span>{d.short_name}</span>
              </span>
            </button>
          ))}
        </div>

        <div className="hud-card" style={{ fontSize: 11, color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: 4 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ width: 8, height: 8, borderRadius: '50%', border: '1.5px solid #34d399' }} />
            <span>Green ring = ReadTheDocs</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ width: 8, height: 8, borderRadius: '50%', border: '1.5px solid #c084fc' }} />
            <span>Violet ring = Paper / arXiv / DOI</span>
          </div>
        </div>
      </div>

      {/* Bottom Controls */}
      <div className="canvas-controls">
        <button
          className="pill-btn active"
          onClick={() => setLayout(layout === 'constellation' ? 'layers' : 'constellation')}
          title="Toggle Constellation vs Stack Layers Graph Layout"
        >
          {layout === 'constellation' ? <Layers size={14} /> : <Sparkles size={14} />}
          {layout === 'constellation' ? 'Switch to Stack Grid' : 'Switch to Constellation'}
        </button>
        <button
          className="icon-btn"
          title="Zoom In"
          onClick={() => {
            if (canvasRef.current && zoomBehaviorRef.current) {
              select(canvasRef.current).call(zoomBehaviorRef.current.scaleBy, 1.4);
            }
          }}
        >
          <ZoomIn size={16} />
        </button>
        <button
          className="icon-btn"
          title="Zoom Out"
          onClick={() => {
            if (canvasRef.current && zoomBehaviorRef.current) {
              select(canvasRef.current).call(zoomBehaviorRef.current.scaleBy, 0.72);
            }
          }}
        >
          <ZoomOut size={16} />
        </button>
        <button className="icon-btn" title="Fit to Screen" onClick={fitView}>
          <Maximize2 size={15} />
        </button>
      </div>

      {/* Floating Hover Tooltip */}
      {hoveredNode && (
        <div
          className="hover-tooltip"
          style={{
            left: Math.min(window.innerWidth - 330, mousePos.x + 14),
            top: Math.min(window.innerHeight - 150, mousePos.y + 14),
          }}
        >
          {hoveredNode.kind === 'domain' ? (
            <div>
              <div style={{ fontWeight: 700, color: domainMap.get(hoveredNode.domain)?.color, marginBottom: 4 }}>
                {domainMap.get(hoveredNode.domain)?.name}
              </div>
              <div style={{ color: '#94a3b8', fontSize: 11.5 }}>
                {domainMap.get(hoveredNode.domain)?.description}
              </div>
            </div>
          ) : hoveredTool ? (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <strong style={{ fontSize: 13 }}>{hoveredTool.name}</strong>
                <span className="badge badge-layer">{hoveredTool.stack_layer}</span>
              </div>
              <div className="mono" style={{ fontSize: 10.5, color: '#64748b', marginBottom: 5 }}>
                {hoveredTool.full_name}
              </div>
              {(hoveredTool.description || hoveredTool.readme_summary) && (
                <div style={{ color: '#cbd5e1', lineHeight: 1.4, marginBottom: 6 }}>
                  {(hoveredTool.description || hoveredTool.readme_summary || '').slice(0, 140)}
                </div>
              )}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {hoveredTool.has_readthedocs && <span className="badge badge-rtd">ReadTheDocs</span>}
                {hoveredTool.articles.length > 0 && (
                  <span className="badge badge-paper">{hoveredTool.articles.length} Paper(s)</span>
                )}
                {hoveredTool.examples.length > 0 && <span className="badge badge-ex">Examples</span>}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
};
