import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Search, Filter, CheckCircle2, ChevronDown, MessageSquareWarning, FileSearch } from 'lucide-react';
import { findingsAPI } from '../services/api';
import { getFindingTypeLabel, getFindingTypeColor, getSeverityColor, cn } from '../lib/utils';

export default function FindingsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [search, setSearch] = useState('');
  const [type, setType] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);
  const queryClient = useQueryClient();

  const { data: findings, isLoading } = useQuery({
    queryKey: ['findings', projectId, { search, type }],
    queryFn: () => findingsAPI.list(projectId, { search: search || undefined, finding_type: type || undefined }),
  });

  const { data: summary } = useQuery({
    queryKey: ['findings-summary', projectId],
    queryFn: () => findingsAPI.getSummary(projectId),
  });

  const resolveMutation = useMutation({
    mutationFn: (id: number) => findingsAPI.update(projectId, id, { resolved: true }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['findings', projectId] }),
  });

  const typeFilters = [
    { value: '', label: 'All Findings' },
    { value: 'ambiguity', label: 'Ambiguity' },
    { value: 'contradiction', label: 'Contradiction' },
    { value: 'missing', label: 'Missing' },
  ];

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Findings</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {summary?.total || 0} issues detected • {summary?.unresolved || 0} unresolved
          </p>
        </div>
      </div>

      {/* Summary cards */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
          <div className="card p-4">
            <p className="text-2xl font-bold text-graphite-900 dark:text-white">{summary.total}</p>
            <p className="text-xs text-graphite-500">Total Findings</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-warning-500">{summary.by_type?.ambiguity || 0}</p>
            <p className="text-xs text-graphite-500">Ambiguities</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-danger-500">{summary.by_type?.contradiction || 0}</p>
            <p className="text-xs text-graphite-500">Contradictions</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-brand-500">{summary.by_type?.missing || 0}</p>
            <p className="text-xs text-graphite-500">Missing</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search findings..."
            className="input pl-11"
          />
        </div>
        <div className="relative">
          <Filter className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
          <select
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="input pl-10 pr-10 appearance-none cursor-pointer"
          >
            {typeFilters.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
          <ChevronDown className="absolute right-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400 pointer-events-none" />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array(5).fill(0).map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-5 w-48 rounded bg-graphite-200 dark:bg-midnight-600 mb-2" />
              <div className="h-4 w-full rounded bg-graphite-200 dark:bg-midnight-600" />
            </div>
          ))}
        </div>
      ) : !findings || findings.length === 0 ? (
        <div className="card empty-state">
          <AlertTriangle className="empty-state-icon" />
          <p className="empty-state-title">No findings yet</p>
          <p className="empty-state-desc">Run analysis to detect ambiguities, contradictions, and missing requirements</p>
        </div>
      ) : (
        <div className="space-y-3">
          {findings.map((f: any) => (
            <div
              key={f.id}
              className={`card transition-all ${f.resolved ? 'opacity-60' : ''}`}
            >
              <div
                className="flex items-start gap-3 cursor-pointer"
                onClick={() => setExpanded(expanded === f.id ? null : f.id)}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2 flex-wrap">
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                      {f.external_id}
                    </span>
                    <span className={cn('badge', getFindingTypeColor(f.finding_type))}>
                      {getFindingTypeLabel(f.finding_type)}
                    </span>
                    <span className={cn('badge', getSeverityColor(f.severity))}>
                      {f.severity}
                    </span>
                    {f.resolved && <span className="badge-success">Resolved</span>}
                  </div>
                  <p className="text-sm font-medium text-graphite-900 dark:text-white mb-1">
                    {f.title}
                  </p>
                  <p className="text-sm text-graphite-600 dark:text-graphite-400">
                    {f.description}
                  </p>
                </div>
              </div>

              {expanded === f.id && (
                <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                  {f.suggested_clarification && (
                    <div className="bg-success-50 dark:bg-success-900/20 rounded-lg p-3">
                      <p className="text-xs font-medium text-success-700 dark:text-success-400 mb-1">Suggested Clarification</p>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.suggested_clarification}</p>
                    </div>
                  )}
                  {f.potential_consequences && (
                    <div className="bg-warning-50 dark:bg-warning-900/20 rounded-lg p-3">
                      <p className="text-xs font-medium text-warning-700 dark:text-warning-400 mb-1">Potential Consequences</p>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.potential_consequences}</p>
                    </div>
                  )}
                  {f.recommended_resolution && (
                    <div className="bg-brand-50 dark:bg-brand-900/20 rounded-lg p-3">
                      <p className="text-xs font-medium text-brand-700 dark:text-brand-400 mb-1">Recommended Resolution</p>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.recommended_resolution}</p>
                    </div>
                  )}
                  {!f.resolved && (
                    <button
                      onClick={() => resolveMutation.mutate(f.id)}
                      className="btn-secondary btn-sm gap-2"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Mark as Resolved
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
