import { useEffect, useMemo, useState } from 'react';
import L from 'leaflet';
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet';
import type { Property } from '../types/property';
import { formatDate, formatMoney } from './PropertyCard';
import { DistressBadge } from './StatusBadge';

interface PropertyMapProps {
  properties: Property[];
  hasSearched: boolean;
}

interface MappedProperty extends Property {
  lat: number;
  lng: number;
}

const geocodeCache = new Map<string, { lat: number; lng: number }>();

const pinColors = {
  tax_lien: '#f05252',
  foreclosure: '#fb923c',
  state_surplus: '#55a7ff'
};

export function PropertyMap({ properties, hasSearched }: PropertyMapProps) {
  const [mapped, setMapped] = useState<MappedProperty[]>([]);
  const [geocoding, setGeocoding] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function resolveLocations() {
      setGeocoding(true);
      const locations: MappedProperty[] = [];
      for (const property of properties) {
        const direct = property.lat !== null && property.lng !== null
          ? { lat: property.lat, lng: property.lng }
          : await geocodeProperty(property);
        if (cancelled) {
          return;
        }
        if (direct) {
          locations.push({ ...property, lat: direct.lat, lng: direct.lng });
        }
      }
      setMapped(locations);
      setGeocoding(false);
    }

    void resolveLocations();
    return () => {
      cancelled = true;
    };
  }, [properties]);

  const center = useMemo<[number, number]>(() => {
    if (mapped.length > 0) {
      return [mapped[0].lat, mapped[0].lng];
    }
    return [40.965, -75.16];
  }, [mapped]);

  if (!hasSearched) {
    return <MapEmpty title="Run a search to draw pins" detail="Pins use listing coordinates when present, then Nominatim geocoding by address." />;
  }

  if (properties.length > 0 && mapped.length === 0 && geocoding) {
    return <MapEmpty title="Resolving listing locations" detail="Address lookups are cached in memory for this browser session." />;
  }

  if (properties.length === 0) {
    return <MapEmpty title="No properties to map" detail="Try another filter set or fetch latest data." />;
  }

  return (
    <div className="relative h-[620px] overflow-hidden border border-line bg-panel/70">
      <MapContainer center={center} zoom={8} scrollWheelZoom className="z-0">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {mapped.map((property) => (
          <Marker
            key={property.id}
            position={[property.lat, property.lng]}
            icon={pinIcon(pinColors[property.distress_type])}
          >
            <Popup>
              <div className="w-64">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-amber2">{formatMoney(property.opening_bid ?? property.lien_amount)}</span>
                  <DistressBadge type={property.distress_type} />
                </div>
                <p className="text-sm font-semibold text-slate-100">{property.address}</p>
                <p className="mt-1 text-xs text-slate-400">
                  {property.county}, {property.state} - {formatDate(property.auction_date)}
                </p>
                <a
                  href={property.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-3 inline-flex text-xs font-semibold text-amber2"
                >
                  Property Info
                </a>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
      {geocoding ? (
        <div className="absolute left-3 top-3 z-[500] border border-line bg-ink/85 px-3 py-2 font-mono text-xs text-amber2">
          Geocoding missing coordinates
        </div>
      ) : null}
    </div>
  );
}

async function geocodeProperty(property: Property): Promise<{ lat: number; lng: number } | null> {
  const query = [property.address, property.county, property.state].filter(Boolean).join(', ');
  const cached = geocodeCache.get(query.toLowerCase());
  if (cached) {
    return cached;
  }
  await delay(1000);
  const params = new URLSearchParams({ q: query, format: 'json', limit: '1' });
  try {
    const response = await fetch(`https://nominatim.openstreetmap.org/search?${params.toString()}`, {
      headers: { Accept: 'application/json' }
    });
    if (!response.ok) {
      return null;
    }
    const data = (await response.json()) as Array<{ lat: string; lon: string }>;
    const first = data[0];
    if (!first) {
      return null;
    }
    const mapped = { lat: Number(first.lat), lng: Number(first.lon) };
    geocodeCache.set(query.toLowerCase(), mapped);
    return mapped;
  } catch {
    return null;
  }
}

function delay(ms: number) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function pinIcon(color: string) {
  return L.divIcon({
    className: '',
    html: `<span class="property-pin" style="background:${color}"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    popupAnchor: [0, -10]
  });
}

function MapEmpty({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="flex h-[620px] flex-col items-center justify-center border border-line bg-panel/70 p-8 text-center">
      <p className="text-base font-semibold text-slate-200">{title}</p>
      <p className="mt-2 max-w-md text-sm text-slate-500">{detail}</p>
    </div>
  );
}
