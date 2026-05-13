import { AlertTriangle, Clock3, Map, Table2 } from 'lucide-react';
import { useState } from 'react';
import { FilterPanel } from './components/FilterPanel';
import { PropertyMap } from './components/PropertyMap';
import { PropertyTable } from './components/PropertyTable';
import { SourceStatusBadge } from './components/StatusBadge';
import { useProperties } from './hooks/useProperties';

type ViewMode = 'table' | 'map';

export default function App() {
  const [view, setView] = useState<ViewMode>('table');
  const {
    filters,
    setFilters,
    response,
    properties,
    statuses,
    page,
    totalPages,
    loading,
    fetchingLatest,
    error,
    enrichingId,
    hasSearched,
    search,
    fetchFresh,
    enrich
  } = useProperties();

  const cachedLabel = response.cached_at ? relativeCacheLabel(response.cached_at) : 'No cache loaded';

  return (
    <div className="min-h-screen bg-ink text-slate-100">
      <header className="border-b border-line bg-ink/95 px-4 py-3 shadow-terminal lg:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold tracking-normal text-slate-100">LandWatch</h1>
            <p className="mt-0.5 text-xs uppercase text-slate-500">Distressed Property Search</p>
          </div>
          <div className="flex items-center gap-2 border border-line bg-panel px-3 py-2 text-xs text-slate-400">
            <Clock3 className="h-4 w-4 text-amber2" />
            <span>{cachedLabel}</span>
          </div>
        </div>
      </header>

      <div className="grid min-h-[calc(100vh-73px)] lg:grid-cols-[18rem_minmax(0,1fr)]">
        <FilterPanel
          filters={filters}
          onChange={setFilters}
          onSearch={() => void search(1)}
          onFetchLatest={() => void fetchFresh()}
          loading={loading}
          fetchingLatest={fetchingLatest}
        />

        <main className="min-w-0 p-4 lg:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex border border-line bg-panel p-1">
              <button
                type="button"
                onClick={() => setView('table')}
                className={tabClass(view === 'table')}
              >
                <Table2 className="h-4 w-4" />
                Table View
              </button>
              <button
                type="button"
                onClick={() => setView('map')}
                className={tabClass(view === 'map')}
              >
                <Map className="h-4 w-4" />
                Map View
              </button>
            </div>

            <div className="font-mono text-xs uppercase text-slate-500">
              <span className="text-amber2">{response.total}</span> active records
            </div>
          </div>

          <div className="mb-4 flex flex-wrap items-center gap-2 border border-line bg-panel/80 px-3 py-2">
            {statuses.length > 0 ? (
              statuses.map((status) => <SourceStatusBadge key={status.name} status={status} />)
            ) : (
              <span className="text-xs text-slate-500">Source status appears after Search or Fetch Latest.</span>
            )}
          </div>

          {response.cached_at ? (
            <div className="mb-4 border border-emerald-400/25 bg-emerald-400/10 px-3 py-2 text-sm text-emerald-100">
              Served from cache - fetched {relativeTime(response.cached_at)}
            </div>
          ) : null}

          {error ? (
            <div className="mb-4 flex items-start gap-2 border border-redline/45 bg-redline/10 px-3 py-2 text-sm text-red-100">
              <AlertTriangle className="mt-0.5 h-4 w-4 flex-none" />
              <span className="break-words">{error}</span>
            </div>
          ) : null}

          {view === 'table' ? (
            <PropertyTable
              properties={properties}
              total={response.total}
              page={page}
              totalPages={totalPages}
              onPageChange={(nextPage) => void search(nextPage)}
              onEnrich={(id) => void enrich(id)}
              enrichingId={enrichingId}
              loading={loading}
              hasSearched={hasSearched}
            />
          ) : (
            <PropertyMap properties={properties} hasSearched={hasSearched} />
          )}
        </main>
      </div>
    </div>
  );
}

function tabClass(active: boolean): string {
  return [
    'inline-flex items-center gap-2 px-3 py-2 text-sm font-semibold transition',
    active ? 'bg-amber text-ink' : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100'
  ].join(' ');
}

function relativeCacheLabel(value: string): string {
  return `Last fetched ${new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  }).format(new Date(value))}`;
}

function relativeTime(value: string): string {
  const diffMs = Date.now() - new Date(value).getTime();
  const minutes = Math.max(0, Math.round(diffMs / 60000));
  if (minutes < 60) {
    return `${minutes}m ago`;
  }
  const hours = Math.round(minutes / 60);
  return `${hours}h ago`;
}
