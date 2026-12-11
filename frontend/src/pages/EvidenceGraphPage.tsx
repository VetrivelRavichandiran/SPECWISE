import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ReactFlow, Background, Controls, MiniMap, Node, Edge, useNodesState,
  useEdgesState, MarkerType, NodeProps, Handle, Position,
} from 'reactflow';
import 'reactflow/dist/style.css';
import {
  GitGraph, FileText, AlertTriangle, Shield, Search, X, Link2, ExternalLink,
} from 'lucide-react';
import { analysisAPI } from '../services/api';
import { getSeverityColor, getRelationshipLabel, cn } from '../lib/utils';

const NODE_STYLES: Record<string, { bg: string; border: string; text: string; icon: any }> = {
  document: { bg: 'bg-surface-100 dark:bg-midnight-700', border: 'border-graphite-300 dark:border-midnight-500', text: 'text-graphite-700 dark:text-graphite-300', icon: FileText },
  requirement: { bg: 'bg-brand-50 dark:bg-brand-900/30', border: 'border-brand-400 dark:border-brand-700', text: 'text-brand-700 dark:text-brand-300', icon: FileText },
  ambiguity: { bg: 'bg-warning-50 dark:bg-warning-900/30', border: 'border-warning-400 dark:border-warning-700', text: 'text-warning-700 dark:text-warning-300', icon: AlertTriangle },
  contradiction: { bg: 'bg-danger-50 dark:bg-danger-900/30', border: 'border-danger-400 dark:border-danger-700', text: 'text-danger-700 dark:text-danger-300', icon: AlertTriangle },
  missing: { bg: 'bg-cyan-50 dark:bg-cyan-900/30', border: 'border-cyan-400 dark:border-cyan-700', text: 'text-cyan-700 dark:text-cyan-300', icon: AlertTriangle },
  risk: { bg: 'bg-orange-50 dark:bg-orange-900/30', border: 'border-orange-400 dark:border-orange-700', text: 'text-orange-700 dark:text-orange-300', icon: Shield },
};

function GraphNodeComponent({ data, selected }: NodeProps) {
  const type = data.nodeType as string;
  const config = NODE_STYLES[type] || NODE_STYLES.requirement;
  const Icon = config.icon;
  return (
    <div
      className={cn(
        config.bg, config.border, 'border-2 rounded-xl p-3 min-w-[170px] max-w-[250px] shadow-soft transition-all',
        selected && 'ring-2 ring-brand-500',
        data.dimmed && 'opacity-30',
        data.highlighted && !selected && 'ring-1 ring-brand-400',
      )}
    >
      <Handle type="target" position={Position.Left}
        style={{ opacity: 0, width: 6, height: 6 }} />
      <Handle type="source" position={Position.Right}
        style={{ opacity: 0, width: 6, height: 6 }} />
      <div className="flex items-center gap-2 mb-1">
        <Icon className={cn('w-4 h-4', config.text)} />
        <span className={cn('text-[10px] font-bold uppercase', config.text)}>{type}</span>
        {data.quality_score !== undefined && (
          <span className="ml-auto text-[10px] text-graphite-500">{data.quality_score}</span>
        )}
      </div>
      <p className="text-xs text-graphite-700 dark:text-graphite-300 line-clamp-3 leading-snug">
        {data.label}
      </p>
      {data.severity && (
        <span className={cn('inline-block mt-1.5 text-[10px] px-2 py-0.5 rounded-full', getSeverityColor(data.severity))}>
          {data.severity}
        </span>
      )}
      {data.page !== undefined && data.page !== null && (
        <span className="ml-1 text-[10px] text-graphite-500">p.{data.page}</span>
      )}
    </div>
  );
}

const nodeTypes = { graphNode: GraphNodeComponent };

