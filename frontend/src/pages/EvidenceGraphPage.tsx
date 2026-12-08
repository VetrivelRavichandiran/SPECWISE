import React, { useState, useCallback, useMemo } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ReactFlow, Background, Controls, MiniMap, Node, Edge, useNodesState, useEdgesState, MarkerType } from 'reactflow';
import 'reactflow/dist/style.css';
import { GitGraph, FileText, AlertTriangle, Shield, Search, Filter, ChevronDown } from 'lucide-react';
import { analysisAPI } from '../services/api';
import { getSeverityColor, getFindingTypeColor, cn } from '../lib/utils';

const nodeColors: Record<string, { bg: string; border: string; text: string; icon: any }> = {
  document: { bg: 'bg-surface-100 dark:bg-midnight-700', border: 'border-graphite-300 dark:border-midnight-500', text: 'text-graphite-700 dark:text-graphite-300', icon: FileText },
  requirement: { bg: 'bg-brand-50 dark:bg-brand-900/30', border: 'border-brand-400 dark:border-brand-700', text: 'text-brand-700 dark:text-brand-300', icon: FileText },
  ambiguity: { bg: 'bg-warning-50 dark:bg-warning-900/30', border: 'border-warning-400 dark:border-warning-700', text: 'text-warning-700 dark:text-warning-300', icon: AlertTriangle },
  contradiction: { bg: 'bg-danger-50 dark:bg-danger-900/30', border: 'border-danger-400 dark:border-danger-700', text: 'text-danger-700 dark:text-danger-300', icon: AlertTriangle },
  missing: { bg: 'bg-cyan-50 dark:bg-cyan-900/30', border: 'border-cyan-400 dark:border-cyan-700', text: 'text-cyan-700 dark:text-cyan-300', icon: AlertTriangle },
  risk: { bg: 'bg-orange-50 dark:bg-orange-900/30', border: 'border-orange-400 dark:border-orange-700', text: 'text-orange-700 dark:text-orange-300', icon: Shield },
};

const nodeTypes: Record<string, React.FC<any>> = {};
Object.entries(nodeColors).forEach(([type, config]) => {
  nodeTypes[type] = ({ data, selected }: any) => {
    const Icon = config.icon;
    return (
      <div
        className={`${config.bg} ${config.border} border-2 rounded-xl p-3 min-w-[180px] max-w-[260px] shadow-soft transition-all ${
          selected ? 'ring-2 ring-brand-500 scale-105' : ''
        }`}
      >
        <div className="flex items-center gap-2 mb-1.5">
          <Icon className={`w-4 h-4 ${config.text}`} />
          <span className={`text-xs font-bold uppercase ${config.text}`}>{type}</span>
        </div>
        <p className="text-xs text-graphite-700 dark:text-graphite-300 line-clamp-3 leading-relaxed">
          {data.label}
        </p>
        {data.severity && (
          <span className={`inline-block mt-2 text-[10px] px-2 py-0.5 rounded-full ${getSeverityColor(data.severity)}`}>
            {data.severity}
          </span>
        )}
      </div>
    );
  };
});

export default function EvidenceGraphPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);

  const { data: graph, isLoading } = useQuery({
    queryKey: ['graph', projectId],
    queryFn: () => analysisAPI.getGraph(projectId),
  });

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>(
    (graph?.nodes || []).map((n: any, i: number) => ({
      id: n.id,
      type: n.type,
      position: { x: (i % 6) * 280 + 50, y: Math.floor(i / 6) * 180 + 50 },
      data: { ...n.data, label: n.label },
    }))
  );
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(
    (graph?.edges || []).map((e: any) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      type: 'smoothstep',
      markerEnd: { type: MarkerType.ArrowClosed },
      style: { strokeWidth: 1.5 },
    }))
  );

  const onNodeClick = useCallback((_: any, node: Node) => {
    setSelectedNode(node);
  }, []);

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Evidence Graph</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {nodes.length} nodes • {edges.length} relationships
          </p>
        </div>
      </div>

      <div className="flex-1 grid lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 bg-white dark:bg-midnight-800 rounded-xl border border-graphite-200 dark:border-midnight-700 overflow-hidden">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={onNodeClick}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            minZoom={0.3}
            maxZoom={2}
            defaultEdgeOptions={{ type: 'smoothstep' }}
          >
            <Background color="#94a3b8" gap={20} />
            <Controls />
            <MiniMap
              nodeColor={(n) => {
                const c = nodeColors[n.type || ''] || nodeColors.requirement;
                return c.bg.includes('brand') ? '#6366f1' :
                       c.bg.includes('warning') ? '#f59e0b' :
                       c.bg.includes('danger') ? '#ef4444' :
                       c.bg.includes('cyan') ? '#06b6d4' :
                       c.bg.includes('orange') ? '#f97316' :
                       '#94a3b8';
              }}
              maskColor="rgba(0,0,0,0.1)"
            />
          </ReactFlow>
        </div>

        {/* Selected node details */}
        <div className="lg:col-span-1">
          <div className="card sticky top-24">
            <h3 className="section-title mb-4">Node Details</h3>
            {selectedNode ? (
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  {React.createElement((nodeTypes[selectedNode.type as string] as any)?.toString().includes('Icon') ? FileText : FileText, {
                    className: `w-4 h-4 ${nodeColors[selectedNode.type as string]?.text || 'text-graphite-400'}`
                  })}
                  <span className="text-xs font-bold uppercase text-graphite-500">{selectedNode.type}</span>
                </div>
                <p className="text-sm text-graphite-700 dark:text-graphite-300">
                  {selectedNode.data.label}
                </p>
                {selectedNode.data.external_id && (
                  <p className="text-xs font-mono text-brand-600 dark:text-brand-400">
                    {selectedNode.data.external_id}
                  </p>
                )}
                {selectedNode.data.severity && (
                  <span className={cn('badge', getSeverityColor(selectedNode.data.severity))}>
                    {selectedNode.data.severity}
                  </span>
                )}
                {selectedNode.data.confidence !== undefined && (
                  <p className="text-xs text-graphite-500">
                    Confidence: {Math.round(selectedNode.data.confidence * 100)}%
                  </p>
                )}
                {selectedNode.data.statement && (
                  <p className="text-xs text-graphite-500 italic">
                    {selectedNode.data.statement}
                  </p>
                )}
              </div>
            ) : (
              <p className="text-sm text-graphite-400">
                Click a node to view its details and relationships
              </p>
            )}

            <div className="mt-6 pt-4 border-t border-graphite-200 dark:border-midnight-700">
              <p className="text-xs font-medium text-graphite-500 uppercase mb-3">Legend</p>
              <div className="space-y-2">
                {Object.entries(nodeColors).map(([type, config]) => {
                  const count = nodes.filter((n) => n.type === type).length;
                  if (count === 0) return null;
                  const Icon = config.icon;
                  return (
                    <div key={type} className="flex items-center gap-2">
                      <div className={`w-3 h-3 rounded ${config.bg} border ${config.border}`} />
                      <Icon className="w-3.5 h-3.5 text-graphite-400" />
                      <span className="text-xs text-graphite-600 dark:text-graphite-400 capitalize">{type}</span>
                      <span className="text-xs text-graphite-400 ml-auto">{count}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
