import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { FolderKanban, Plus, Search, Trash2, Edit2, X, Check } from 'lucide-react';
import { projectsAPI } from '../services/api';
import { formatDate } from '../lib/utils';

export default function ProjectsPage() {
  const [search, setSearch] = useState('');
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const queryClient = useQueryClient();

  const { data: projects, isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsAPI.list(0, 100),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => projectsAPI.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['projects'] }),
  });

  const createMutation = useMutation({
    mutationFn: (data: { name: string; description?: string }) =>
      projectsAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
      setCreating(false);
      setNewName('');
      setNewDesc('');
    },
  });

  const filtered = (projects || []).filter(
    (p: any) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      (p.description || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Projects</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            Manage your requirement analysis projects
          </p>
        </div>
        <button onClick={() => setCreating(true)} className="btn-primary gap-2">
          <Plus className="w-4 h-4" /> New Project
        </button>
      </div>

      {creating && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="card mb-6"
        >
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold">Create New Project</h3>
            <button onClick={() => setCreating(false)} className="btn-ghost btn-sm">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="space-y-3">
            <input
              type="text"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Project name"
              className="input"
              autoFocus
            />
            <textarea
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Description (optional)"
              className="input"
              rows={2}
            />
            <div className="flex gap-2 justify-end">
              <button onClick={() => setCreating(false)} className="btn-secondary btn-sm">
                Cancel
              </button>
              <button
                onClick={() => createMutation.mutate({ name: newName, description: newDesc })}
                disabled={!newName.trim() || createMutation.isPending}
                className="btn-primary btn-sm"
              >
                {createMutation.isPending ? 'Creating...' : 'Create'}
              </button>
            </div>
          </div>
        </motion.div>
      )}

      <div className="mb-6">
        <div className="relative max-w-md">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-graphite-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects..."
            className="input pl-11"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array(6).fill(0).map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-6 w-32 rounded bg-graphite-200 dark:bg-midnight-600 mb-3" />
              <div className="h-4 w-48 rounded bg-graphite-200 dark:bg-midnight-600 mb-2" />
              <div className="h-4 w-32 rounded bg-graphite-200 dark:bg-midnight-600" />
            </div>
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="card empty-state">
          <FolderKanban className="empty-state-icon" />
          <p className="empty-state-title">
            {search ? 'No projects match your search' : 'No projects yet'}
          </p>
          <p className="empty-state-desc mb-4">
            {search ? 'Try a different search term' : 'Create your first project to start analyzing requirements'}
          </p>
          {!search && (
            <button onClick={() => setCreating(true)} className="btn-primary">
              <Plus className="w-4 h-4" /> Create Project
            </button>
          )}
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((p: any) => (
            <motion.div
              key={p.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="card-hover group"
            >
              <Link to={`/projects/${p.id}`}>
                <div className="flex items-start justify-between mb-3">
                  <h3 className="font-semibold text-graphite-900 dark:text-white line-clamp-1">
                    {p.name}
                  </h3>
                  <button
                    onClick={(e) => {
                      e.preventDefault();
                      if (confirm(`Delete project "${p.name}"?`)) {
                        deleteMutation.mutate(p.id);
                      }
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1.5 rounded hover:bg-danger-100 dark:hover:bg-danger-900/30 text-danger-500 transition-all"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                {p.description && (
                  <p className="text-sm text-graphite-500 dark:text-graphite-400 line-clamp-2 mb-3">
                    {p.description}
                  </p>
                )}
                <div className="flex items-center gap-4 text-xs text-graphite-500 dark:text-graphite-400">
                  <span className="flex items-center gap-1">
                    <FolderKanban className="w-3.5 h-3.5" /> {p.document_count} docs
                  </span>
                  <span>{formatDate(p.updated_at || p.created_at)}</span>
                </div>
              </Link>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
