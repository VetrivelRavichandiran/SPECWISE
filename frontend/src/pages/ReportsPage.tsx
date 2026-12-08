import React from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { BarChart3, Download, FileText, Loader2, Calendar } from 'lucide-react';
import { reportsAPI, projectsAPI } from '../services/api';
import { formatDateTime } from '../lib/utils';

export default function ReportsPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const queryClient = useQueryClient();

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsAPI.get(projectId),
  });

  const { data: reports, isLoading } = useQuery({
    queryKey: ['reports', projectId],
    queryFn: () => reportsAPI.list(projectId),
  });

  const generateMutation = useMutation({
    mutationFn: (type: string) => reportsAPI.generate(projectId, type),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports', projectId] });
    },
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
    } catch (err) {
      alert('Download failed. Please try again.');
    }
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Reports</h1>
          <p className="text-graphite-500 dark:text-graphite-400 mt-1">
            Generate and download professional analysis reports
          </p>
        </div>
        <button
          onClick={() => generateMutation.mutate('full')}
          disabled={generateMutation.isPending}
          className="btn-primary gap-2"
        >
          {generateMutation.isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
          ) : (
            <><FileText className="w-4 h-4" /> Generate Report</>
          )}
        </button>
      </div>

      {generateMutation.isPending && (
        <div className="card mb-6 bg-brand-50 dark:bg-brand-900/20 border-brand-200 dark:border-brand-800">
          <div className="flex items-center gap-3">
            <Loader2 className="w-5 h-5 animate-spin text-brand-500" />
            <p className="text-sm text-brand-800 dark:text-brand-300">
              Generating PDF report from analysis results...
            </p>
          </div>
        </div>
      )}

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
            Generate a report to export your analysis results as a PDF
          </p>
          <button
            onClick={() => generateMutation.mutate('full')}
            disabled={generateMutation.isPending}
            className="btn-primary"
          >
            <FileText className="w-4 h-4" /> Generate First Report
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {reports.map((r: any) => (
            <div key={r.id} className="card hover:shadow-soft transition-all">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-brand-500/10 flex items-center justify-center">
                    <FileText className="w-5 h-5 text-brand-500" />
                  </div>
                  <div>
                    <h3 className="font-medium text-graphite-900 dark:text-white">
                      {r.title}
                    </h3>
                    <p className="text-xs text-graphite-500 flex items-center gap-1 mt-0.5">
                      <Calendar className="w-3 h-3" />
                      {formatDateTime(r.generated_at)}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => handleDownload(r.id)}
                  className="btn-secondary btn-sm gap-2"
                >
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
