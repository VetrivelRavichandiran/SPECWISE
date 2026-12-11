import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  FolderKanban, FileText, AlertTriangle, Shield, Plus,
  ArrowRight, Zap, GitGraph, BarChart3, CheckCircle2, Gauge
} from 'lucide-react';
import { dashboardAPI, projectsAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { formatDate, getSeverityColor } from '../lib/utils';

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const { data: stats, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: dashboardAPI.getStats,
  });

  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsAPI.list(0, 6),
  });

  const statCards = [
    { label: 'Projects', value: stats?.total_projects || 0, icon: FolderKanban, color: 'text-brand-500', bg: 'bg-brand-500/10' },
    { label: 'Documents', value: stats?.total_documents || 0, icon: FileText, color: 'text-cyan-500', bg: 'bg-cyan-500/10' },
    { label: 'Requirements', value: stats?.total_requirements || 0, icon: FileText, color: 'text-purple-500', bg: 'bg-purple-500/10' },
    { label: 'Critical findings', value: stats?.critical_findings || 0, icon: AlertTriangle, color: 'text-danger-500', bg: 'bg-danger-500/10' },
    { label: 'Open risks', value: stats?.open_risks || 0, icon: Shield, color: 'text-warning-500', bg: 'bg-warning-500/10' },
    { label: 'Resolved issues', value: stats?.resolved_findings || 0, icon: CheckCircle2, color: 'text-success-500', bg: 'bg-success-500/10' },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">
            Welcome back, {user?.full_name?.split(' ')[0] || 'there'}
          </h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            Here's what's happening with your projects
          </p>
        </div>
        <Link to="/projects/new" className="btn-primary gap-2">
          <Plus className="w-4 h-4" /> New Project
        </Link>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-4 mb-8">
        {isLoading
          ? Array(6).fill(0).map((_, i) => (
              <div key={i} className="card animate-pulse">
                <div className="h-8 w-8 rounded-lg bg-graphite-200 dark:bg-midnight-600 mb-3" />
                <div className="h-6 w-16 rounded bg-graphite-200 dark:bg-midnight-600 mb-2" />
                <div className="h-4 w-24 rounded bg-graphite-200 dark:bg-midnight-600" />
              </div>
            ))
          : statCards.map((s) => (
              <motion.div
                key={s.label}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="card"
              >
                <div className={`w-10 h-10 rounded-lg ${s.bg} flex items-center justify-center mb-3`}>
                  <s.icon className={`w-5 h-5 ${s.color}`} />
                </div>
                <p className="text-2xl font-bold text-graphite-900 dark:text-white">
                  {s.value}
                </p>
                <p className="text-sm text-graphite-500 dark:text-graphite-400">{s.label}</p>
              </motion.div>
            ))
        }
      </div>

      {/* Requirement quality overview */}
      <div className="card mb-6">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Gauge className="w-5 h-5 text-brand-500" />
            <h2 className="section-title mb-0">Requirement quality overview</h2>
          </div>
          <Link to="/projects" className="text-sm text-brand-600 dark:text-brand-400 hover:underline">
            Open a project
          </Link>
        </div>
        <div className="flex items-center gap-3">
          <div className="h-2.5 flex-1 rounded-full bg-graphite-200 dark:bg-midnight-600 overflow-hidden">
            <div className={`h-full rounded-full ${
              (stats?.avg_quality_score || 0) >= 80 ? 'bg-success-500' :
              (stats?.avg_quality_score || 0) >= 60 ? 'bg-warning-500' : 'bg-danger-500'
            }`} style={{ width: `${stats?.avg_quality_score || 0}%` }} />
          </div>
          <span className="text-lg font-bold text-graphite-900 dark:text-white">
            {stats?.avg_quality_score || 0}<span className="text-sm text-graphite-500">/100</span>
          </span>
        </div>
        <p className="text-xs text-graphite-500 mt-2">
          Average heuristic quality score across stored requirements. Open a project for the full breakdown.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Recent projects */}
        <div className="lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="section-title mb-0">Recent Projects</h2>
            <Link to="/projects" className="text-sm text-brand-600 dark:text-brand-400 hover:underline flex items-center gap-1">
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          {(!projects || projects.length === 0) ? (
            <div className="card empty-state">
              <FolderKanban className="empty-state-icon" />
              <p className="empty-state-title">No projects yet</p>
              <p className="empty-state-desc mb-4">
                Create your first project to start analyzing requirements
              </p>
              <Link to="/projects/new" className="btn-primary">
                <Plus className="w-4 h-4" /> Create Project
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {projects.map((p: any) => (
                <Link
                  key={p.id}
                  to={`/projects/${p.id}`}
                  className="card-hover block"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-graphite-900 dark:text-white">
                        {p.name}
                      </h3>
                      {p.description && (
                        <p className="text-sm text-graphite-500 dark:text-graphite-400 mt-1 line-clamp-1">
                          {p.description}
                        </p>
                      )}
                      <p className="text-xs text-graphite-400 dark:text-graphite-500 mt-2">
                        {formatDate(p.updated_at || p.created_at)}
                      </p>
                    </div>
                    <div className="flex gap-3 text-xs text-graphite-500 dark:text-graphite-400">
                      <span className="flex items-center gap-1">
                        <FileText className="w-3.5 h-3.5" /> {p.document_count}
                      </span>
                      <span className="flex items-center gap-1">
                        <AlertTriangle className="w-3.5 h-3.5" /> {p.finding_count}
                      </span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Quick actions & activity */}
        <div className="space-y-6">
          <div>
            <h2 className="section-title">Quick Actions</h2>
            <div className="space-y-2">
              <Link to="/projects/new" className="card-hover flex items-center gap-3 p-4 block">
                <div className="w-10 h-10 rounded-lg bg-brand-500/10 flex items-center justify-center">
                  <Plus className="w-5 h-5 text-brand-500" />
                </div>
                <div>
                  <p className="font-medium text-graphite-900 dark:text-white">New Project</p>
                  <p className="text-xs text-graphite-500">Start a new analysis</p>
                </div>
              </Link>
              <Link to="/projects" className="card-hover flex items-center gap-3 p-4 block">
                <div className="w-10 h-10 rounded-lg bg-cyan-500/10 flex items-center justify-center">
                  <FolderKanban className="w-5 h-5 text-cyan-500" />
                </div>
                <div>
                  <p className="font-medium text-graphite-900 dark:text-white">Browse Projects</p>
                  <p className="text-xs text-graphite-500">View all projects</p>
                </div>
              </Link>
            </div>
          </div>

          <div>
            <h2 className="section-title">Capabilities</h2>
            <div className="space-y-2">
              {[
                { icon: FileText, label: 'Document Intelligence', desc: 'PDF, DOCX, TXT upload' },
                { icon: Zap, label: 'AI Extraction', desc: 'Structured requirements' },
                { icon: AlertTriangle, label: 'Ambiguity Detection', desc: 'Vague language flags' },
                { icon: GitGraph, label: 'Evidence Graph', desc: 'Interactive relationships' },
                { icon: BarChart3, label: 'Reports', desc: 'PDF export' },
              ].map((c) => (
                <div key={c.label} className="flex items-center gap-3 p-3 rounded-lg bg-white dark:bg-midnight-800 border border-graphite-200 dark:border-midnight-700">
                  <c.icon className="w-4 h-4 text-brand-500" />
                  <div>
                    <p className="text-sm font-medium text-graphite-900 dark:text-white">{c.label}</p>
                    <p className="text-xs text-graphite-500">{c.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
