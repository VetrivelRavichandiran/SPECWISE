import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Shield, Search, Filter, ChevronDown, AlertTriangle } from 'lucide-react';
import { risksAPI } from '../services/api';
import { getSeverityColor, cn } from '../lib/utils';

export default function RisksPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [severity, setSeverity] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);

  const { data: risks, isLoading } = useQuery({
    queryKey: ['risks', projectId, { severity }],
    queryFn: () => risksAPI.list(projectId, { severity: severity || undefined }),
  });

  const { data: matrix } = useQuery({
    queryKey: ['risk-matrix', projectId],
    queryFn: () => risksAPI.getMatrix(projectId),
  });

  const { data: summary } = useQuery({
    queryKey: ['risks-summary', projectId],
    queryFn: () => risksAPI.getSummary(projectId),
  });

  const severityColors: Record<string, string> = {
    critical: 'bg-danger-500',
    high: 'bg-orange-500',
    medium: 'bg-brand-500',
    low: 'bg-graphite-400',
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Risk Intelligence</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {summary?.total || 0} risks identified
          </p>
        </div>
      </div>

      {/* Risk Matrix */}
      {matrix && (
        <div className="card mb-6">
          <h3 className="section-title mb-4">Risk Matrix</h3>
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
                        <div
                          key={imp}
                          className={`${bg} rounded p-2 font-semibold transition-all hover:scale-105 cursor-default`}
                        >
                          {count > 0 ? count : ''}
                        </div>
                      );
                    })}
                  </React.Fragment>
                ))}
              </div>
              <div className="flex justify-center mt-2 text-xs text-graphite-500">
                <span className="mr-8">Impact →</span>
              </div>
            </div>
            <div className="flex flex-col gap-2 sm:w-40">
              <p className="text-xs font-medium text-graphite-500 uppercase mb-1">Severity Legend</p>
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

      {/* Filter */}
      <div className="flex gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input
            type="text"
            placeholder="Search risks..."
            className="input pl-11"
          />
        </div>
        <div className="relative">
          <Filter className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="input pl-10 pr-10 appearance-none cursor-pointer"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <ChevronDown className="absolute right-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400 pointer-events-none" />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array(4).fill(0).map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-5 w-48 rounded bg-graphite-200 dark:bg-midnight-600 mb-2" />
              <div className="h-4 w-full rounded bg-graphite-200 dark:bg-midnight-600" />
            </div>
          ))}
        </div>
      ) : !risks || risks.length === 0 ? (
        <div className="card empty-state">
          <Shield className="empty-state-icon" />
          <p className="empty-state-title">No risks identified</p>
          <p className="empty-state-desc">Run analysis to generate risk assessments</p>
        </div>
      ) : (
        <div className="space-y-3">
          {risks.map((r: any) => (
            <div
              key={r.id}
              className="card hover:shadow-soft transition-all"
            >
              <div
                className="flex items-start gap-3 cursor-pointer"
                onClick={() => setExpanded(expanded === r.id ? null : r.id)}
              >
                <div
                  className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                    severityColors[r.severity] || 'bg-graphite-400'
                  }`}
                >
                  <AlertTriangle className="w-5 h-5 text-white" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                      {r.external_id}
                    </span>
                    <span className={cn('badge', getSeverityColor(r.severity))}>
                      {r.severity}
                    </span>
                    <span className="badge-neutral">{r.category}</span>
                  </div>
                  <p className="text-sm text-graphite-700 dark:text-graphite-300">{r.description}</p>
                  <p className="text-xs text-graphite-400 mt-1">
                    Likelihood: {r.likelihood}/5 • Impact: {r.impact}/5
                  </p>
                </div>
              </div>

              {expanded === r.id && (
                <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                  <div className="bg-brand-50 dark:bg-brand-900/20 rounded-lg p-3">
                    <p className="text-xs font-medium text-brand-700 dark:text-brand-400 mb-1">Recommended Mitigation</p>
                    <p className="text-sm text-graphite-700 dark:text-graphite-300">{r.mitigation || 'Further analysis required'}</p>
                  </div>
                  {r.user_notes && (
                    <p className="text-sm text-graphite-600 dark:text-graphite-400">{r.user_notes}</p>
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
