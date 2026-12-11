import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Network, Search, ArrowRight, Check, X, AlertTriangle,
  GitBranch, Copy, Loader2, ChevronDown, ChevronUp,
} from 'lucide-react';
import { relationshipsAPI, requirementsAPI } from '../services/api';
import { getRelationshipLabel, getStatusColor, getStatusLabel, cn } from '../lib/utils';

export default function ConflictsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const [type, setType] = useState('');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);
  const [impactReq, setImpactReq] = useState<number | null>(null);

  const { data: relationships, isLoading } = useQuery({
    queryKey: ['relationships', projectId, { type, status }],
    queryFn: () => relationshipsAPI.list(projectId, {
      rel_type: type || undefined,
      status: status || undefined,
    }),
  });

  const { data: summary } = useQuery({
    queryKey: ['relationship-summary', projectId],
    queryFn: () => relationshipsAPI.summary(projectId),
  });

  const { data: impact, isFetching: impactLoading } = useQuery({
    queryKey: ['impact', projectId, impactReq],
    queryFn: () => requirementsAPI.impact(projectId, impactReq!),
    enabled: !!impactReq,
  });

  const reviewMutation = useMutation({
    mutationFn: ({ relId, nextStatus }: { relId: number; nextStatus: string }) =>
      relationshipsAPI.update(projectId, relId, { status: nextStatus }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['relationships', projectId] });
      queryClient.invalidateQueries({ queryKey: ['relationship-summary', projectId] });
      queryClient.invalidateQueries({ queryKey: ['graph', projectId] });
    },
  });

  const filtered = (relationships || []).filter((rel: any) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      (rel.source_statement || '').toLowerCase().includes(q) ||
      (rel.target_statement || '').toLowerCase().includes(q) ||
      (rel.explanation || '').toLowerCase().includes(q) ||
      (rel.source_external_id || '').toLowerCase().includes(q) ||
      (rel.target_external_id || '').toLowerCase().includes(q)
    );
  });

  const typeOptions = [
    { value: '', label: 'All relationship types' },
    { value: 'conflicts_with', label: 'Conflicts' },
    { value: 'duplicates', label: 'Duplicates' },
    { value: 'depends_on', label: 'Dependencies' },
    { value: 'refines', label: 'Refinements' },
    { value: 'implements', label: 'Implements' },
    { value: 'impacts', label: 'Impacts' },
  ];

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">
          Conflict & Impact Analysis
        </h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          Automatically detected relationships between requirements. Review, accept or reject each finding.
        </p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
          <div className="card p-4">
            <p className="text-2xl font-bold text-graphite-900 dark:text-white">{summary.total}</p>
            <p className="text-xs text-graphite-500">Relationships</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-danger-500">{summary.conflicts}</p>
            <p className="text-xs text-graphite-500">Conflicts</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-warning-500">{summary.duplicates}</p>
            <p className="text-xs text-graphite-500">Duplicates</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-brand-500">{summary.dependencies}</p>
            <p className="text-xs text-graphite-500">Dependencies</p>
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search requirements or explanation..."
            className="input pl-11"
          />
        </div>
        <div className="relative">
          <Network className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
          <select value={type} onChange={(e) => setType(e.target.value)} className="input pl-10 pr-9 appearance-none">
            {typeOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400 pointer-events-none" />
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="input sm:w-44">
          <option value="">All statuses</option>
          <option value="detected">Detected</option>
          <option value="accepted">Accepted</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>

      {isLoading ? (
        <div className="card text-center py-12 text-graphite-400">Loading relationships...</div>
      ) : filtered.length === 0 ? (
        <div className="card empty-state">
          <Network className="empty-state-icon" />
          <p className="empty-state-title">No relationships found</p>
          <p className="empty-state-desc">
            Run the analysis to detect conflicts, duplicates and dependencies between requirements.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((rel: any) => (
            <div key={rel.id} className="card">
              <div
                className="flex items-start gap-3 cursor-pointer"
                onClick={() => setExpanded(expanded === rel.id ? null : rel.id)}
              >
                <div className={cn(
                  'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0',
                  rel.rel_type === 'conflicts_with' ? 'bg-danger-500/10 text-danger-500' :
                  rel.rel_type === 'duplicates' ? 'bg-warning-500/10 text-warning-500' :
                  'bg-brand-500/10 text-brand-500'
                )}>
                  {rel.rel_type === 'duplicates' ? <Copy className="w-4 h-4" /> :
                   rel.rel_type === 'depends_on' ? <GitBranch className="w-4 h-4" /> :
                   <AlertTriangle className="w-4 h-4" />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap mb-1">
                    <span className={cn('badge', getStatusColor(rel.status))}>
                      {getStatusLabel(rel.status)}
                    </span>
                    <span className="badge-neutral">{getRelationshipLabel(rel.rel_type)}</span>
                    <span className="text-xs text-graphite-500">
                      Confidence {Math.round((rel.confidence || 0) * 100)}%
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-sm flex-wrap">
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400">
                      {rel.source_external_id}
                    </span>
                    <ArrowRight className="w-3 h-3 text-graphite-400" />
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400">
                      {rel.target_external_id}
                    </span>
                  </div>
                  <p className="text-sm text-graphite-600 dark:text-graphite-400 mt-1">
                    {rel.explanation}
                  </p>
                </div>
                {expanded === rel.id ? <ChevronUp className="w-4 h-4 text-graphite-400" /> :
                  <ChevronDown className="w-4 h-4 text-graphite-400" />}
              </div>

              {expanded === rel.id && (
                <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                  <div className="grid md:grid-cols-2 gap-3">
                    <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                      <p className="text-xs font-medium text-graphite-500 mb-1">{rel.source_external_id}</p>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{rel.source_statement}</p>
                      {rel.evidence?.source?.quote && (
                        <p className="text-xs italic text-graphite-500 mt-2">
                          "{rel.evidence.source.quote}"
                          {rel.evidence.source.page ? ` (page ${rel.evidence.source.page})` : ' (page unavailable)'}
                        </p>
                      )}
                    </div>
                    <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                      <p className="text-xs font-medium text-graphite-500 mb-1">{rel.target_external_id}</p>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{rel.target_statement}</p>
                      {rel.evidence?.target?.quote && (
                        <p className="text-xs italic text-graphite-500 mt-2">
                          "{rel.evidence.target.quote}"
                          {rel.evidence.target.page ? ` (page ${rel.evidence.target.page})` : ' (page unavailable)'}
                        </p>
                      )}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => reviewMutation.mutate({ relId: rel.id, nextStatus: 'accepted' })}
                      disabled={reviewMutation.isPending || rel.status === 'accepted'}
                      className="btn-secondary btn-sm gap-1"
                    >
                      <Check className="w-3.5 h-3.5" /> Accept
                    </button>
                    <button
                      onClick={() => reviewMutation.mutate({ relId: rel.id, nextStatus: 'rejected' })}
                      disabled={reviewMutation.isPending || rel.status === 'rejected'}
                      className="btn-ghost btn-sm gap-1"
                    >
                      <X className="w-3.5 h-3.5" /> Reject
                    </button>
                    <button
                      onClick={() => setImpactReq(rel.source_id)}
                      className="btn-secondary btn-sm gap-1"
                    >
                      <GitBranch className="w-3.5 h-3.5" /> Analyze impact
                    </button>
                    <Link to={`/projects/${projectId}/requirements`} className="btn-ghost btn-sm">
                      Open requirements
                    </Link>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {impactReq && (
        <div className="card mt-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="section-title mb-0">
              Impact Analysis {impact?.requirement ? `— ${impact.requirement.external_id}` : ''}
            </h3>
            <button onClick={() => setImpactReq(null)} className="btn-ghost btn-sm">
              <X className="w-4 h-4" />
            </button>
          </div>
          {impactLoading ? (
            <div className="flex items-center gap-2 text-graphite-500">
              <Loader2 className="w-4 h-4 animate-spin" /> Calculating impact...
            </div>
          ) : impact ? (
            <div className="space-y-4">
              <p className="text-sm text-graphite-600 dark:text-graphite-400">
                {impact.affected_count} requirement(s) are connected downstream. Documents to review:&nbsp;
                {impact.documents_to_review?.length ? impact.documents_to_review.join(', ') : 'none identified'}.
              </p>
              {impact.affected_requirements?.filter((a: any) => a.depth > 0).length === 0 ? (
                <p className="text-sm text-graphite-500">No downstream requirements are linked to this one.</p>
              ) : (
                <div className="space-y-2">
                  {impact.affected_requirements.filter((a: any) => a.depth > 0).map((a: any) => (
                    <div key={a.requirement_id} className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-mono text-xs text-brand-600 dark:text-brand-400">{a.external_id}</span>
                        <span className="badge-neutral">{getRelationshipLabel(a.relation)}</span>
                        <span className="text-xs text-graphite-500">depth {a.depth}</span>
                      </div>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{a.statement}</p>
                      <p className="text-xs text-graphite-500 mt-1">{a.explanation}</p>
                    </div>
                  ))}
                </div>
              )}
              {impact.affected_findings?.length > 0 && (
                <div>
                  <p className="text-xs font-medium uppercase text-graphite-500 mb-2">Affected findings</p>
                  <div className="flex flex-wrap gap-2">
                    {impact.affected_findings.map((f: any) => (
                      <span key={f.id} className="badge-warning">{f.external_id}</span>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-xs text-graphite-500">{impact.risk_note}</p>
            </div>
          ) : (
            <p className="text-sm text-danger-500">Impact analysis is not available.</p>
          )}
        </div>
      )}
    </div>
  );
}
