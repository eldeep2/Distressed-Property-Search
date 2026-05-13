import { ExternalLink, Loader2, ShieldCheck } from 'lucide-react';
import type { Property } from '../types/property';
import { DistressBadge, formatSource } from './StatusBadge';

interface PropertyCardProps {
  property: Property;
  onEnrich: (id: string) => void;
  enriching: boolean;
}

export function PropertyCard({ property, onEnrich, enriching }: PropertyCardProps) {
  const amount = property.opening_bid ?? property.lien_amount;

  return (
    <article className="rounded border border-line bg-panel2/80 p-4 shadow-terminal">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h3 className="break-words text-sm font-semibold text-slate-100">{property.address}</h3>
          <p className="mt-1 text-xs uppercase text-slate-500">
            {property.county}, {property.state} - {formatSource(property.source)}
          </p>
        </div>
        <DistressBadge type={property.distress_type} />
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <Metric label={property.opening_bid !== null ? 'Opening Bid' : 'Lien Amount'} value={formatMoney(amount)} strong />
        <Metric label="Auction Date" value={formatDate(property.auction_date)} />
        <Metric label="Owner" value={property.owner_name ?? 'Not enriched'} />
        <Metric label="Zoning" value={property.zoning ?? 'Unknown'} />
        <Metric label="Assessed" value={formatMoney(property.assessed_value)} />
        <Metric label="Parcel" value={property.parcel_id ?? 'Unavailable'} />
      </dl>

      <div className="mt-4 flex flex-wrap gap-2">
        <SourceButton href={property.source_url} label="Property Info" />
        <SourceButton href={property.source_url_zola} label="Zoning Map" />
        <SourceButton href={property.source_url_acris} label="ACRIS Docs" />
        <button
          type="button"
          onClick={() => onEnrich(property.id)}
          disabled={enriching || property.state === 'NY'}
          title={property.state === 'NY' ? 'NYC source already includes owner fields when available' : undefined}
          className="inline-flex items-center gap-1.5 rounded border border-amber/45 px-3 py-2 text-xs font-semibold text-amber2 hover:bg-amber/10 disabled:cursor-not-allowed disabled:border-line disabled:text-slate-500"
        >
          {enriching ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ShieldCheck className="h-3.5 w-3.5" />}
          Enrich with Owner Data
        </button>
      </div>
    </article>
  );
}

function SourceButton({ href, label }: { href: string | null; label: string }) {
  if (!href) {
    return null;
  }
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1.5 rounded border border-line px-2.5 py-2 text-[11px] font-semibold text-slate-200 hover:border-amber/60 hover:text-amber2"
    >
      <ExternalLink className="h-3.5 w-3.5" />
      {label}
    </a>
  );
}

function Metric({ label, value, strong = false }: { label: string; value: string; strong?: boolean }) {
  return (
    <div>
      <dt className="text-[11px] uppercase text-slate-500">{label}</dt>
      <dd className={`mt-0.5 break-words ${strong ? 'font-mono text-amber2' : 'text-slate-300'}`}>{value}</dd>
    </div>
  );
}

export function formatMoney(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return 'N/A';
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0
  }).format(value);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return 'TBD';
  }
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  }).format(new Date(`${value}T12:00:00`));
}
