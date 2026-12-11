import React, { useRef, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  FileText, Upload, Trash2, AlertTriangle, Shield, GitGraph,
  BarChart3, MessageSquare, Play, Loader2, CheckCircle, X,
  RefreshCw, Eye, Gauge, Network, GitCompare,
} from 'lucide-react';
import { projectsAPI, documentsAPI, analysisAPI, qualityAPI } from '../services/api';
import { formatDate, qualityColor, cn } from '../lib/utils';

export default function ProjectWorkspace() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const [analysisError, setAnalysisError] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState<any | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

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

  const { data: quality } = useQuery({
    queryKey: ['quality', projectId],
    queryFn: () => qualityAPI.get(projectId),
  });

  const invalidateAll = () => {
    ['documents', 'latest-session', 'quality', 'requirements', 'findings',
      'findings-summary', 'risks', 'risk-matrix', 'risks-summary', 'graph',
      'relationships', 'relationship-summary', 'project', 'dashboard', 'reports']
      .forEach((key) => queryClient.invalidateQueries({ queryKey: [key, projectId] }));
    queryClient.invalidateQueries({ queryKey: ['projects'] });
    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
  };

  const uploadMutation = useMutation({
    mutationFn: (file: File) => documentsAPI.upload(projectId, file),
    onSuccess: () => {
      setUploadError('');
      queryClient.invalidateQueries({ queryKey: ['documents', projectId] });
      queryClient.invalidateQueries({ queryKey: ['project', projectId] });
    },
    onError: (err: any) => setUploadError(err.message || 'Upload failed'),
  });

  const reprocessMutation = useMutation({
    mutationFn: (docId: number) => documentsAPI.reprocess(projectId, docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', projectId] });
      setUploadError('');
    },
    onError: (err: any) => setUploadError(err.message || 'Reprocessing failed'),
  });

  const deleteDocMutation = useMutation({
    mutationFn: (docId: number) => documentsAPI.delete(projectId, docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', projectId] });
      queryClient.invalidateQueries({ queryKey: ['project', projectId] });
    },
  });

  const analyzeMutation = useMutation({
    mutationFn: () => analysisAPI.run(projectId),
    onSuccess: () => {
      setAnalysisError('');
      invalidateAll();
    },
    onError: (err: any) => setAnalysisError(err.message || 'Analysis failed'),
  });

  const handleFiles = async (files: FileList | File[]) => {
    const valid = ['pdf', 'docx', 'txt', 'md', 'markdown'];
    setUploadError('');
    for (const file of Array.from(files)) {
      const ext = file.name.split('.').pop()?.toLowerCase() || '';
      if (!valid.includes(ext)) {
        setUploadError(`File type .${ext} is not supported. Use PDF, DOCX, TXT or MD.`);
        continue;
      }
      if (file.size > 10 * 1024 * 1024) {
        setUploadError('File too large. Maximum 10MB.');
        continue;
      }
      setUploading(true);
      try {
        await uploadMutation.mutateAsync(file);
      } catch {
        // The mutation reports the error through onError.
      } finally {
        setUploading(false);
      }
    }
  };

  const viewText = async (docId: number) => {
    setPreviewLoading(true);
    setPreview({ id: docId });
    try {
      const text = await documentsAPI.getText(projectId, docId);
      setPreview({ id: docId, ...text });
    } catch (err: any) {
      setPreview({ id: docId, text: '', error: err.message || 'Could not load the text.' });
    } finally {
      setPreviewLoading(false);
    }
  };

  const processedDocs = (documents || []).filter((d: any) => d.status === 'processed');
  const canAnalyze = processedDocs.length > 0;
  const hasSession = latestSession && latestSession.status !== 'never_analyzed';

  const navItems = [
    { to: '/projects/' + projectId + '/requirements', icon: FileText, label: 'Requirements' },
    { to: `/projects/${projectId}/findings`, icon: AlertTriangle, label: 'Findings' },
    { to: `/projects/${projectId}/conflicts`, icon: Network, label: 'Conflicts' },
    { to: `/projects/${projectId}/quality`, icon: Gauge, label: 'Quality' },
    { to: `/projects/${projectId}/risks`, icon: Shield, label: 'Risks' },
    { to: `/projects/${projectId}/graph`, icon: GitGraph, label: 'Evidence Graph' },
    { to: `/projects/${projectId}/compare`, icon: GitCompare, label: 'Compare' },
    { to: `/projects/${projectId}/reports`, icon: BarChart3, label: 'Reports' },
    { to: `/projects/${projectId}/assistant`, icon: MessageSquare, label: 'Assistant' },
  ];

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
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
        <button onClick={() => analyzeMutation.mutate()} disabled={!canAnalyze || analyzeMutation.isPending}
          className="btn-primary gap-2">
          {analyzeMutation.isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing...</>
          ) : (
            <><Play className="w-4 h-4" /> Run analysis</>
          )}
        </button>
      </div>

      {analysisError && (
        <div className="card mb-6 bg-danger-50 dark:bg-danger-900/20 border-danger-300 dark:border-danger-800">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-danger-500 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-danger-700 dark:text-danger-400">{analysisError}</p>
          </div>
        </div>
      )}

      {hasSession && (
        <div className="card mb-6 bg-brand-50 dark:bg-brand-900/20 border-brand-200 dark:border-brand-800">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <CheckCircle className="w-5 h-5 text-success-500" />
              <div>
                <p className="font-medium text-graphite-900 dark:text-white">
                  Analysis {latestSession.status === 'completed' ? 'complete' : latestSession.status}
                </p>
                <p className="text-sm text-graphite-500">
                  {latestSession.requirements_extracted} requirements · {latestSession.ambiguities_found} ambiguities ·{' '}
                  {latestSession.contradictions_found} conflicts/duplicates · {latestSession.missing_found} missing ·{' '}
                  {latestSession.dependencies_found} dependencies · {latestSession.risks_identified} risks
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              {quality && quality.requirement_count > 0 && (
                <span className={cn('text-lg font-bold', qualityColor(quality.project_score))}>
                  {quality.project_score}/100
                </span>
              )}
              <span className="text-xs text-graphite-400">
                {formatDate(latestSession.completed_at)}
              </span>
            </div>
          </div>
        </div>
      )}

      {canAnalyze && !hasSession && (
        <div className="card mb-6 bg-cyan-50 dark:bg-cyan-900/20 border-cyan-200 dark:border-cyan-800">
          <div className="flex items-center gap-3">
            <Play className="w-5 h-5 text-cyan-600 dark:text-cyan-400" />
            <p className="text-sm text-cyan-800 dark:text-cyan-300">
              {processedDocs.length} document(s) ready. Run the analysis to extract requirements,
              link evidence, score quality and detect conflicts.
            </p>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1">
          <div className="card lg:sticky lg:top-24">
            <h3 className="section-title mb-4">Documents</h3>

            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                if (e.dataTransfer.files.length) handleFiles(e.dataTransfer.files);
              }}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all mb-4 ${
                dragOver
                  ? 'border-brand-500 bg-brand-50 dark:bg-brand-900/20'
                  : 'border-graphite-300 dark:border-midnight-600 hover:border-brand-400'
              }`}
            >
              <input ref={fileInputRef} type="file" accept=".pdf,.docx,.txt,.md,.markdown"
                className="hidden" multiple
                onChange={(e) => e.target.files && handleFiles(e.target.files)} />
              {uploading ? (
                <Loader2 className="w-8 h-8 animate-spin text-brand-500 mx-auto" />
              ) : (
                <>
                  <Upload className="w-8 h-8 text-graphite-400 mx-auto mb-2" />
                  <p className="text-sm font-medium text-graphite-700 dark:text-graphite-300">
                    Drop files or click to upload
                  </p>
                  <p className="text-xs text-graphite-400 mt-1">PDF, DOCX, TXT, MD · Max 10MB</p>
                </>
              )}
            </div>

            {uploadError && (
              <p className="text-xs text-danger-500 mb-3">{uploadError}</p>
            )}

            <div className="space-y-2 max-h-96 overflow-y-auto">
              {docsLoading ? (
                <div className="text-center py-8 text-graphite-400">Loading...</div>
              ) : (documents || []).length === 0 ? (
                <p className="text-sm text-graphite-400 text-center py-4">No documents yet</p>
              ) : (
                (documents || []).map((doc: any) => (
                  <div key={doc.id} className="p-2.5 rounded-lg bg-surface-50 dark:bg-midnight-700/50 group">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-graphite-400 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-medium text-graphite-700 dark:text-graphite-300 truncate">
                          {doc.original_filename}
                        </p>
                        <div className="flex items-center gap-1.5 flex-wrap">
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
                          <span className="text-[10px] text-graphite-400">v{doc.version || 1}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-0.5">
                        <button onClick={() => viewText(doc.id)} title="View extracted text"
                          className="p-1 rounded hover:bg-surface-200 dark:hover:bg-midnight-600 text-graphite-400">
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => reprocessMutation.mutate(doc.id)} title="Reprocess document"
                          className="p-1 rounded hover:bg-surface-200 dark:hover:bg-midnight-600 text-graphite-400">
                          <RefreshCw className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => {
                            if (confirm('Delete this document and its extracted text?')) {
                              deleteDocMutation.mutate(doc.id);
                            }
                          }}
                          title="Delete document"
                          className="p-1 rounded hover:bg-danger-100 dark:hover:bg-danger-900/30 text-danger-500">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    {doc.error_message && (
                      <p className="text-[10px] text-danger-500 mt-1">{doc.error_message}</p>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        <div className="lg:col-span-3">
          <div className="flex gap-1 p-1 bg-surface-100 dark:bg-midnight-800 rounded-xl mb-6 overflow-x-auto">
            {navItems.map((item) => (
              <Link key={item.to} to={item.to}
                className="flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm font-medium whitespace-nowrap
                  text-graphite-600 dark:text-graphite-300
                  hover:bg-white dark:hover:bg-midnight-700 transition-all">
                <item.icon className="w-4 h-4" />
                {item.label}
              </Link>
            ))}
          </div>

          <div className="card">
            <h2 className="section-title">Analysis snapshot</h2>
            {hasSession ? (
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {[
                  { label: 'Requirements', value: latestSession.requirements_extracted, to: 'requirements' },
                  { label: 'Ambiguities', value: latestSession.ambiguities_found, to: 'findings' },
                  { label: 'Conflicts & duplicates', value: latestSession.contradictions_found, to: 'conflicts' },
                  { label: 'Missing / incomplete', value: latestSession.missing_found, to: 'findings' },
                  { label: 'Dependencies', value: latestSession.dependencies_found, to: 'conflicts' },
                  { label: 'Risks', value: latestSession.risks_identified, to: 'risks' },
                ].map((item) => (
                  <Link key={item.label} to={`/projects/${projectId}/${item.to}`}
                    className="p-4 rounded-lg bg-surface-50 dark:bg-midnight-700/50 hover:bg-surface-100 dark:hover:bg-midnight-700">
                    <p className="text-2xl font-bold text-graphite-900 dark:text-white">{item.value}</p>
                    <p className="text-xs text-graphite-500">{item.label}</p>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="text-center py-12">
                <GitGraph className="w-14 h-14 text-graphite-300 dark:text-midnight-600 mx-auto mb-4" />
                <p className="text-graphite-600 dark:text-graphite-300 font-medium mb-1">
                  {canAnalyze ? 'Documents are ready for analysis' : 'Upload a specification to begin'}
                </p>
                <p className="text-sm text-graphite-500 max-w-md mx-auto">
                  {canAnalyze
                    ? 'Run the analysis to extract requirements, link evidence, score quality and detect conflicts.'
                    : 'Supported formats: PDF, DOCX, TXT and Markdown. The analysis links every requirement to its source.'}
                </p>
              </div>
            )}
          </div>

          {uploadError === '' && analysisError === '' && analyzeMutation.isSuccess && (
            <div className="card mt-4 bg-success-50 dark:bg-success-900/20 border-success-200 dark:border-success-800">
              <p className="text-sm text-success-700 dark:text-success-400">
                Analysis completed. Open Requirements, Findings or Conflicts to review the results.
              </p>
            </div>
          )}
        </div>
      </div>

      {preview && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4"
          onClick={() => setPreview(null)}>
          <div className="bg-white dark:bg-midnight-800 rounded-xl max-w-3xl w-full max-h-[80vh] flex flex-col"
            onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4 border-b border-graphite-200 dark:border-midnight-700">
              <h3 className="font-semibold text-graphite-900 dark:text-white">Extracted document text</h3>
              <button onClick={() => setPreview(null)} className="btn-ghost btn-sm" aria-label="Close preview">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-4 overflow-y-auto">
              {previewLoading ? (
                <div className="flex items-center gap-2 text-graphite-500">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading text...
                </div>
              ) : preview.error ? (
                <p className="text-sm text-danger-500">{preview.error}</p>
              ) : (
                <pre className="text-xs whitespace-pre-wrap text-graphite-700 dark:text-graphite-300 font-mono">
                  {preview.text || 'No text was extracted.'}
                </pre>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
