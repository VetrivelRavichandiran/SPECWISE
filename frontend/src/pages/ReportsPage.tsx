import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  BarChart3, Download, FileText, Loader2, Calendar, Gauge,
  AlertTriangle, Network, CheckCircle2,
} from 'lucide-react';
import { reportsAPI, qualityAPI, projectsAPI } from '../services/api';
import { formatDateTime, qualityColor, cn } from '../lib/utils';

export default function ReportsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();
  const [error, setError] = useState('');

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsAPI.get(projectId),
  });

  const { data: reports, isLoading } = useQuery({
    queryKey: ['reports', projectId],
    queryFn: () => reportsAPI.list(projectId),
  });

  const { data: quality } = useQuery({
    queryKey: ['quality', projectId],
    queryFn: () => qualityAPI.get(projectId),
  });

  const generateMutation = useMutation({
    mutationFn: (type: string) => reportsAPI.generate(projectId, type),
    onSuccess: () => {
      setError('');
      queryClient.invalidateQueries({ queryKey: ['reports', projectId] });
    },
    onError: (err: any) => setError(err.message || 'Could not generate the report'),
  });

  const handleDownload = async (reportId: number) => {
    try {
      const blob = await reportsAPI.download(projectId, reportId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `specwise-report-${reportId}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Download failed. Please try again.');
    }
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Reports</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            Professional PDF reports built from the stored analysis of {project?.name || 'this project'}
          </p>
        </div>
        <button onClick={() => generateMutation.mutate('full')}
          disabled={generateMutation.isPending} className="btn-primary gap-2">
          {generateMutation.isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
          ) : (
            <><FileText className="w-4 h-4" /> Generate report</>
          )}
        </button>
      </div>

      {error && (
        <div className="card mb-4 bg-danger-50 dark:bg-danger-900/20 border-danger-300 dark:border-danger-800">
          <p className="text-sm text-danger-600 dark:text-danger-400">{error}</p>
        </div>
      )}

      {quality && quality.requirement_count > 0 && (
        <div className="grid sm:grid-cols-4 gap-3 mb-6">
          <div className="card p-4">
            <Gauge className="w-4 h-4 text-brand-500 mb-2" />
            <p className={cn('text-2xl font-bold', qualityColor(quality.project_score))}>
              {quality.project_score}
            </p>
            <p className="text-xs text-graphite-500">Quality score</p>
          </div>
          <div className="card p-4">
            <CheckCircle2 className="w-4 h-4 text-brand-500 mb-2" />
            <p className="text-2xl font-bold text-graphite-900 dark:text-white">
              {quality.requirement_count}
            </p>
            <p className="text-xs text-graphite-500">Requirements</p>
          </div>
          <div className="card p-4">
            <AlertTriangle className="w-4 h-4 text-warning-500 mb-2" />
            <p className="text-2xl font-bold text-warning-500">
              {quality.weaknesses?.length || 0}
            </p>
            <p className="text-xs text-graphite-500">Weakness areas</p>
          </div>
          <div className="card p-4">
            <Network className="w-4 h-4 text-cyan-500 mb-2" />
            <p className="text-2xl font-bold text-graphite-900 dark:text-white">
              {project?.finding_count || 0}
            </p>
            <p className="text-xs text-graphite-500">Findings in report</p>
          </div>
        </div>
      )}

      <div className="card mb-6">
        <h3 className="section-title">Report contents</h3>
        <div className="grid sm:grid-cols-2 gap-1 text-sm text-graphite-600 dark:text-graphite-400">
          {[
            'Project overview and executive summary',
            'Uploaded document information',
            'Requirement inventory and evidence',
            'Quality scores and weaknesses',
            'Ambiguity and incompleteness findings',
            'Contradiction and duplicate findings',
            'Dependency and relationship analysis',
            'Risk assessment and mitigations',
            'Evidence traceability',
            'Recommended corrections',
            'Outstanding issues',
            'Analysis limitations',
          ].map((item) => (
            <p key={item} className="flex items-center gap-2">
              <CheckCircle2 className="w-3.5 h-3.5 text-success-500" /> {item}
            </p>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array(3).fill(0).map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-5 w-48 rounded bg-graphite-200 dark:bg-midnight-600 mb-2" />
              <div className="h-4 w-32 rounded bg-graphite-200 dark:bg-midnight-600" />
            </div>
          ))}
        </div>
      ) : !reports || reports.length === 0 ? (
        <div className="card empty-state">
          <BarChart3 className="empty-state-icon" />
          <p className="empty-state-title">No reports yet</p>
          <p className="empty-state-desc mb-4">
            Upload a specification, run the analysis, then generate a report.
          </p>
          <button onClick={() => generateMutation.mutate('full')}
            disabled={generateMutation.isPending} className="btn-primary">
            <FileText className="w-4 h-4" /> Generate first report
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {reports.map((r: any) => (
            <div key={r.id} className="card hover:shadow-soft transition-all">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-brand-500/10 flex items-center justify-center flex-shrink-0">
                    <FileText className="w-5 h-5 text-brand-500" />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-medium text-graphite-900 dark:text-white truncate">{r.title}</h3>
                    <p className="text-xs text-graphite-500 flex items-center gap-1 mt-0.5">
                      <Calendar className="w-3 h-3" /> {formatDateTime(r.generated_at)}
                    </p>
                  </div>
                </div>
                <button onClick={() => handleDownload(r.id)} className="btn-secondary btn-sm gap-2">
                  <Download className="w-4 h-4" /> Download PDF
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
