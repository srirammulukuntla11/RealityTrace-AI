import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { GitBranch, Info, Maximize2, Minimize2 } from 'lucide-react'
import { EmptyState, StatusBadge } from './StateViews'
import type { GraphEdgePayload, GraphNodePayload, GraphResponse } from '../types/investigation'

interface GraphTabPanelProps {
  investigationId: string
  graph: GraphResponse | null
}

const NODE_COLORS: Record<string, { bg: string; border: string; text: string; badge: string }> = {
  evidence: {
    bg: '#f0f9ff',
    border: '#7dd3fc',
    text: '#0c4a6e',
    badge: '#0284c7',
  },
  event: {
    bg: '#f5f3ff',
    border: '#c4b5fd',
    text: '#4c1d95',
    badge: '#7c3aed',
  },
  entity: {
    bg: '#ecfdf5',
    border: '#6ee7b7',
    text: '#064e3b',
    badge: '#059669',
  },
  location: {
    bg: '#fffbeb',
    border: '#fcd34d',
    text: '#78350f',
    badge: '#d97706',
  },
}

export function GraphTabPanel({ investigationId, graph }: GraphTabPanelProps) {
  const [selectedNode, setSelectedNode] = useState<GraphNodePayload | null>(null)
  const [selectedEdge, setSelectedEdge] = useState<GraphEdgePayload | null>(null)
  const [fullscreen, setFullscreen] = useState(false)
  const [visibleTypes, setVisibleTypes] = useState<Record<string, boolean>>({
    evidence: true,
    event: true,
    entity: true,
    location: true,
  })

  const { flowNodes, flowEdges } = useMemo(() => {
    if (!graph) return { flowNodes: [] as Node[], flowEdges: [] as Edge[] }

    const activeIds = new Set(
      graph.nodes.filter((n) => visibleTypes[n.node_type] ?? true).map((n) => n.id),
    )

    const fNodes: Node[] = graph.nodes
      .filter((n) => activeIds.has(n.id))
      .map((n) => {
        const styleCfg = NODE_COLORS[n.node_type] ?? NODE_COLORS.entity
        return {
          id: n.id,
          position: n.position,
          data: {
            label: (
              <div className="text-left space-y-1">
                <div
                  className="text-[9px] uppercase tracking-wider font-bold"
                  style={{ color: styleCfg.badge }}
                >
                  {n.node_type}
                </div>
                <div className="text-[11px] font-medium leading-snug break-words">{n.label}</div>
              </div>
            ),
          },
          style: {
            background: styleCfg.bg,
            color: styleCfg.text,
            border: `1.5px solid ${styleCfg.border}`,
            borderRadius: '10px',
            padding: '8px 10px',
            width: 220,
            fontSize: '11px',
            boxShadow: '0 2px 6px rgba(15, 23, 42, 0.06)',
          },
        }
      })

    const fEdges: Edge[] = graph.edges
      .filter((e) => activeIds.has(e.source) && activeIds.has(e.target))
      .map((e) => {
        const isConflict = e.edge_type === 'contradiction'
        const isCorrelation = e.edge_type === 'correlation'
        return {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.label,
          animated: isConflict || isCorrelation,
          style: {
            stroke: isConflict ? '#e11d48' : isCorrelation ? '#2563eb' : '#94a3b8',
            strokeWidth: isConflict || isCorrelation ? 2 : 1.25,
          },
          labelStyle: { fill: '#475569', fontSize: 9, fontWeight: 500 },
          labelBgStyle: { fill: '#ffffff', fillOpacity: 0.92 },
        }
      })

    return { flowNodes: fNodes, flowEdges: fEdges }
  }, [graph, visibleTypes])

  if (!graph || graph.node_count === 0) {
    return (
      <EmptyState
        title="Relationship graph not generated"
        description="Upload evidence and click Run Analysis to generate the NetworkX evidence, event, entity, and location graph."
        icon={<GitBranch className="w-5 h-5" />}
      />
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {(['evidence', 'event', 'entity', 'location'] as const).map((ntype) => {
            const active = visibleTypes[ntype]
            const colors = NODE_COLORS[ntype]
            return (
              <button
                key={ntype}
                type="button"
                onClick={() => setVisibleTypes((prev) => ({ ...prev, [ntype]: !prev[ntype] }))}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border capitalize cursor-pointer transition-opacity ${
                  active ? 'opacity-100' : 'opacity-45'
                }`}
                style={{
                  backgroundColor: colors.bg,
                  borderColor: colors.border,
                  color: colors.text,
                }}
              >
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: colors.badge }} />
                {ntype}
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-500 font-mono">
            {flowNodes.length} nodes · {flowEdges.length} edges
          </span>
          <button
            type="button"
            onClick={() => setFullscreen((prev) => !prev)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 cursor-pointer shadow-xs"
          >
            {fullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
            {fullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
          </button>
        </div>
      </div>

      <div
        className={
          fullscreen
            ? 'fixed inset-4 z-50 rounded-2xl border border-slate-300 bg-[#f8fafc] p-4 shadow-2xl grid grid-cols-1 lg:grid-cols-4 gap-4'
            : 'grid grid-cols-1 lg:grid-cols-4 gap-4'
        }
      >
        <div
          className={`lg:col-span-3 rounded-xl border border-slate-200 bg-[#f8fafc] overflow-hidden shadow-xs ${
            fullscreen ? 'h-full min-h-[420px]' : 'h-[540px]'
          }`}
        >
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            fitView
            onNodeClick={(_, node) => {
              const found = graph.nodes.find((n) => n.id === node.id) ?? null
              setSelectedNode(found)
              setSelectedEdge(null)
            }}
            onEdgeClick={(_, edge) => {
              const found = graph.edges.find((e) => e.id === edge.id) ?? null
              setSelectedEdge(found)
              setSelectedNode(null)
            }}
          >
            <Background color="#cbd5e1" gap={20} />
            <Controls />
            <MiniMap
              nodeColor={(node) => {
                const raw = graph.nodes.find((n) => n.id === node.id)
                return NODE_COLORS[raw?.node_type ?? 'entity']?.badge ?? '#64748b'
              }}
              style={{ backgroundColor: '#ffffff', border: '1px solid #e2e8f0' }}
            />
          </ReactFlow>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3 overflow-y-auto max-h-[540px] shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
            <Info className="w-3.5 h-3.5 text-blue-600" />
            Graph Inspector
          </h3>

          {!selectedNode && !selectedEdge && (
            <p className="text-xs text-slate-500 leading-relaxed">
              Click any node or edge in the relationship graph to inspect its extracted details, confidence, and source evidence references.
            </p>
          )}

          {selectedNode && (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <StatusBadge status={selectedNode.node_type} />
                <span className="font-mono text-[10px] text-slate-400">
                  {selectedNode.id.slice(0, 16)}
                </span>
              </div>
              <p className="text-sm font-semibold text-slate-900 break-words">{selectedNode.label}</p>

              {selectedNode.node_type === 'evidence' &&
                typeof selectedNode.data.record_id === 'string' && (
                  <Link
                    to={`/investigations/${investigationId}/evidence/${selectedNode.data.record_id}`}
                    className="inline-block text-xs font-semibold text-blue-600 hover:text-blue-700"
                  >
                    Open Evidence Viewer →
                  </Link>
                )}

              <div className="space-y-2 pt-2 border-t border-slate-100">
                {Object.entries(selectedNode.data).map(([key, val]) => {
                  if (val === null || val === undefined || val === '') return null
                  return (
                    <div key={key}>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                        {key.replace(/_/g, ' ')}
                      </p>
                      <p className="text-slate-700 break-words">
                        {Array.isArray(val) ? (val.length ? val.join(', ') : '—') : String(val)}
                      </p>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {selectedEdge && (
            <div className="space-y-3 text-xs">
              <StatusBadge status={selectedEdge.edge_type} />
              <p className="text-sm font-semibold text-slate-900 capitalize">{selectedEdge.label}</p>
              <p className="text-slate-600 leading-relaxed">
                {selectedEdge.explanation || 'Direct structural link between connected records.'}
              </p>
              {selectedEdge.confidence !== null && (
                <p className="font-mono text-slate-500">
                  Confidence: {Math.round(selectedEdge.confidence * 100)}%
                </p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
