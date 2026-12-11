import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Shield, Search, ChevronDown, ChevronUp, AlertTriangle, Loader2 } from 'lucide-react';
import { risksAPI } from '../services/api';
import {
  getSeverityColor, getStatusColor, getStatusLabel, cn,
} from '../lib/utils';

export default function RisksPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const [severity, setSeverity] = useState('');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);
  const [noteDraft, setNoteDraft] = useState('');

  const { data: risks, isLoading } = useQuery({
    queryKey: ['risks', projectId, { severity, status }],
    queryFn: () => risksAPI.list(projectId, {
      severity: severity || undefined,
      resolution_status: status || undefined,
    }),
  });

  const { data: matrix } = useQuery({
    queryKey: ['risk-matrix', projectId],
    queryFn: () => risksAPI.getMatrix(projectId),
  });

  const { data: summary } = useQuery({
    queryKey: ['risks-summary', projectId],
    queryFn: () => risksAPI.getSummary(projectId),
  });

  const updateMutation = useMutation({
    mutationFn: ({ riskId, data }: { riskId: number; data: any }) =>
      risksAPI.update(projectId, riskId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['risks', projectId] });
      queryClient.invalidateQueries({ queryKey: ['risk-matrix', projectId] });
      queryClient.invalidateQueries({ queryKey: ['risks-summary', projectId] });
    },
  });

  const severityColors: Record<string, string> = {
    critical: 'bg-danger-500',
    high: 'bg-orange-500',
    medium: 'bg-brand-500',
    low: 'bg-graphite-400',
  };

  const filtered = (risks || []).filter((r: any) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (r.description || '').toLowerCase().includes(q) ||
      (r.external_id || '').toLowerCase().includes(q) ||
      (r.category || '').toLowerCase().includes(q);
  });

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Risk Assessment</h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          {summary?.total || 0} risks · {summary?.open || 0} open
        </p>
      </div>

      {matrix && (
        <div className="card mb-6">
          <h3 className="section-title mb-4">Interactive risk matrix</h3>
          <div className="flex flex-col sm:flex-row gap-6">
            <div className="flex-1">
              <div className="grid grid-cols-6 gap-1 text-center text-xs">
                <div />
                {['L1', 'L2', 'L3', 'L4', 'L5'].map((l) => (
                  <div key={l} className="text-graphite-500 dark:text-graphite-400 py-1">{l}</div>
                ))}
                {[5, 4, 3, 2, 1].map((lik) => (
                  <React.Fragment key={lik}>
                    <div className="text-graphite-500 dark:text-graphite-400 flex items-center justify-center font-medium">
                      I{lik}
                    </div>
                    {[1, 2, 3, 4, 5].map((imp) => {
                      const count = matrix.matrix[lik - 1]?.[imp - 1] || 0;
                      const score = lik * imp;
                      let bg = 'bg-surface-100 dark:bg-midnight-700';
                      if (score >= 16) bg = 'bg-danger-500/80 text-white';
                      else if (score >= 10) bg = 'bg-orange-500/80 text-white';
                      else if (score >= 5) bg = 'bg-brand-500/60 text-white';
                      return (
                        <div key={imp} className={`${bg} rounded p-2 font-semibold`}
                          title={`Likelihood ${lik}, Impact ${imp}: ${count} risk(s)`}>
                          {count > 0 ? count : ''}
                        </div>
                      );
                    })}
                  </React.Fragment>
                ))}
              </div>
              <div className="flex justify-center mt-2 text-xs text-graphite-500">
                <span>Impact → (vertical axis: likelihood)</span>
              </div>
            </div>
            <div className="flex flex-col gap-2 sm:w-44">
              <p className="text-xs font-medium text-graphite-500 uppercase mb-1">By severity</p>
              {Object.entries(severityColors).map(([sev, color]) => (
                <div key={sev} className="flex items-center gap-2">
                  <div className={`w-4 h-4 rounded ${color}`} />
                  <span className="text-sm capitalize text-graphite-700 dark:text-graphite-300">{sev}</span>
                  <span className="text-xs text-graphite-400 ml-auto">
                    {summary?.by_severity?.[sev] || 0}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search risks..." className="input pl-11" />
        </div>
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
          <option value="mitigated">Mitigated</option>
          <option value="accepted">Accepted</option>
          <option value="closed">Closed</option>
        </select>
      </div>

      {isLoading ? (
        <div className="card text-center py-12 text-graphite-400">Loading risks...</div>
      ) : filtered.length === 0 ? (
        <div className="card empty-state">
          <Shield className="empty-state-icon" />
          <p className="empty-state-title">No risks match these filters</p>
          <p className="empty-state-desc">Run the analysis or change the filters.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((r: any) => (
            <div key={r.id} className="card">
              <div className="flex items-start gap-3 cursor-pointer"
                onClick={() => setExpanded(expanded === r.id ? null : r.id)}>
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${severityColors[r.severity] || 'bg-graphite-400'}`}>
                  <AlertTriangle className="w-5 h-5 text-white" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                      {r.external_id}
                    </span>
                    <span className={cn('badge', getSeverityColor(r.severity))}>{r.severity}</span>
                    <span className="badge-neutral">{r.category}</span>
                    <span className={cn('badge', getStatusColor(r.resolution_status || 'open'))}>
                      {getStatusLabel(r.resolution_status || 'open')}
                    </span>
                  </div>
                  <p className="text-sm text-graphite-700 dark:text-graphite-300">{r.description}</p>
                  <p className="text-xs text-graphite-400 mt-1">
                    Likelihood: {r.likelihood}/5 · Impact: {r.impact}/5
                  </p>
                </div>
                {expanded === r.id ? <ChevronUp className="w-4 h-4 text-graphite-400" /> :
                  <ChevronDown className="w-4 h-4 text-graphite-400" />}
              </div>

              {expanded === r.id && (
                <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                  <div className="bg-brand-50 dark:bg-brand-900/20 rounded-lg p-3">
                    <p className="text-xs font-medium text-brand-700 dark:text-brand-400 mb-1">
                      Recommended mitigation
                    </p>
                    <p className="text-sm text-graphite-700 dark:text-graphite-300">
                      {r.mitigation || 'No mitigation recorded.'}
                    </p>
                  </div>
                  {r.evidence && (
                    <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                      <p className="text-xs font-medium uppercase text-graphite-500 mb-1">Evidence</p>
                      <p className="text-sm text-graphite-600 dark:text-graphite-400">
                        {r.evidence.quote ? `"${r.evidence.quote}"` : r.evidence.scope || 'Project-wide observation'}
                        {r.evidence.page ? ` (page ${r.evidence.page})` : ''}
                      </p>
                    </div>
                  )}
                  <div className="flex flex-wrap items-end gap-2">
                    <div>
                      <label className="block text-xs text-graphite-500 mb-1">Resolution status</label>
                      <select className="input input-sm"
                        value={r.resolution_status || 'open'}
                        onChange={(e) => updateMutation.mutate({
                          riskId: r.id, data: { resolution_status: e.target.value },
                        })}>
                        <option value="open">Open</option>
                        <option value="mitigated">Mitigated</option>
                        <option value="accepted">Accepted</option>
                        <option value="closed">Closed</option>
                      </select>
                    </div>
                    <div className="flex-1 min-w-[180px]">
                      <label className="block text-xs text-graphite-500 mb-1">Review note</label>
                      <input className="input input-sm" value={noteDraft}
                        onChange={(e) => setNoteDraft(e.target.value)}
                        placeholder="Add a note..." />
                    </div>
                    <button
                      onClick={() => {
                        if (!noteDraft.trim()) return;
                        updateMutation.mutate({ riskId: r.id, data: { user_notes: noteDraft } });
                        setNoteDraft('');
                      }}
                      disabled={updateMutation.isPending}
                      className="btn-secondary btn-sm">
                      {updateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Save note'}
                    </button>
                  </div>
                  {r.user_notes && (
                    <p className="text-sm text-graphite-600 dark:text-graphite-400">Note: {r.user_notes}</p>
                  )}
                  {r.related_requirement_ids?.length > 0 && (
                    <p className="text-xs text-graphite-500">
                      Linked to {r.related_requirement_ids.length} requirement(s)
                    </p>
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
