import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatDateTime(dateStr: string | null | undefined): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function getSeverityColor(severity: string): string {
  switch (severity) {
    case 'critical':
      return 'badge-danger';
    case 'high':
      return 'badge-warning';
    case 'medium':
      return 'badge-brand';
    case 'low':
      return 'badge-neutral';
    default:
      return 'badge-neutral';
  }
}

export function getCategoryColor(category: string): string {
  const colors: Record<string, string> = {
    functional: 'badge-brand',
    'non-functional': 'badge-neutral',
    performance: 'badge-brand',
    security: 'badge-danger',
    reliability: 'badge-warning',
    usability: 'badge-success',
    technical: 'badge-neutral',
    business: 'badge-brand',
    compliance: 'badge-warning',
  };
  return colors[category] || 'badge-neutral';
}

export function getPriorityLabel(priority: string): string {
  const labels: Record<string, string> = {
    p1: 'Critical',
    p2: 'High',
    p3: 'Medium',
    p4: 'Low',
  };
  return labels[priority] || priority;
}

export function getFindingTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    ambiguity: 'Ambiguity',
    contradiction: 'Contradiction',
    missing: 'Missing',
  };
  return labels[type] || type;
}

export function getFindingTypeColor(type: string): string {
  switch (type) {
    case 'ambiguity':
      return 'badge-warning';
    case 'contradiction':
      return 'badge-danger';
    case 'missing':
      return 'badge-brand';
    default:
      return 'badge-neutral';
  }
}

export function getStatusColor(status: string): string {
  switch (status) {
    case 'resolved':
    case 'mitigated':
    case 'accepted':
    case 'closed':
      return 'badge-success';
    case 'under_review':
      return 'badge-warning';
    case 'dismissed':
      return 'badge-neutral';
    default:
      return 'badge-danger';
  }
}

export function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    open: 'Open',
    under_review: 'Under review',
    resolved: 'Resolved',
    dismissed: 'Dismissed',
    mitigated: 'Mitigated',
    accepted: 'Accepted',
    closed: 'Closed',
  };
  return labels[status] || status;
}

export function getRelationshipLabel(type: string): string {
  const labels: Record<string, string> = {
    depends_on: 'Depends on',
    implements: 'Implements',
    conflicts_with: 'Conflicts with',
    duplicates: 'Duplicates',
    supports: 'Supports',
    refines: 'Refines',
    impacts: 'Impacts',
    derived_from: 'Derived from',
    indicates: 'Indicates',
    causes: 'Causes',
  };
  return labels[type] || type.replace(/_/g, ' ');
}

export function qualityColor(score: number): string {
  if (score >= 80) return 'text-success-500';
  if (score >= 60) return 'text-warning-500';
  return 'text-danger-500';
}

export function qualityBarColor(score: number): string {
  if (score >= 80) return 'bg-success-500';
  if (score >= 60) return 'bg-warning-500';
  return 'bg-danger-500';
}

export function truncate(text: string, length: number): string {
  if (text.length <= length) return text;
  return text.slice(0, length) + '...';
}
