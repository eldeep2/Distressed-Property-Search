export type DistressType = 'tax_lien' | 'foreclosure' | 'state_surplus';
export type SourceName = 'nyc_open_data' | 'civicsource' | 'pa_county' | 'regrid';
export type SourceStatusValue = 'success' | 'warning' | 'error' | 'skipped';

export interface Property {
  id: string;
  parcel_id: string | null;
  address: string;
  city: string | null;
  county: string;
  state: 'NY' | 'NJ' | 'PA';
  zip_code: string | null;
  distress_type: DistressType;
  source: SourceName;
  opening_bid: number | null;
  assessed_value: number | null;
  lien_amount: number | null;
  owner_name: string | null;
  zoning: string | null;
  auction_date: string | null;
  source_url: string;
  source_url_zola: string | null;
  source_url_acris: string | null;
  lat: number | null;
  lng: number | null;
  fetched_at: string;
}

export interface SourceStatus {
  name: SourceName;
  status: SourceStatusValue;
  count: number;
  error?: string | null;
}

export interface PropertyResponse {
  total: number;
  page: number;
  page_size: number;
  cached_at: string | null;
  sources_status: SourceStatus[];
  results: Property[];
}

export interface FetchResponse {
  fetched: number;
  sources: SourceStatus[];
}

export interface FilterState {
  state: '' | 'NY' | 'NJ' | 'PA';
  distress_type: '' | DistressType;
  county: string;
  min_bid: string;
  max_bid: string;
}
