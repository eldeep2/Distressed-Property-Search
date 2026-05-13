import { ChevronLeft, ChevronRight, ExternalLink, Loader2, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import type { Property } from '../types/property';
import { formatDate, formatMoney, PropertyCard } from './PropertyCard';
import { DistressBadge, formatSource } from './StatusBadge';

interface PropertyTableProps {
  properties: Property[];
  total: number;
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  onEnrich: (id: string) => void;
  enrichingId: string | null;
  loading: boolean;
  hasSearched: boolean;
}

export function PropertyTable({
  properties,
  total,
  page,
  totalPages,
  onPageChange,
  onEnrich,
  enrichingId,
  loading,
  hasSearched
}: PropertyTableProps) {
  if (!hasSearched) {
    return <EmptyState title="Run a search to populate the desk" detail="Search uses cache first; Fetch Latest bypasses it." />;
  }

  if (loading) {
    return (
      <div className="flex min-h-[420px] items-center justify-center border border-line bg-panel/70">
        <div className="flex items-center gap-3 font-mono text-sm text-amber2">
          <Loader2 className="h-5 w-5 animate-spin" />
          Loading source records
        </div>
      </div>
    );
  }

  if (properties.length === 0) {
    return <EmptyState title="No properties found for these filters" detail="Try another county, type, or wider bid range." />;
  }

  return (
    <section className="min-h-0">
      <div className="hidden overflow-hidden border border-line md:block">
        <table className="w-full border-collapse text-left text-sm">
          <thead className="bg-ink/70 text-xs uppercase text-slate-500">
            <tr>
              <Th>Address</Th>
              <Th>County</Th>
              <Th>Type</Th>
              <Th>Amount</Th>
              <Th>Auction</Th>
              <Th>Owner</Th>
              <Th>Actions</Th>
            </tr>
          </thead>
          <tbody>
            {properties.map((property) => {
              const amount = property.opening_bid ?? property.lien_amount;
              const enriching = enrichingId === property.id;
              return (
                <tr key={property.id} className="border-t border-line/80 bg-panel2/35 hover:bg-slate-800/45">
                  <Td>
                    <div className="max-w-[360px]">
                      <p className="break-words font-semibold text-slate-100">{property.address}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        {property.parcel_id ?? 'No parcel ID'} - {formatSource(property.source)}
                      </p>
                    </div>
                  </Td>
                  <Td>
                    <span className="rounded border border-line px-2 py-1 text-xs text-slate-300">
                      {property.county}, {property.state}
                    </span>
                  </Td>
                  <Td>
                    <DistressBadge type={property.distress_type} />
                  </Td>
                  <Td>
                    <span className="font-mono font-semibold text-amber2">{formatMoney(amount)}</span>
                  </Td>
                  <Td>{formatDate(property.auction_date)}</Td>
                  <Td>
                    <span className="line-clamp-2 text-slate-300">{property.owner_name ?? 'Not enriched'}</span>
                  </Td>
                  <Td>
                    <div className="flex items-center gap-2">
                      <a
                        href={property.source_url}
                        target="_blank"
                        rel="noreferrer"
                        title="View property information"
                        className="icon-button"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </a>
                      <button
                        type="button"
                        title="Enrich with owner data"
                        onClick={() => onEnrich(property.id)}
                        disabled={enriching || property.state === 'NY'}
                        className="icon-button disabled:cursor-not-allowed disabled:text-slate-600"
                      >
                        {enriching ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
                      </button>
                    </div>
                  </Td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="space-y-3 md:hidden">
        {properties.map((property) => (
          <PropertyCard
            key={property.id}
            property={property}
            onEnrich={onEnrich}
            enriching={enrichingId === property.id}
          />
        ))}
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border border-line bg-panel/70 px-3 py-2 text-sm text-slate-400">
        <span>
          <span className="font-mono text-slate-200">{total}</span> results
        </span>
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => onPageChange(page - 1)} disabled={page <= 1} className="pager-button">
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="font-mono text-xs text-slate-300">
            {page} / {totalPages}
          </span>
          <button
            type="button"
            onClick={() => onPageChange(page + 1)}
            disabled={page >= totalPages}
            className="pager-button"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </section>
  );
}

function Th({ children }: { children: ReactNode }) {
  return <th className="px-4 py-3 font-semibold">{children}</th>;
}

function Td({ children }: { children: ReactNode }) {
  return <td className="align-top px-4 py-3 text-slate-300">{children}</td>;
}

function EmptyState({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="flex min-h-[420px] flex-col items-center justify-center border border-line bg-panel/70 p-8 text-center">
      <p className="text-base font-semibold text-slate-200">{title}</p>
      <p className="mt-2 max-w-md text-sm text-slate-500">{detail}</p>
    </div>
  );
}
