import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { FileText, Search, Filter, Edit2, Check, X, ChevronDown, ChevronUp } from 'lucide-react';
import { requirementsAPI } from '../services/api';
import { getCategoryColor, getPriorityLabel, cn } from '../lib/utils';

export default function RequirementsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [expanded, setExpanded] = useState<number | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [editText, setEditText] = useState('');

  const { data: requirements, isLoading } = useQuery({
    queryKey: ['requirements', projectId, { search, category }],
    queryFn: () => requirementsAPI.list(projectId, { search: search || undefined, category: category || undefined }),
  });

  const categories = ['functional', 'non-functional', 'performance', 'security', 'reliability', 'usability', 'technical', 'business', 'compliance'];

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Requirements</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            {requirements?.length || 0} requirements extracted
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search requirements..."
            className="input pl-11"
          />
        </div>
        <div className="relative">
          <Filter className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-graphite-400" />
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="input pl-10 pr-10 appearance-none cursor-pointer"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1).replace('-', ' ')}</option>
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
      ) : !requirements || requirements.length === 0 ? (
        <div className="card empty-state">
          <FileText className="empty-state-icon" />
          <p className="empty-state-title">No requirements yet</p>
          <p className="empty-state-desc">Upload documents and run analysis to extract requirements</p>
        </div>
      ) : (
        <div className="space-y-3">
          {requirements.map((req: any) => (
            <div
              key={req.id}
              className="card hover:shadow-soft transition-all"
            >
              <div
                className="flex items-start gap-3 cursor-pointer"
                onClick={() => setExpanded(expanded === req.id ? null : req.id)}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2 flex-wrap">
                    <span className="font-mono text-xs text-brand-600 dark:text-brand-400 font-semibold">
                      {req.external_id}
                    </span>
                    <span className={cn('badge', getCategoryColor(req.category))}>
                      {req.category}
                    </span>
                    <span className={cn('badge', 
                      req.priority === 'p1' ? 'badge-danger' :
                      req.priority === 'p2' ? 'badge-warning' :
                      req.priority === 'p3' ? 'badge-brand' : 'badge-neutral'
                    )}>
                      {getPriorityLabel(req.priority)}
                    </span>
                    {req.status === 'confirmed' && <span className="badge-success">Confirmed</span>}
                  </div>
                  {editing === req.id ? (
                    <div className="flex gap-2">
                      <input
                        value={editText}
                        onChange={(e) => setEditText(e.target.value)}
                        className="input flex-1"
                        autoFocus
                      />
                      <button onClick={() => setEditing(null)} className="btn-ghost btn-sm"><X className="w-4 h-4" /></button>
                    </div>
                  ) : (
                    <p className="text-sm text-graphite-700 dark:text-graphite-300">
                      {req.statement}
                    </p>
                  )}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setEditing(editing === req.id ? null : req.id);
                    setEditText(req.statement);
                  }}
                  className="p-1.5 rounded hover:bg-surface-100 dark:hover:bg-midnight-700 text-graphite-400"
                >
                  <Edit2 className="w-4 h-4" />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setExpanded(expanded === req.id ? null : req.id);
                  }}
                  className="p-1 text-graphite-400"
                >
                  {expanded === req.id ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>
              </div>

              {expanded === req.id && (
                <div className="mt-4 pt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-3">
                  <div className="grid sm:grid-cols-2 gap-3 text-sm">
                    <div>
                      <span className="text-graphite-500">Type:</span>
                      <span className="ml-2 text-graphite-700 dark:text-graphite-300">{req.requirement_type || '—'}</span>
                    </div>
                    <div>
                      <span className="text-graphite-500">Confidence:</span>
                      <span className="ml-2 text-graphite-700 dark:text-graphite-300">{Math.round((req.confidence || 0) * 100)}%</span>
                    </div>
                    {req.source_page && (
                      <div>
                        <span className="text-graphite-500">Source page:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">{req.source_page}</span>
                      </div>
                    )}
                    {req.document_filename && (
                      <div>
                        <span className="text-graphite-500">Source document:</span>
                        <span className="ml-2 text-graphite-700 dark:text-graphite-300">{req.document_filename}</span>
                      </div>
                    )}
                  </div>
                  {req.evidence && (
                    <div>
                      <span className="text-xs font-medium text-graphite-500 uppercase">Evidence</span>
                      <p className="mt-1 text-sm text-graphite-600 dark:text-graphite-400 italic bg-surface-50 dark:bg-midnight-700/50 p-3 rounded-lg">
                        "{req.evidence}"
                      </p>
                    </div>
                  )}
                  {req.user_notes && (
                    <div>
                      <span className="text-xs font-medium text-graphite-500 uppercase">Notes</span>
                      <p className="mt-1 text-sm text-graphite-600 dark:text-graphite-400">{req.user_notes}</p>
                    </div>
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
