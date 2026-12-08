import React, { useState, useRef } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import {
  FileText, Upload, Trash2, Plus, AlertTriangle, Shield,
  GitGraph, BarChart3, MessageSquare, Play, FileCheck, X,
  FolderOpen, Loader2, CheckCircle, XCircle
} from 'lucide-react';
import { projectsAPI, documentsAPI, analysisAPI } from '../services/api';
import { formatFileSize, formatDate } from '../lib/utils';

export default function ProjectWorkspace() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsAPI.get(projectId),
  });

  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ['documents', projectId],
    queryFn: () => documentsAPI.list(projectId),
  });

  const { data: latestSession } = useQuery({
    queryKey: ['latest-session', projectId],
    queryFn: () => analysisAPI.getLatest(projectId),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => documentsAPI.upload(projectId, file),
    onMutate: () => setUploading(true),
    onSuccess: () => {
      setUploading(false);
      queryClient.invalidateQueries({ queryKey: ['documents', projectId] });
    },
    onError: () => setUploading(false),
  });

  const deleteDocMutation = useMutation({
    mutationFn: (docId: number) => documentsAPI.delete(projectId, docId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents', projectId] }),
  });

  const analyzeMutation = useMutation({
    mutationFn: () => analysisAPI.run(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['latest-session', projectId] });
      queryClient.invalidateQueries({ queryKey: ['documents', projectId] });
    },
  });

  const handleFile = (file: File) => {
    const valid = ['pdf', 'docx', 'txt', 'md', 'markdown'];
    const ext = file.name.split('.').pop()?.toLowerCase() || '';
    if (!valid.includes(ext)) {
      alert(`File type .${ext} not supported. Use PDF, DOCX, TXT, or MD.`);
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      alert('File too large. Maximum 10MB.');
      return;
    }
    uploadMutation.mutate(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const navItems = [
    { to: `/projects/${projectId}`, icon: FileText, label: 'Requirements' },
    { to: `/projects/${projectId}/findings`, icon: AlertTriangle, label: 'Findings' },
    { to: `/projects/${projectId}/risks`, icon: Shield, label: 'Risks' },
    { to: `/projects/${projectId}/graph`, icon: GitGraph, label: 'Evidence Graph' },
    { to: `/projects/${projectId}/reports`, icon: BarChart3, label: 'Reports' },
    { to: `/projects/${projectId}/assistant`, icon: MessageSquare, label: 'AI Assistant' },
  ];

  const processedDocs = (documents || []).filter(d => d.status === 'processed');
  const needsAnalysis = processedDocs.length > 0 && !latestSession;
  const canAnalyze = processedDocs.length > 0;

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <div className="flex items-center gap-2 text-sm text-graphite-500 dark:text-graphite-400 mb-1">
            <Link to="/projects" className="hover:text-brand-500">Projects</Link>
            <span>/</span>
            <span className="text-graphite-700 dark:text-graphite-200">{project?.name}</span>
          </div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">{project?.name}</h1>
          {project?.description && (
            <p className="text-graphite-500 dark:text-graphite-400 mt-1">{project.description}</p>
          )}
        </div>
        <div className="flex items-center gap-3">
          {canAnalyze && (
            <button
              onClick={() => analyzeMutation.mutate()}
              disabled={analyzeMutation.isPending}
              className="btn-primary gap-2"
            >
              {analyzeMutation.isPending ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing...</>
              ) : (
                <><Play className="w-4 h-4" /> Run Analysis</>
              )}
            </button>
          )}
        </div>
      </div>

      {/* Analysis status banner */}
      {latestSession && (
        <div className="card mb-6 bg-brand-50 dark:bg-brand-900/20 border-brand-200 dark:border-brand-800">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <CheckCircle className="w-5 h-5 text-success-500" />
              <div>
                <p className="font-medium text-graphite-900 dark:text-white">Analysis Complete</p>
                <p className="text-sm text-graphite-500">
                  {latestSession.requirements_extracted} requirements • {latestSession.ambiguities_found} ambiguities •
                  {latestSession.contradictions_found} contradictions • {latestSession.missing_found} missing •
                  {latestSession.risks_identified} risks
                </p>
              </div>
            </div>
            <span className="text-xs text-graphite-400">{formatDate(latestSession.completed_at)}</span>
          </div>
        </div>
      )}

      {needsAnalysis && (
        <div className="card mb-6 bg-cyan-50 dark:bg-cyan-900/20 border-cyan-200 dark:border-cyan-800">
          <div className="flex items-center gap-3">
            <Play className="w-5 h-5 text-cyan-600 dark:text-cyan-400" />
            <p className="text-sm text-cyan-800 dark:text-cyan-300">
              {processedDocs.length} document(s) ready. Click "Run Analysis" to extract requirements and detect issues.
            </p>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-4 gap-6">
        {/* Left sidebar - Documents */}
        <div className="lg:col-span-1">
          <div className="card sticky top-24">
            <h3 className="section-title mb-4">Documents</h3>

            {/* Upload area */}
            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all mb-4 ${
                dragOver
                  ? 'border-brand-500 bg-brand-50 dark:bg-brand-900/20'
                  : 'border-graphite-300 dark:border-midnight-600 hover:border-brand-400'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt,.md,.markdown"
                className="hidden"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
                multiple
              />
              {uploading ? (
                <Loader2 className="w-8 h-8 animate-spin text-brand-500 mx-auto" />
              ) : (
                <>
                  <Upload className="w-8 h-8 text-graphite-400 mx-auto mb-2" />
                  <p className="text-sm font-medium text-graphite-700 dark:text-graphite-300">
                    Drop files or click to upload
                  </p>
                  <p className="text-xs text-graphite-400 mt-1">PDF, DOCX, TXT, MD • Max 10MB</p>
                </>
              )}
            </div>

            {/* Document list */}
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {docsLoading ? (
                <div className="text-center py-8 text-graphite-400">Loading...</div>
              ) : (documents || []).length === 0 ? (
                <p className="text-sm text-graphite-400 text-center py-4">No documents yet</p>
              ) : (
                (documents || []).map((doc: any) => (
                  <div
                    key={doc.id}
                    className="flex items-center gap-2 p-2.5 rounded-lg bg-surface-50 dark:bg-midnight-700/50 group"
                  >
                    <FileText className="w-4 h-4 text-graphite-400 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-graphite-700 dark:text-graphite-300 truncate">
                        {doc.original_filename}
                      </p>
                      <div className="flex items-center gap-1.5">
                        {doc.status === 'processed' ? (
                          <span className="badge-success text-[10px]">Processed</span>
                        ) : doc.status === 'failed' ? (
                          <span className="badge-danger text-[10px]">Failed</span>
                        ) : (
                          <span className="badge-neutral text-[10px]">{doc.status}</span>
                        )}
                        {doc.page_count && (
                          <span className="text-[10px] text-graphite-400">{doc.page_count}p</span>
                        )}
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        if (confirm('Delete this document?')) deleteDocMutation.mutate(doc.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-danger-100 dark:hover:bg-danger-900/30 text-danger-500"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Main content - Navigation tabs */}
        <div className="lg:col-span-3">
          <div className="flex gap-1 p-1 bg-surface-100 dark:bg-midnight-800 rounded-xl mb-6 overflow-x-auto">
            {navItems.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className="flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium whitespace-nowrap
                  text-graphite-600 dark:text-graphite-300
                  hover:bg-white dark:hover:bg-midnight-700
                  transition-all"
              >
                <item.icon className="w-4 h-4" />
                {item.label}
              </Link>
            ))}
          </div>

          <div className="card">
            <div className="text-center py-16">
              <GitGraph className="w-16 h-16 text-graphite-300 dark:text-midnight-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-graphite-700 dark:text-graphite-200 mb-2">
                Select a tab to view analysis
              </h3>
              <p className="text-sm text-graphite-500 dark:text-graphite-400 max-w-md mx-auto">
                Upload documents and run analysis to see requirements, findings, risks, and the evidence graph.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
