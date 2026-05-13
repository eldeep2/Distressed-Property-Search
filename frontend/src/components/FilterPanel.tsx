import { Database, RefreshCw, Search } from 'lucide-react';
import type { ReactNode } from 'react';
import type { FilterState } from '../types/property';

interface FilterPanelProps {
  filters: FilterState;
  onChange: (filters: FilterState) => void;
  onSearch: () => void;
  onFetchLatest: () => void;
  loading: boolean;
  fetchingLatest: boolean;
}

const countyOptions: Record<string, string[]> = {
  NY: ['New York', 'Kings', 'Queens', 'Bronx', 'Richmond'],
  NJ: ['Atlantic', 'Bergen', 'Camden', 'Essex', 'Hudson', 'Mercer', 'Middlesex', 'Monmouth', 'Ocean'],
  PA: ['Monroe', 'Pike', 'Wayne']
};

export function FilterPanel({
  filters,
  onChange,
  onSearch,
  onFetchLatest,
  loading,
  fetchingLatest
}: FilterPanelProps) {
  const counties = filters.state ? countyOptions[filters.state] ?? [] : [];

  function update<K extends keyof FilterState>(key: K, value: FilterState[K]) {
    const next = {
      ...filters,
      [key]: value
    };
    if (key === 'state') {
      next.county = '';
    }
    onChange(next);
  }

  return (
    <aside className="border-r border-line bg-panel/96 p-4 lg:w-72">
      <div className="mb-5 flex items-center gap-2 border-b border-line pb-4">
        <div className="flex h-9 w-9 items-center justify-center rounded border border-amber/45 bg-amber/10 text-amber2">
          <Database className="h-4 w-4" />
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">Acquisition Desk</p>
          <p className="font-mono text-sm text-slate-200">NY | NJ | PA</p>
        </div>
      </div>

      <div className="space-y-4">
        <Field label="State">
          <select
            value={filters.state}
            onChange={(event) => update('state', event.target.value as FilterState['state'])}
            className="control"
          >
            <option value="">All states</option>
            <option value="NY">New York</option>
            <option value="NJ">New Jersey</option>
            <option value="PA">Pennsylvania</option>
          </select>
        </Field>

        <Field label="Type">
          <select
            value={filters.distress_type}
            onChange={(event) => update('distress_type', event.target.value as FilterState['distress_type'])}
            className="control"
          >
            <option value="">All types</option>
            <option value="tax_lien">Tax lien</option>
            <option value="foreclosure">Foreclosure</option>
            <option value="state_surplus">State surplus</option>
          </select>
        </Field>

        <Field label="County">
          <input
            value={filters.county}
            onChange={(event) => update('county', event.target.value)}
            list="county-options"
            placeholder={counties.length ? 'Choose or type county' : 'Any county'}
            className="control"
          />
          <datalist id="county-options">
            {counties.map((county) => (
              <option key={county} value={county} />
            ))}
          </datalist>
        </Field>

        <div className="grid grid-cols-2 gap-3">
          <Field label="Min Bid">
            <input
              value={filters.min_bid}
              onChange={(event) => update('min_bid', event.target.value)}
              inputMode="decimal"
              placeholder="0"
              className="control font-mono"
            />
          </Field>
          <Field label="Max Bid">
            <input
              value={filters.max_bid}
              onChange={(event) => update('max_bid', event.target.value)}
              inputMode="decimal"
              placeholder="250000"
              className="control font-mono"
            />
          </Field>
        </div>

        <div className="space-y-2 pt-2">
          <button
            type="button"
            onClick={onSearch}
            disabled={loading}
            className="action-primary"
          >
            <Search className="h-4 w-4" />
            <span>{loading && !fetchingLatest ? 'Searching' : 'Search'}</span>
          </button>
          <button
            type="button"
            onClick={onFetchLatest}
            disabled={loading}
            className="action-secondary"
          >
            <RefreshCw className={`h-4 w-4 ${fetchingLatest ? 'animate-spin' : ''}`} />
            <span>{fetchingLatest ? 'Fetching' : 'Fetch Latest'}</span>
          </button>
        </div>
      </div>
    </aside>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-semibold uppercase text-slate-500">{label}</span>
      {children}
    </label>
  );
}
