import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  FileText, Search, Filter, Edit2, X, ChevronDown, ChevronUp,
  Save, GitBranch, AlertTriangle, Loader2, Quote, Gauge,
} from 'lucide-react';
import { requirementsAPI, relationshipsAPI } from '../services/api';
import {
  getCategoryColor, getPriorityLabel, qualityColor, qualityBarColor,
  getRelationshipLabel, cn,
} from '../lib/utils';

const DIMENSIONS = ['clarity', 'completeness', 'testability', 'consistency', 'traceability', 'measurability'];

export default function RequirementsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [priority, setPriority] = useState('');
  const [sort, setSort] = useState('quality_asc');
  const [expanded, setExpanded] = useState<number | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [editText, setEditText] = useState('');
  const [impactReq, setImpactReq] = useState<number | null>(null);

  const { data: requirements, isLoading } = useQuery({
    queryKey: ['requirements', projectId, { search, category, priority, sort }],
    queryFn: () => requirementsAPI.list(projectId, {
      search: search || undefined,
      category: category || undefined,
      priority: priority || undefined,
      sort,
      limit: 500,
    }),
  });

  const { data: relationships } = useQuery({
    queryKey: ['requirements-relationships', projectId],
    queryFn: () => relationshipsAPI.list(projectId),
  });

  const { data: impact, isFetching: impactLoading } = useQuery({
    queryKey: ['requirement-impact', projectId, impactReq],
    queryFn: () => requirementsAPI.impact(projectId, impactReq!),
    enabled: !!impactReq,
  });

  const updateMutation = useMutation({
    mutationFn: ({ reqId, data }: { reqId: number; data: any }) =>
      requirementsAPI.update(projectId, reqId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['requirements', projectId] });
      queryClient.invalidateQueries({ queryKey: ['quality', projectId] });
      setEditing(null);
    },
  });

  const categories = ['functional', 'non-functional', 'performance', 'security',
    'reliability', 'usability', 'technical', 'business', 'compliance'];

  const relatedFor = (reqId: number) =>
    (relationships || []).filter((r: any) => r.source_id === reqId || r.target_id === reqId);

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Requirement Explorer</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {requirements?.length || 0} requirements with source evidence and quality scores
          </p>
        </div>
        <Link to={`/projects/${projectId}/quality`} className="btn-secondary gap-2">
          <Gauge className="w-4 h-4" /> Quality overview
        </Link>
      </div>

      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search requirements or evidence..." className="input pl-11" />
        </div>
        <div className="relative">
          <Filter className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
          <select value={category} onChange={(e) => setCategory(e.target.value)}
            className="input pl-10 pr-9 appearance-none">
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1).replace('-', ' ')}</option>
            ))}
          </select>
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400 pointer-events-none" />
        </div>
        <select value={priority} onChange={(e) => setPriority(e.target.value)} className="input sm:w-40">
          <option value="">All priorities</option>
          <option value="p1">Critical</option>
          <option value="p2">High</option>
          <option value="p3">Medium</option>
          <option value="p4">Low</option>
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)} className="input sm:w-44">
          <option value="quality_asc">Lowest quality first</option>
          <option value="quality_desc">Highest quality first</option>
          <option value="external_id">By requirement ID</option>
        </select>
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
      ) : !requirements || requirements.length === 0 ? (
        <div className="card empty-state">
          <FileText className="empty-state-icon" />
          <p className="empty-state-title">No requirements yet</p>
          <p className="empty-state-desc">Upload documents and run analysis to extract requirements.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {requirements.map((req: any) => {
            const rels = relatedFor(req.id);
            return (
              <div key={req.id} className="card">
                <div className="flex items-start gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                        {req.external_id}
                      </span>
                      <span className={cn('badge', getCategoryColor(req.category))}>{req.category}</span>
                      <span className={cn('badge',
                        req.priority === 'p1' ? 'badge-danger' :
                        req.priority === 'p2' ? 'badge-warning' :
                        req.priority === 'p3' ? 'badge-brand' : 'badge-neutral')}>
                        {getPriorityLabel(req.priority)}
                      </span>
                      <span className={cn('badge', qualityColor(req.quality_score))}>
                        Quality {req.quality_score}
                      </span>
                      {req.status === 'confirmed' && <span className="badge-success">Confirmed</span>}
                    </div>

                    {editing === req.id ? (
                      <div className="space-y-2">
                        <textarea value={editText} onChange={(e) => setEditText(e.target.value)}
                          className="input" rows={2} autoFocus />
                        <div className="flex gap-2">
                          <button
                            onClick={() => updateMutation.mutate({ reqId: req.id, data: { statement: editText } })}
                            disabled={!editText.trim() || updateMutation.isPending}
                            className="btn-primary btn-sm gap-1">
                            <Save className="w-3.5 h-3.5" /> Save
                          </button>
                          <button onClick={() => setEditing(null)} className="btn-ghost btn-sm">
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm text-graphite-700 dark:text-graphite-300">{req.statement}</p>
                    )}

                    <div className="flex items-center gap-2 mt-2">
                      <div className="h-1.5 flex-1 max-w-[180px] rounded-full bg-graphite-200 dark:bg-midnight-600 overflow-hidden">
                        <div className={cn('h-full rounded-full', qualityBarColor(req.quality_score))}
                          style={{ width: `${req.quality_score}%` }} />
                      </div>
                      <span className="text-xs text-graphite-500">
                        {req.analysis_method === 'rule' ? 'Rule-based' :
                          req.analysis_method === 'manual' ? 'Manual' :
                            req.analysis_method === 'llm' ? 'Model + verified quote' : 'Model (quote unverified)'}
                      </span>
                    </div>
                  </div>

                  <button
                    onClick={() => {
                      setEditing(editing === req.id ? null : req.id);
                      setEditText(req.statement);
                    }}
                    className="p-1.5 rounded hover:bg-surface-100 dark:hover:bg-midnight-700 text-graphite-400"
                    aria-label="Edit requirement"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setExpanded(expanded === req.id ? null : req.id)}
                    className="p-1 text-graphite-400"
                    aria-label="Show requirement details"
                  >
                    {expanded === req.id ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                </div>

                {expanded === req.id && (
                  <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-4">
                    <div className="grid sm:grid-cols-2 gap-3 text-sm">
                      <div>
                        <span className="text-graphite-500">Source document:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">
                          {req.source_location || req.document_filename || 'Unavailable'}
                        </span>
                      </div>
                      <div>
                        <span className="text-graphite-500">Page:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">
                          {req.page_number ? `Page ${req.page_number}` : 'Unavailable for this format'}
                        </span>
                      </div>
                      <div>
                        <span className="text-graphite-500">Confidence:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">
                          {Math.round((req.confidence || 0) * 100)}%
                        </span>
                      </div>
                      <div>
                        <span className="text-graphite-500">Type:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">
                          {req.requirement_type || '—'}
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50 border-l-2 border-brand-500">
                      <div className="flex items-center gap-2 mb-1">
                        <Quote className="w-3.5 h-3.5 text-brand-500" />
                        <span className="text-xs font-medium uppercase text-graphite-500">Evidence</span>
                      </div>
                      <p className="text-sm italic text-graphite-700 dark:text-graphite-300">
                        {req.evidence ? `"${req.evidence}"` : 'No verified source quote is available.'}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs font-medium uppercase text-graphite-500 mb-2">Quality breakdown</p>
                      <div className="grid sm:grid-cols-2 gap-2">
                        {DIMENSIONS.map((dim) => {
                          const value = req[`${dim}_score`] || 0;
                          return (
                            <div key={dim} className="flex items-center gap-2">
                              <span className="w-24 text-xs capitalize text-graphite-500">{dim}</span>
                              <div className="flex-1 h-1.5 rounded-full bg-graphite-200 dark:bg-midnight-600 overflow-hidden">
                                <div className={cn('h-full rounded-full', qualityBarColor(value))}
                                  style={{ width: `${value}%` }} />
                              </div>
                              <span className="text-xs text-graphite-500 w-8 text-right">{value}</span>
                            </div>
                          );
                        })}
                      </div>
                      {req.quality_issues?.length > 0 && (
                        <div className="mt-3 space-y-2">
                          {req.quality_issues.map((issue: any, i: number) => (
                            <div key={i} className="p-2.5 rounded-lg bg-warning-50 dark:bg-warning-900/20">
                              <p className="text-xs font-medium text-warning-700 dark:text-warning-400 capitalize">
                                {issue.dimension}: {issue.issue}
                              </p>
                              <p className="text-xs text-graphite-600 dark:text-graphite-400 mt-0.5">
                                {issue.suggestion}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    {req.related_finding_ids?.length > 0 && (
                      <div>
                        <p className="text-xs font-medium uppercase text-graphite-500 mb-2">Evidence-linked findings</p>
                        <Link to={`/projects/${projectId}/findings`} className="badge-warning gap-1">
                          <AlertTriangle className="w-3 h-3" />
                          View {req.related_finding_ids.length} finding(s)
                        </Link>
                      </div>
                    )}

                    {rels.length > 0 && (
                      <div>
                        <p className="text-xs font-medium uppercase text-graphite-500 mb-2">Relationships</p>
                        <div className="space-y-1.5">
                          {rels.map((rel: any) => (
                            <div key={rel.id} className="flex items-center gap-2 text-xs">
                              <span className="badge-neutral">{getRelationshipLabel(rel.rel_type)}</span>
                              <span className="font-mono text-brand-600 dark:text-brand-400">
                                {rel.source_id === req.id ? rel.target_external_id : rel.source_external_id}
                              </span>
                              <span className="text-graphite-500">
                                {Math.round((rel.confidence || 0) * 100)}% confidence
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <button onClick={() => setImpactReq(impactReq === req.id ? null : req.id)}
                      className="btn-secondary btn-sm gap-1">
                      <GitBranch className="w-3.5 h-3.5" />
                      {impactReq === req.id ? 'Hide impact' : 'Analyze change impact'}
                    </button>

                    {impactReq === req.id && (
                      <div className="p-3 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
                        {impactLoading ? (
                          <div className="flex items-center gap-2 text-sm text-graphite-500">
                            <Loader2 className="w-4 h-4 animate-spin" /> Calculating...
                          </div>
                        ) : impact ? (
                          <div className="space-y-2">
                            <p className="text-sm text-graphite-700 dark:text-graphite-300">
                              {impact.affected_count} affected requirement(s).
                              Documents to review: {impact.documents_to_review?.join(', ') || 'none'}.
                            </p>
                            {impact.affected_requirements?.filter((a: any) => a.depth > 0).map((a: any) => (
                              <div key={a.requirement_id} className="text-xs text-graphite-600 dark:text-graphite-400">
                                <span className="font-mono text-brand-600 dark:text-brand-400">{a.external_id}</span>
                                {' — '}{a.statement}
                              </div>
                            ))}
                            <p className="text-xs text-graphite-500">{impact.risk_note}</p>
                          </div>
                        ) : <p className="text-sm text-danger-500">Impact data unavailable.</p>}
                      </div>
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
