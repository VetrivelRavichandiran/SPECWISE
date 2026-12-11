import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  GitCompare, ArrowUp, ArrowDown, Plus, Minus, RefreshCw,
  CheckCircle2, AlertTriangle, TrendingUp,
} from 'lucide-react';
import { analysisAPI } from '../services/api';
import { getSeverityColor, cn } from '../lib/utils';

export default function ComparisonPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [fromSession, setFromSession] = useState<number | undefined>();
  const [toSession, setToSession] = useState<number | undefined>();

  const { data: sessions } = useQuery({
    queryKey: ['sessions', projectId],
    queryFn: () => analysisAPI.getSessions(projectId),
  });

  useEffect(() => {
    if (sessions && sessions.length >= 2 && !toSession) {
      setToSession(sessions[0].id);
      setFromSession(sessions[1].id);
    }
  }, [sessions, toSession]);

  const { data: comparison, isLoading } = useQuery({
    queryKey: ['compare', projectId, fromSession, toSession],
    queryFn: () => analysisAPI.compare(projectId, fromSession, toSession),
    enabled: !!sessions && sessions.length >= 2,
  });

  if (!sessions || sessions.length < 2) {
    return (
      <div className="card empty-state">
        <GitCompare className="empty-state-icon" />
        <p className="empty-state-title">No comparison available</p>
        <p className="empty-state-desc">
          Run the analysis at least twice (for example after updating a document) to compare results.
        </p>
      </div>
    );
  }

  const delta = comparison?.quality_change?.delta ?? 0;

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Analysis Comparison</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            Compare two stored analysis runs
          </p>
        </div>
        <div className="flex gap-2">
          <select className="input" value={fromSession}
            onChange={(e) => setFromSession(Number(e.target.value))}>
            {sessions.map((s: any) => (
              <option key={s.id} value={s.id}>
                From: {new Date(s.completed_at || s.started_at).toLocaleString()}
              </option>
            ))}
          </select>
          <select className="input" value={toSession}
            onChange={(e) => setToSession(Number(e.target.value))}>
            {sessions.map((s: any) => (
              <option key={s.id} value={s.id}>
                To: {new Date(s.completed_at || s.started_at).toLocaleString()}
              </option>
            ))}
          </select>
        </div>
      </div>

      {isLoading || !comparison ? (
        <div className="card text-center py-12 text-graphite-400">Comparing analysis runs...</div>
      ) : (
        <>
          <div className="grid sm:grid-cols-3 gap-4 mb-6">
            <div className="card">
              <p className="text-xs text-graphite-500 uppercase mb-1">Quality change</p>
              <p className={cn('text-2xl font-bold flex items-center gap-2',
                delta > 0 ? 'text-success-500' : delta < 0 ? 'text-danger-500' : 'text-graphite-500')}>
                {delta > 0 ? <ArrowUp className="w-5 h-5" /> :
                  delta < 0 ? <ArrowDown className="w-5 h-5" /> :
                    <RefreshCw className="w-5 h-5" />}
                {comparison.quality_change?.from} → {comparison.quality_change?.to}
              </p>
              <p className="text-xs text-graphite-500 mt-1">
                {delta > 0 ? `Improved by ${delta}` : delta < 0 ? `Dropped by ${Math.abs(delta)}` : 'No change'}
              </p>
            </div>
            <div className="card">
              <p className="text-xs text-graphite-500 uppercase mb-1">New requirements</p>
              <p className="text-2xl font-bold text-brand-500">{comparison.newly_identified?.length || 0}</p>
              <p className="text-xs text-graphite-500">{comparison.modified?.length || 0} modified, {comparison.removed?.length || 0} removed</p>
            </div>
            <div className="card">
              <p className="text-xs text-graphite-500 uppercase mb-1">Issue changes</p>
              <p className="text-2xl font-bold text-warning-500">
                {(comparison.new_issues?.length || 0) + (comparison.resolved_issues?.length || 0)}
              </p>
              <p className="text-xs text-graphite-500">
                {comparison.new_issues?.length || 0} new, {comparison.resolved_issues?.length || 0} no longer present
              </p>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <Plus className="w-5 h-5 text-brand-500" />
                <h2 className="section-title mb-0">Newly identified requirements</h2>
              </div>
              {comparison.newly_identified?.length ? (
                <div className="space-y-2">
                  {comparison.newly_identified.map((r: any, i: number) => (
                    <div key={i} className="p-3 rounded-lg bg-brand-50 dark:bg-brand-900/20">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-mono text-xs text-brand-600 dark:text-brand-400">
                          {r.external_id}
                        </span>
                        <span className="badge-neutral">{r.category}</span>
                      </div>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{r.statement}</p>
                    </div>
                  ))}
                </div>
              ) : <p className="text-sm text-graphite-500">No new requirements.</p>}
            </div>

            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <Minus className="w-5 h-5 text-graphite-500" />
                <h2 className="section-title mb-0">Removed requirements</h2>
              </div>
              {comparison.removed?.length ? (
                <div className="space-y-2">
                  {comparison.removed.map((r: any, i: number) => (
                    <div key={i} className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                      <p className="text-sm text-graphite-600 dark:text-graphite-400 line-through">{r.statement}</p>
                    </div>
                  ))}
                </div>
              ) : <p className="text-sm text-graphite-500">No requirements were removed.</p>}
            </div>

            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <AlertTriangle className="w-5 h-5 text-danger-500" />
                <h2 className="section-title mb-0">New issues and conflicts</h2>
              </div>
              {[...(comparison.new_issues || [])].length ? (
                <div className="space-y-2">
                  {(comparison.new_issues || []).map((f: any, i: number) => (
                    <div key={i} className="flex items-start gap-2">
                      <span className={cn('badge', getSeverityColor(f.severity))}>{f.severity}</span>
                      <div>
                        <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.title}</p>
                        <p className="text-xs text-graphite-500">{f.external_id} · {f.subtype || f.type}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : <p className="text-sm text-graphite-500">No new issues.</p>}
            </div>

            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <CheckCircle2 className="w-5 h-5 text-success-500" />
                <h2 className="section-title mb-0">Issues no longer detected</h2>
              </div>
              {comparison.resolved_issues?.length ? (
                <div className="space-y-2">
                  {comparison.resolved_issues.map((f: any, i: number) => (
                    <div key={i} className="flex items-center gap-2">
                      <span className="badge-success">resolved</span>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{f.title}</p>
                    </div>
                  ))}
                </div>
              ) : <p className="text-sm text-graphite-500">No issues disappeared.</p>}
            </div>

            <div className="card lg:col-span-2">
              <div className="flex items-center gap-2 mb-4">
                <TrendingUp className="w-5 h-5 text-brand-500" />
                <h2 className="section-title mb-0">Risk level changes</h2>
              </div>
              {comparison.risk_changes?.length ? (
                <div className="space-y-2">
                  {comparison.risk_changes.map((r: any, i: number) => (
                    <div key={i} className="flex items-start gap-2">
                      <span className={cn('badge', getSeverityColor(r.risk.severity))}>
                        {r.previous_severity ? `${r.previous_severity} → ${r.risk.severity}` : r.risk.severity}
                      </span>
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">
                        {r.risk.description}
                      </p>
                    </div>
                  ))}
                </div>
              ) : <p className="text-sm text-graphite-500">No risk level changes.</p>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
