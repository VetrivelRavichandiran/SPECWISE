import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle, Search, CheckCircle2, ChevronDown, ChevronUp,
  XCircle, Eye, Loader2, Quote, FileText,
} from 'lucide-react';
import { findingsAPI } from '../services/api';
import {
  getFindingTypeLabel, getFindingTypeColor, getSeverityColor,
  getStatusColor, getStatusLabel, getPriorityLabel, cn,
} from '../lib/utils';

export default function FindingsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [type, setType] = useState('');
  const [status, setStatus] = useState('');
  const [severity, setSeverity] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);
  const [noteDraft, setNoteDraft] = useState('');
  const [dismissReason, setDismissReason] = useState('');
  const [actionError, setActionError] = useState('');

  const { data: findings, isLoading } = useQuery({
    queryKey: ['findings', projectId, { search, type, status, severity }],
    queryFn: () => findingsAPI.list(projectId, {
      search: search || undefined,
      finding_type: type || undefined,
      status: status || undefined,
      severity: severity || undefined,
    }),
  });

  const { data: summary } = useQuery({
    queryKey: ['findings-summary', projectId],
    queryFn: () => findingsAPI.getSummary(projectId),
  });

  const updateMutation = useMutation({
    mutationFn: ({ findingId, data }: { findingId: number; data: any }) =>
      findingsAPI.update(projectId, findingId, data),
    onSuccess: () => {
      setActionError('');
      queryClient.invalidateQueries({ queryKey: ['findings', projectId] });
      queryClient.invalidateQueries({ queryKey: ['findings-summary', projectId] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err: any) => setActionError(err.message || 'Could not update the finding'),
  });

  const setStatusFor = (findingId: number, nextStatus: string) => {
    if (nextStatus === 'dismissed') {
      if (!dismissReason.trim()) {
        setActionError('Enter a reason before you dismiss a finding.');
        return;
      }
      updateMutation.mutate({
        findingId,
        data: { status: nextStatus, resolution_reason: dismissReason },
      });
      setDismissReason('');
    } else {
      updateMutation.mutate({ findingId, data: { status: nextStatus } });
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Findings & Ambiguity Analysis</h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          {summary?.total || 0} issues detected · {summary?.unresolved || 0} open
        </p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-6">
          <div className="card p-4">
            <p className="text-2xl font-bold text-graphite-900 dark:text-white">{summary.total}</p>
            <p className="text-xs text-graphite-500">Total</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-warning-500">{summary.by_type?.ambiguity || 0}</p>
            <p className="text-xs text-graphite-500">Ambiguities</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-danger-500">{summary.by_type?.contradiction || 0}</p>
            <p className="text-xs text-graphite-500">Conflicts / duplicates</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-brand-500">{summary.by_type?.missing || 0}</p>
            <p className="text-xs text-graphite-500">Missing / incomplete</p>
          </div>
          <div className="card p-4">
            <p className="text-2xl font-bold text-success-500">{summary.by_status?.resolved || 0}</p>
            <p className="text-xs text-graphite-500">Resolved</p>
          </div>
        </div>
      )}

      {actionError && (
        <div className="card mb-4 border-danger-300 dark:border-danger-800 bg-danger-50 dark:bg-danger-900/20">
          <p className="text-sm text-danger-600 dark:text-danger-400">{actionError}</p>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search findings..." className="input pl-11" />
        </div>
        <select value={type} onChange={(e) => setType(e.target.value)} className="input sm:w-44">
          <option value="">All types</option>
          <option value="ambiguity">Ambiguity</option>
          <option value="contradiction">Contradiction</option>
          <option value="missing">Missing</option>
        </select>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="input sm:w-40">
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="input sm:w-44">
          <option value="">All statuses</option>
          <option value="open">Open</option>
          <option value="under_review">Under review</option>
          <option value="resolved">Resolved</option>
          <option value="dismissed">Dismissed</option>
        </select>
      </div>

      {isLoading ? (
        <div className="card text-center py-12 text-graphite-400">Loading findings...</div>
      ) : !findings || findings.length === 0 ? (
        <div className="card empty-state">
          <AlertTriangle className="empty-state-icon" />
          <p className="empty-state-title">No findings match these filters</p>
          <p className="empty-state-desc">Run the analysis or change the filters.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {findings.map((f: any) => {
            const evidence = f.evidence || {};
            const findingStatus = f.status || (f.resolved ? 'resolved' : 'open');
            return (
              <div key={f.id} className={cn('card', findingStatus === 'resolved' || findingStatus === 'dismissed' ? 'opacity-70' : '')}>
                <div className="flex items-start gap-3 cursor-pointer"
                  onClick={() => {
                    setExpanded(expanded === f.id ? null : f.id);
                    setActionError('');
                  }}>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                        {f.external_id}
                      </span>
                      <span className={cn('badge', getFindingTypeColor(f.finding_type))}>
                        {getFindingTypeLabel(f.finding_type)}
                      </span>
                      {f.subtype && <span className="badge-neutral">{f.subtype.replace(/_/g, ' ')}</span>}
                      <span className={cn('badge', getSeverityColor(f.severity))}>{f.severity}</span>
                      <span className={cn('badge', getStatusColor(findingStatus))}>
                        {getStatusLabel(findingStatus)}
                      </span>
                    </div>
                    <p className="text-sm font-medium text-graphite-900 dark:text-white mb-1">{f.title}</p>
                    <p className="text-sm text-graphite-600 dark:text-graphite-400">{f.description}</p>
                  </div>
                  {expanded === f.id ? <ChevronUp className="w-4 h-4 text-graphite-400" /> :
                    <ChevronDown className="w-4 h-4 text-graphite-400" />}
                </div>

                {expanded === f.id && (
                  <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                    <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50 border-l-2 border-brand-500">
                      <div className="flex items-center gap-2 mb-1">
                        <Quote className="w-3.5 h-3.5 text-brand-500" />
                        <span className="text-xs font-medium uppercase text-graphite-500">Source evidence</span>
                      </div>
                      <p className="text-sm italic text-graphite-700 dark:text-graphite-300">
                        {evidence.quote ? `"${evidence.quote}"` : 'No exact quote is available for this finding.'}
                      </p>
                      <p className="text-xs text-graphite-500 mt-1">
                        <FileText className="w-3 h-3 inline mr-1" />
                        {evidence.source_document || 'Document unavailable'} ·{' '}
                        {evidence.page ? `Page ${evidence.page}` : 'Page unavailable'} ·{' '}
                        {Math.round((f.confidence || 0) * 100)}% confidence
                      </p>
                    </div>

                    {f.suggested_clarification && (
                      <div className="bg-success-50 dark:bg-success-900/20 rounded-lg p-3">
                        <p className="text-xs font-medium text-success-700 dark:text-success-400 mb-1">
                          Suggested correction
                        </p>
                        <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.suggested_clarification}</p>
                      </div>
                    )}
                    {f.potential_consequences && (
                      <div className="bg-warning-50 dark:bg-warning-900/20 rounded-lg p-3">
                        <p className="text-xs font-medium text-warning-700 dark:text-warning-400 mb-1">
                          Why it matters
                        </p>
                        <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.potential_consequences}</p>
                      </div>
                    )}
                    {f.recommended_resolution && (
                      <div className="bg-brand-50 dark:bg-brand-900/20 rounded-lg p-3">
                        <p className="text-xs font-medium text-brand-700 dark:text-brand-400 mb-1">Resolution guidance</p>
                        <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.recommended_resolution}</p>
                      </div>
                    )}

                    <div className="flex flex-wrap items-end gap-2">
                      <div>
                        <label className="block text-xs text-graphite-500 mb-1">Priority</label>
                        <select className="input input-sm"
                          value={f.priority || 'p3'}
                          onChange={(e) => updateMutation.mutate({
                            findingId: f.id, data: { priority: e.target.value },
                          })}>
                          <option value="p1">Critical</option>
                          <option value="p2">High</option>
                          <option value="p3">Medium</option>
                          <option value="p4">Low</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs text-graphite-500 mb-1">Status</label>
                        <select className="input input-sm"
                          value={findingStatus}
                          onChange={(e) => setStatusFor(f.id, e.target.value)}>
                          <option value="open">Open</option>
                          <option value="under_review">Under review</option>
                          <option value="resolved">Resolved</option>
                          <option value="dismissed">Dismissed</option>
                        </select>
                      </div>
                      <div className="flex-1 min-w-[180px]">
                        <label className="block text-xs text-graphite-500 mb-1">Dismissal reason</label>
                        <input className="input input-sm" value={dismissReason}
                          onChange={(e) => setDismissReason(e.target.value)}
                          placeholder="Required to dismiss" />
                      </div>
                      <button onClick={() => setStatusFor(f.id, 'dismissed')}
                        className="btn-ghost btn-sm gap-1">
                        <XCircle className="w-3.5 h-3.5" /> Dismiss
                      </button>
                    </div>

                    <div className="flex gap-2">
                      <input className="input input-sm flex-1" value={noteDraft}
                        onChange={(e) => setNoteDraft(e.target.value)}
                        placeholder="Add a review note..." />
                      <button
                        onClick={() => {
                          if (!noteDraft.trim()) return;
                          updateMutation.mutate({ findingId: f.id, data: { user_notes: noteDraft } });
                          setNoteDraft('');
                        }}
                        disabled={updateMutation.isPending}
                        className="btn-secondary btn-sm">
                        {updateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Save note'}
                      </button>
                    </div>
                    {f.user_notes && (
                      <p className="text-sm text-graphite-600 dark:text-graphite-400">
                        <Eye className="w-3.5 h-3.5 inline mr-1" /> Note: {f.user_notes}
                      </p>
                    )}
                    {f.related_requirement_ids?.length > 0 && (
                      <p className="text-xs text-graphite-500">
                        Linked requirements: {f.related_requirement_ids.length} requirement(s) in this project
                      </p>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