export default function EvidenceGraphPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [hiddenTypes, setHiddenTypes] = useState<Set<string>>(new Set());
  const [selectedNode, setSelectedNode] = useState<any | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<any | null>(null);

  const { data: graph, isLoading } = useQuery({
    queryKey: ['graph', projectId],
    queryFn: () => analysisAPI.getGraph(projectId),
  });

  const counts = useMemo(() => {
    const result: Record<string, number> = {};
    (graph?.nodes || []).forEach((n: any) => {
      result[n.type] = (result[n.type] || 0) + 1;
    });
    return result;
  }, [graph]);

  const visibleNodes = useMemo(() => {
    return (graph?.nodes || []).filter((n: any) => {
      if (hiddenTypes.has(n.type)) return false;
      if (severity && (n.type === 'risk' || ['ambiguity', 'contradiction', 'missing'].includes(n.type))) {
        if (n.data?.severity !== severity) return false;
      }
      return true;
    });
  }, [graph, hiddenTypes, severity]);

  const visibleIds = useMemo(() => new Set(visibleNodes.map((n: any) => n.id)), [visibleNodes]);

  const connected = useMemo(() => {
    const set = new Set<string>();
    if (!selectedNode) return set;
    (graph?.edges || []).forEach((e: any) => {
      if (e.source === selectedNode.id) set.add(e.target);
      if (e.target === selectedNode.id) set.add(e.source);
    });
    return set;
  }, [graph, selectedNode]);

  const searchMatches = useMemo(() => {
    if (!search.trim()) return new Set<string>();
    const q = search.toLowerCase();
    return new Set<string>(
      visibleNodes.filter((n: any) =>
        (n.label || '').toLowerCase().includes(q) ||
        (n.data?.statement || '').toLowerCase().includes(q) ||
        (n.data?.external_id || '').toLowerCase().includes(q)
      ).map((n: any) => n.id)
    );
  }, [visibleNodes, search]);

  const positionedNodes = useMemo(() => {
    const groups: Record<string, any[]> = { document: [], requirement: [], other: [] };
    visibleNodes.forEach((n: any) => {
      if (n.type === 'document') groups.document.push(n);
      else if (n.type === 'requirement') groups.requirement.push(n);
      else groups.other.push(n);
    });
    const nodes: Node[] = [];
    groups.document.forEach((n, i) => nodes.push({
      id: n.id,
      type: 'graphNode',
      position: { x: 30, y: 50 + i * 140 },
      data: {
        ...n.data, label: n.label, nodeType: n.type,
        dimmed: (selectedNode && n.id !== selectedNode.id && !connected.has(n.id)) ||
          (searchMatches.size > 0 && !searchMatches.has(n.id)),
        highlighted: connected.has(n.id) || searchMatches.has(n.id),
      },
    }));
    groups.requirement.forEach((n, i) => nodes.push({
      id: n.id,
      type: 'graphNode',
      position: { x: 340, y: 50 + i * 125 },
      data: {
        ...n.data, label: n.label, nodeType: n.type,
        dimmed: (selectedNode && n.id !== selectedNode.id && !connected.has(n.id)) ||
          (searchMatches.size > 0 && !searchMatches.has(n.id)),
        highlighted: connected.has(n.id) || searchMatches.has(n.id),
      },
    }));
    groups.other.forEach((n, i) => nodes.push({
      id: n.id,
      type: 'graphNode',
      position: { x: 700 + (i % 2) * 270, y: 50 + Math.floor(i / 2) * 135 },
      data: {
        ...n.data, label: n.label, nodeType: n.type,
        dimmed: (selectedNode && n.id !== selectedNode.id && !connected.has(n.id)) ||
          (searchMatches.size > 0 && !searchMatches.has(n.id)),
        highlighted: connected.has(n.id) || searchMatches.has(n.id),
      },
    }));
    return nodes;
  }, [visibleNodes, selectedNode, connected, searchMatches]);

  const positionedEdges = useMemo(() => {
    return (graph?.edges || [])
      .filter((e: any) => visibleIds.has(e.source) && visibleIds.has(e.target))
      .map((e: any) => {
        const active = selectedNode && (e.source === selectedNode.id || e.target === selectedNode.id);
        return {
          id: e.id,
          source: e.source,
          target: e.target,
          type: 'smoothstep',
          label: e.label || getRelationshipLabel(e.type),
          labelStyle: { fontSize: 9, fill: '#94a3b8' },
          labelBgStyle: { fill: 'transparent' },
          markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16 },
          style: {
            strokeWidth: active ? 2.5 : 1.3,
            stroke: active ? '#6366f1' :
              e.type === 'conflicts_with' ? '#ef4444' :
              e.type === 'duplicates' ? '#f59e0b' :
              e.type === 'depends_on' ? '#06b6d4' : '#94a3b8',
            opacity: selectedNode && !active ? 0.2 : 0.95,
          },
          data: e,
        };
      });
  }, [graph, visibleIds, selectedNode]);

  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  useEffect(() => { setNodes(positionedNodes); }, [positionedNodes, setNodes]);
  useEffect(() => { setEdges(positionedEdges); }, [positionedEdges, setEdges]);

  const onNodeClick = useCallback((_: any, node: Node) => {
    setSelectedEdge(null);
    const full = (graph?.nodes || []).find((n: any) => n.id === node.id);
    setSelectedNode(full || null);
  }, [graph]);

  const onEdgeClick = useCallback((_: any, edge: Edge) => {
    setSelectedNode(null);
    setSelectedEdge(edge.data || null);
  }, []);

  const selectedRelationships = useMemo(() => {
    if (!selectedNode) return [];
    return (graph?.edges || []).filter(
      (e: any) => e.source === selectedNode.id || e.target === selectedNode.id);
  }, [graph, selectedNode]);

  const labelsFor = (nodeId: string) =>
    (graph?.nodes || []).find((n: any) => n.id === nodeId)?.label || nodeId;

  const toggleType = (type: string) => {
    setHiddenTypes((prev) => {
      const next = new Set(prev);
      if (next.has(type)) next.delete(type);
      else next.add(type);
      return next;
    });
  };

  if (isLoading) {
    return <div className="card animate-pulse h-[60vh]" />;
  }

  if (!graph?.nodes?.length) {
    return (
      <div className="card empty-state">
        <GitGraph className="empty-state-icon" />
        <p className="empty-state-title">No graph data yet</p>
        <p className="empty-state-desc">
          Upload documents and run the analysis. The graph is built from stored documents,
          requirements, findings, risks and relationships.
        </p>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Evidence Graph</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {visibleNodes.length} of {graph.nodes.length} nodes · {edges.length} visible relationships
          </p>
        </div>
        <div className="flex flex-wrap gap-2 items-center">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
            <input value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder="Find a node..." className="input input-sm pl-9 w-52" />
          </div>
          <select value={severity} onChange={(e) => setSeverity(e.target.value)}
            className="input input-sm w-40">
            <option value="">All severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 mb-3">
        {Object.entries(counts).map(([type, count]) => {
          const config = NODE_STYLES[type] || NODE_STYLES.requirement;
          const Icon = config.icon;
          const hidden = hiddenTypes.has(type);
          return (
            <button key={type} onClick={() => toggleType(type)}
              className={cn(
                'flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs transition-all',
                hidden ? 'opacity-40 border-graphite-300 dark:border-midnight-600' :
                  cn(config.bg, config.border),
              )}>
              <Icon className={cn('w-3 h-3', config.text)} />
              <span className="capitalize">{type}</span>
              <span className="text-graphite-500">{count}</span>
            </button>
          );
        })}
        {(hiddenTypes.size > 0 || severity || search) && (
          <button onClick={() => { setHiddenTypes(new Set()); setSeverity(''); setSearch(''); }}
            className="flex items-center gap-1 px-2.5 py-1 rounded-full border border-graphite-300 dark:border-midnight-600 text-xs">
            <X className="w-3 h-3" /> Clear filters
          </button>
        )}
      </div>

      <div className="flex-1 grid lg:grid-cols-4 gap-4 min-h-0">
        <div className="lg:col-span-3 bg-white dark:bg-midnight-800 rounded-xl border border-graphite-200 dark:border-midnight-700 overflow-hidden min-h-[400px]">
          <ReactFlow
            key={`graph-${visibleNodes.length}-${hiddenTypes.size}-${severity}`}
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={onNodeClick}
            onEdgeClick={onEdgeClick}
            onPaneClick={() => { setSelectedNode(null); setSelectedEdge(null); }}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            minZoom={0.2}
            maxZoom={2}
            onlyRenderVisibleElements
            defaultEdgeOptions={{ type: 'smoothstep' }}
          >
            <Background color="#64748b" gap={20} />
            <Controls />
            <MiniMap
              style={{ background: '#0f172a' }}
              nodeColor={(n) => {
                const type = (n.data as any)?.nodeType || 'requirement';
                if (type === 'requirement') return '#6366f1';
                if (type === 'document') return '#94a3b8';
                if (type === 'contradiction') return '#ef4444';
                if (type === 'ambiguity') return '#f59e0b';
                if (type === 'missing') return '#06b6d4';
                if (type === 'risk') return '#f97316';
                return '#94a3b8';
              }}
              maskColor="rgba(15,23,42,0.08)"
            />
          </ReactFlow>
        </div>

        <div className="lg:col-span-1 overflow-y-auto">
          <div className="card">
            <h3 className="section-title mb-4">Inspector</h3>
            {selectedNode ? (
              <div className="space-y-3">
                <div>
                  <p className="text-[10px] font-bold uppercase text-graphite-500">{selectedNode.type}</p>
                  <p className="text-sm text-graphite-700 dark:text-graphite-300 mt-1">{selectedNode.label}</p>
                </div>
                {selectedNode.data?.external_id && (
                  <p className="text-xs font-mono text-brand-600 dark:text-brand-400">
                    {selectedNode.data.external_id}
                  </p>
                )}
                <div className="flex flex-wrap gap-2">
                  {selectedNode.data?.severity && (
                    <span className={cn('badge', getSeverityColor(selectedNode.data.severity))}>
                      {selectedNode.data.severity}
                    </span>
                  )}
                  {selectedNode.data?.status && (
                    <span className="badge-neutral">{selectedNode.data.status}</span>
                  )}
                  {selectedNode.data?.category && (
                    <span className="badge-neutral">{selectedNode.data.category}</span>
                  )}
                </div>
                {selectedNode.data?.quality_score !== undefined && (
                  <p className="text-xs text-graphite-500">
                    Quality score: <span className="font-semibold text-graphite-700 dark:text-graphite-300">
                      {selectedNode.data.quality_score}/100
                    </span>
                  </p>
                )}
                {selectedNode.data?.statement && (
                  <p className="text-xs text-graphite-600 dark:text-graphite-400 italic">
                    {selectedNode.data.statement}
                  </p>
                )}
                {selectedNode.data?.evidence && (
                  <div className="p-2.5 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                    <p className="text-[10px] uppercase text-graphite-500 mb-1">Evidence</p>
                    <p className="text-xs italic text-graphite-600 dark:text-graphite-400">
                      "{selectedNode.data.evidence}"
                    </p>
                  </div>
                )}
                {(selectedNode.data?.source_document || selectedNode.data?.page) && (
                  <p className="text-xs text-graphite-500">
                    {selectedNode.data.source_document || 'Document unavailable'} ·{' '}
                    {selectedNode.data.page ? `Page ${selectedNode.data.page}` : 'Page unavailable'}
                  </p>
                )}

                <div>
                  <p className="text-[10px] font-bold uppercase text-graphite-500 mb-1">
                    Relationships ({selectedRelationships.length})
                  </p>
                  <div className="space-y-1">
                    {selectedRelationships.slice(0, 12).map((rel: any) => (
                      <p key={rel.id} className="text-xs text-graphite-600 dark:text-graphite-400">
                        <Link2 className="w-3 h-3 inline mr-1" />
                        {getRelationshipLabel(rel.type)}: {labelsFor(rel.source === selectedNode.id ? rel.target : rel.source)}
                      </p>
                    ))}
                    {selectedRelationships.length === 0 && (
                      <p className="text-xs text-graphite-500">No stored relationships.</p>
                    )}
                  </div>
                </div>

                {selectedNode.type === 'requirement' && (
                  <Link to={`/projects/${projectId}/requirements`} className="btn-secondary btn-sm gap-1 w-full">
                    <ExternalLink className="w-3.5 h-3.5" /> Open requirements
                  </Link>
                )}
                {['ambiguity', 'contradiction', 'missing'].includes(selectedNode.type) && (
                  <Link to={`/projects/${projectId}/findings`} className="btn-secondary btn-sm gap-1 w-full">
                    <ExternalLink className="w-3.5 h-3.5" /> Open findings
                  </Link>
                )}
                {selectedNode.type === 'risk' && (
                  <Link to={`/projects/${projectId}/risks`} className="btn-secondary btn-sm gap-1 w-full">
                    <ExternalLink className="w-3.5 h-3.5" /> Open risks
                  </Link>
                )}
              </div>
            ) : selectedEdge ? (
              <div className="space-y-3">
                <p className="text-[10px] font-bold uppercase text-graphite-500">Relationship</p>
                <p className="text-sm font-medium text-graphite-900 dark:text-white">
                  {getRelationshipLabel(selectedEdge.type)}
                </p>
                <p className="text-xs text-graphite-600 dark:text-graphite-400">
                  {labelsFor(selectedEdge.source)} → {labelsFor(selectedEdge.target)}
                </p>
                {selectedEdge.confidence !== undefined && (
                  <p className="text-xs text-graphite-500">
                    Confidence: {Math.round(selectedEdge.confidence * 100)}%
                  </p>
                )}
                {selectedEdge.evidence?.explanation && (
                  <p className="text-xs text-graphite-600 dark:text-graphite-400">
                    {selectedEdge.evidence.explanation}
                  </p>
                )}
                {selectedEdge.evidence?.status && (
                  <span className="badge-neutral">{selectedEdge.evidence.status}</span>
                )}
                <Link to={`/projects/${projectId}/conflicts`} className="btn-secondary btn-sm gap-1 w-full">
                  <ExternalLink className="w-3.5 h-3.5" /> Review relationships
                </Link>
              </div>
            ) : (
              <p className="text-sm text-graphite-400">
                Click a node or relationship to inspect it. Scroll to zoom, drag to pan.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
