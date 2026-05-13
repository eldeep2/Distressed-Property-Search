import { AlertTriangle, CheckCircle2, CircleDashed, XCircle } from 'lucide-react';
import type { DistressType, SourceStatus } from '../types/property';

const distressClasses: Record<DistressType, string> = {
  tax_lien: 'border-redline/50 bg-redline/15 text-red-200',
  foreclosure: 'border-orange-400/50 bg-orange-400/15 text-orange-100',
  state_surplus: 'border-surplus/50 bg-surplus/15 text-blue-100'
};

const distressLabels: Record<DistressType, string> = {
  tax_lien: 'Tax lien',
  foreclosure: 'Foreclosure',
  state_surplus: 'State surplus'
};

export function DistressBadge({ type }: { type: DistressType }) {
  return (
    <span className={`inline-flex items-center rounded border px-2 py-1 text-xs font-semibold ${distressClasses[type]}`}>
      {distressLabels[type]}
    </span>
  );
}

export function SourceStatusBadge({ status }: { status: SourceStatus }) {
  const iconClasses = 'h-3.5 w-3.5';
  const icon =
    status.status === 'success' ? (
      <CheckCircle2 className={iconClasses} />
    ) : status.status === 'warning' ? (
      <AlertTriangle className={iconClasses} />
    ) : status.status === 'error' ? (
      <XCircle className={iconClasses} />
    ) : (
      <CircleDashed className={iconClasses} />
    );

  const tone =
    status.status === 'success'
      ? 'border-emerald-400/40 text-emerald-200'
      : status.status === 'warning'
        ? 'border-amber/50 text-amber2'
        : status.status === 'error'
          ? 'border-redline/50 text-red-200'
          : 'border-line text-slate-400';

  return (
    <span
      title={status.error ?? undefined}
      className={`inline-flex items-center gap-1.5 rounded border bg-ink/40 px-2.5 py-1 text-xs ${tone}`}
    >
      {icon}
      <span className="font-medium">{formatSource(status.name)}</span>
      <span className="font-mono text-[11px] text-slate-400">{status.count}</span>
    </span>
  );
}

export function formatSource(source: string): string {
  const labels: Record<string, string> = {
    nyc_open_data: 'NYC',
    civicsource: 'CivicSource',
    pa_county: 'PA County',
    regrid: 'Regrid'
  };
  return labels[source] ?? source;
}
