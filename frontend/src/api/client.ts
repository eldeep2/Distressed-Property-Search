import type { FetchResponse, FilterState, Property, PropertyResponse } from '../types/property';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api';

function appendFilters(params: URLSearchParams, filters: FilterState): void {
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== '') {
      params.set(key, value);
    }
  });
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...init
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function getProperties(
  filters: FilterState,
  page: number,
  pageSize: number
): Promise<PropertyResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize)
  });
  appendFilters(params, filters);
  return request<PropertyResponse>(`${API_BASE}/properties?${params.toString()}`);
}

export async function fetchLatest(filters: FilterState): Promise<FetchResponse> {
  const body = {
    state: filters.state || null,
    distress_type: filters.distress_type || null,
    county: filters.county || null
  };
  return request<FetchResponse>(`${API_BASE}/fetch`, {
    method: 'POST',
    body: JSON.stringify(body)
  });
}

export async function enrichProperty(propertyId: string): Promise<Property> {
  return request<Property>(`${API_BASE}/property/${propertyId}/enrich`);
}
