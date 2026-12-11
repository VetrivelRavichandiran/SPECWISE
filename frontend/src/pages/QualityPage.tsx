import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Gauge, TrendingUp, Lightbulb, AlertTriangle, Info } from 'lucide-react';
import { qualityAPI, requirementsAPI } from '../services/api';
import { qualityColor, qualityBarColor, cn } from '../lib/utils';

const DIMENSIONS = [
  'clarity', 'completeness', 'testability', 'consistency', 'traceability', 'measurability',
];

export default function QualityPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);

  const { data: quality, isLoading } = useQuery({
    queryKey: ['quality', projectId],
    queryFn: () => qualityAPI.get(projectId),
  });

  const { data: history } = useQuery({
    queryKey: ['quality-history', projectId],
    queryFn: () => qualityAPI.history(projectId),
  });

  const { data: lowestReqs } = useQuery({
    queryKey: ['requirements-lowest', projectId],
    queryFn: () => requirementsAPI.list(projectId, { sort: 'quality_asc', limit: 5 }),
  });

  if (isLoading) {
    return <div className="card animate-pulse h-48" />;
  }

  if (!quality || quality.requirement_count === 0) {
    return (
      <div className="card empty-state">
        <Gauge className="empty-state-icon" />
        <p className="empty-state-title">No quality data yet</p>
        <p className="empty-state-desc">
          Upload a specification and run the analysis to calculate requirement quality scores.
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Requirement Quality</h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          Explainable heuristic scores for {quality.requirement_count} requirements
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6 mb-6">
        <div className="card flex flex-col items-center justify-center py-8">
          <div className="relative w-40 h-40">
            <svg viewBox="0 0 120 120" className="w-full h-full -rotate-90">
              <circle cx="60" cy="60" r="52" fill="none" stroke="currentColor"
                className="text-graphite-200 dark:text-midnight-600" strokeWidth="10" />
              <circle cx="60" cy="60" r="52" fill="none"
                stroke="currentColor" strokeWidth="10" strokeLinecap="round"
                className={qualityColor(quality.project_score)}
                strokeDasharray={`${(quality.project_score / 100) * 327} 327`} />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className={cn('text-4xl font-bold', qualityColor(quality.project_score))}>
                {quality.project_score}
              </span>
              <span className="text-xs text-graphite-500">out of 100</span>
            </div>
          </div>
          <p className="text-sm text-graphite-500 mt-3">Project quality score</p>
        </div>

        <div className="card lg:col-span-2">
          <h2 className="section-title">Quality dimensions</h2>
          <div className="space-y-3">
            {DIMENSIONS.map((dim) => {
              const value = quality.dimensions?.[dim] || 0;
              return (
                <div key={dim}>
                  <div className="flex items-center justify-between text-sm mb-1">
                    <span className="capitalize text-graphite-700 dark:text-graphite-300">{dim}</span>
                    <span className={cn('font-medium', qualityColor(value))}>{value}</span>
                  </div>
                  <div className="h-2 rounded-full bg-graphite-200 dark:bg-midnight-600 overflow-hidden">
                    <div className={cn('h-full rounded-full', qualityBarColor(value))}
                      style={{ width: `${value}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <div className="card">
          <h2 className="section-title">Quality by category</h2>
          <div className="space-y-2">
            {quality.by_category?.map((cat: any) => (
              <div key={cat.category} className="flex items-center gap-3">
                <span className="w-32 text-sm capitalize text-graphite-700 dark:text-graphite-300 truncate">
                  {cat.category}
                </span>
                <div className="flex-1 h-2 rounded-full bg-graphite-200 dark:bg-midnight-600 overflow-hidden">
                  <div className={cn('h-full rounded-full', qualityBarColor(cat.avg_score))}
                    style={{ width: `${cat.avg_score}%` }} />
                </div>
                <span className="text-xs text-graphite-500 w-16 text-right">
                  {cat.avg_score} ({cat.count})
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5 text-warning-500" />
            <h2 className="section-title mb-0">Main weaknesses</h2>
          </div>
          {quality.weaknesses?.length ? (
            <div className="space-y-2">
              {quality.weaknesses.map((w: any, i: number) => (
                <div key={i} className="flex items-start gap-2 text-sm">
                  <span className="badge-neutral capitalize">{w.dimension}</span>
                  <div className="flex-1">
                    <p className="text-graphite-700 dark:text-graphite-300">{w.issue}</p>
                    <p className="text-xs text-graphite-500">{w.count} requirement(s)</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-graphite-500">No weaknesses recorded.</p>
          )}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp className="w-5 h-5 text-danger-500" />
            <h2 className="section-title mb-0">Lowest scoring requirements</h2>
          </div>
          <div className="space-y-2">
            {(lowestReqs || []).map((req: any) => (
              <Link key={req.id} to={`/projects/${projectId}/requirements`}
                className="block p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50 hover:bg-surface-100 dark:hover:bg-midnight-700">
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="font-mono text-xs text-brand-600 dark:text-brand-400">
                    {req.external_id}
                  </span>
                  <span className={cn('text-sm font-semibold', qualityColor(req.quality_score))}>
                    {req.quality_score}
                  </span>
                </div>
                <p className="text-sm text-graphite-700 dark:text-graphite-300 line-clamp-2">
                  {req.statement}
                </p>
              </Link>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Lightbulb className="w-5 h-5 text-success-500" />
            <h2 className="section-title mb-0">Recommended improvements</h2>
          </div>
          {quality.recommendations?.length ? (
            <div className="space-y-3">
              {quality.recommendations.map((r: any, i: number) => (
                <div key={i} className="p-3 rounded-lg bg-success-50 dark:bg-success-900/20">
                  <p className="text-sm text-graphite-700 dark:text-graphite-300">{r.suggestion}</p>
                  <p className="text-xs text-graphite-500 mt-1 capitalize">
                    {r.dimension} · affects {r.affected} requirement(s)
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-graphite-500">No specific recommendations.</p>
          )}
        </div>
      </div>

      {history && history.length > 1 && (
        <div className="card mt-6">
          <h2 className="section-title">Quality history</h2>
          <div className="space-y-2">
            {history.map((h: any) => (
              <div key={h.session_id} className="flex items-center justify-between text-sm">
                <span className="text-graphite-600 dark:text-graphite-400">
                  {new Date(h.completed_at).toLocaleString()}
                </span>
                <span className="flex items-center gap-4">
                  <span className={cn('font-medium', qualityColor(h.avg_quality_score))}>
                    {h.avg_quality_score}
                  </span>
                  <span className="text-xs text-graphite-500">
                    {h.requirements} req · {h.conflicts} conflicts
                  </span>
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="card mt-6 flex items-start gap-3">
        <Info className="w-5 h-5 text-brand-500 flex-shrink-0 mt-0.5" />
        <p className="text-sm text-graphite-600 dark:text-graphite-400">
          <strong>Methodology:</strong> {quality.methodology}
        </p>
      </div>
    </div>
  );
}
