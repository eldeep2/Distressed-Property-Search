import { useCallback, useMemo, useState } from 'react';
import { enrichProperty, fetchLatest, getProperties } from '../api/client';
import type { FilterState, Property, PropertyResponse, SourceStatus } from '../types/property';

const initialFilters: FilterState = {
  state: '',
  distress_type: '',
  county: '',
  min_bid: '',
  max_bid: ''
};

const emptyResponse: PropertyResponse = {
  total: 0,
  page: 1,
  page_size: 25,
  cached_at: null,
  sources_status: [],
  results: []
};

export function useProperties() {
  const [filters, setFilters] = useState<FilterState>(initialFilters);
  const [response, setResponse] = useState<PropertyResponse>(emptyResponse);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(25);
  const [loading, setLoading] = useState(false);
  const [fetchingLatest, setFetchingLatest] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enrichingId, setEnrichingId] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  const search = useCallback(
    async (nextPage = 1) => {
      setLoading(true);
      setError(null);
      try {
        const data = await getProperties(filters, nextPage, pageSize);
        setResponse(data);
        setPage(data.page);
        setHasSearched(true);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load properties');
      } finally {
        setLoading(false);
      }
    },
    [filters, pageSize]
  );

  const fetchFresh = useCallback(async () => {
    setFetchingLatest(true);
    setLoading(true);
    setError(null);
    try {
      await fetchLatest(filters);
      const data = await getProperties(filters, 1, pageSize);
      setResponse(data);
      setPage(1);
      setHasSearched(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch latest properties');
    } finally {
      setFetchingLatest(false);
      setLoading(false);
    }
  }, [filters, pageSize]);

  const enrich = useCallback(async (propertyId: string) => {
    setEnrichingId(propertyId);
    setError(null);
    try {
      const enriched = await enrichProperty(propertyId);
      setResponse((current) => ({
        ...current,
        results: current.results.map((property) => (property.id === propertyId ? enriched : property))
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Owner enrichment is unavailable');
    } finally {
      setEnrichingId(null);
    }
  }, []);

  const statuses: SourceStatus[] = response.sources_status;
  const properties: Property[] = response.results;
  const totalPages = useMemo(
    () => Math.max(1, Math.ceil(response.total / response.page_size)),
    [response.page_size, response.total]
  );

  return {
    filters,
    setFilters,
    response,
    properties,
    statuses,
    page,
    pageSize,
    totalPages,
    loading,
    fetchingLatest,
    error,
    enrichingId,
    hasSearched,
    search,
    fetchFresh,
    enrich
  };
}
