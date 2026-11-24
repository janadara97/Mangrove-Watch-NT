import { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
// MapLibre draws the map with a helper "worker" script. Tell it where Vite put
// that file, or the base map shows but the mangrove layers never appear.
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import { EMPTY_FC } from '../lib/api.js';
import { addPatterns, COLORS } from '../lib/patterns.js';
import { ha, MINUS } from '../lib/format.js';

maplibregl.setWorkerUrl(workerUrl);

// East Arm, Darwin Harbour
const CENTER = [130.905, -12.505];
const ZOOM = 12.3;

// Both base maps live in one style; switching just toggles visibility,
// so the data layers are never removed.
// Check each tile provider's usage terms before deploying publicly.
const BASE_STYLE = {
  version: 8,
  sources: {
    osm: {
      type: 'raster',
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      tileSize: 256,
      maxzoom: 19,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    },
    satellite: {
      type: 'raster',
      tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
      tileSize: 256,
      maxzoom: 19,
      attribution: 'Imagery © Esri, Maxar, Earthstar Geographics',
    },
  },
  layers: [
    { id: 'base-osm', type: 'raster', source: 'osm' },
    { id: 'base-satellite', type: 'raster', source: 'satellite', layout: { visibility: 'none' } },
  ],
};

const MANGROVE_LAYERS = ['mangrove-fill', 'mangrove-line'];
const CHANGE_LAYERS = ['change-gain', 'change-loss', 'change-line'];
const CLICKABLE = ['change-gain', 'change-loss', 'mangrove-fill'];

export default function MapView({ mangroves, change, showMangroves, showChange, basemap, year, prevYear }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const popupRef = useRef(null);
  const yearsRef = useRef({ year, prevYear });
  const [loaded, setLoaded] = useState(false);

  // Keep the years up to date for the click popup (refs are updated in effects, not during render)
  useEffect(() => {
    yearsRef.current = { year, prevYear };
  }, [year, prevYear]);

  // Create the map once.
  useEffect(() => {
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: BASE_STYLE,
      center: CENTER,
      zoom: ZOOM,
      attributionControl: false,
    });
    mapRef.current = map;

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(
      // compact left unset: full text on wide maps, an (i) button on narrow ones
      new maplibregl.AttributionControl({ customAttribution: 'Contains modified Copernicus Sentinel data' }),
      'bottom-right'
    );
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');

    map.on('load', () => {
      addPatterns(map);

      map.addSource('mangroves', { type: 'geojson', data: EMPTY_FC });
      map.addSource('change', { type: 'geojson', data: EMPTY_FC });

      map.addLayer({
        id: 'mangrove-fill',
        type: 'fill',
        source: 'mangroves',
        paint: { 'fill-color': COLORS.mangroveFill, 'fill-opacity': 0.5 },
      });
      map.addLayer({
        id: 'mangrove-line',
        type: 'line',
        source: 'mangroves',
        paint: { 'line-color': COLORS.mangroveLine, 'line-width': 1.2 },
      });
      map.addLayer({
        id: 'change-gain',
        type: 'fill',
        source: 'change',
        filter: ['==', ['get', 'type'], 'gain'],
        paint: { 'fill-pattern': 'gain-pattern', 'fill-opacity': 0.95 },
      });
      map.addLayer({
        id: 'change-loss',
        type: 'fill',
        source: 'change',
        filter: ['==', ['get', 'type'], 'loss'],
        paint: { 'fill-pattern': 'loss-pattern', 'fill-opacity': 0.95 },
      });
      map.addLayer({
        id: 'change-line',
        type: 'line',
        source: 'change',
        paint: {
          'line-color': ['match', ['get', 'type'], 'gain', COLORS.gainLine, COLORS.lossLine],
          'line-width': 1.2,
        },
      });

      setLoaded(true);
    });

    // Popup on click. Change polygons sit on top, so they win.
    map.on('click', (e) => {
      const layers = CLICKABLE.filter((id) => map.getLayer(id) && map.getLayoutProperty(id, 'visibility') !== 'none');
      const [feature] = map.queryRenderedFeatures(e.point, { layers });
      if (!feature) return;
      popupRef.current?.remove();
      popupRef.current = new maplibregl.Popup({ maxWidth: '260px', offset: 8 })
        .setLngLat(e.lngLat)
        .setDOMContent(popupContent(feature, yearsRef.current))
        .addTo(map);
    });

    for (const id of CLICKABLE) {
      map.on('mouseenter', id, () => (map.getCanvas().style.cursor = 'pointer'));
      map.on('mouseleave', id, () => (map.getCanvas().style.cursor = ''));
    }

    return () => {
      popupRef.current?.remove();
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Data
  useEffect(() => {
    if (!loaded) return;
    const map = mapRef.current;
    map.getSource('mangroves').setData(mangroves ?? EMPTY_FC);
    map.getSource('change').setData(change ?? EMPTY_FC);
    popupRef.current?.remove();
  }, [loaded, mangroves, change]);

  // Layer visibility
  useEffect(() => {
    if (!loaded) return;
    const map = mapRef.current;
    MANGROVE_LAYERS.forEach((id) => map.setLayoutProperty(id, 'visibility', showMangroves ? 'visible' : 'none'));
    CHANGE_LAYERS.forEach((id) => map.setLayoutProperty(id, 'visibility', showChange ? 'visible' : 'none'));
    popupRef.current?.remove();
  }, [loaded, showMangroves, showChange]);

  // Base map
  useEffect(() => {
    if (!loaded) return;
    const map = mapRef.current;
    map.setLayoutProperty('base-osm', 'visibility', basemap === 'streets' ? 'visible' : 'none');
    map.setLayoutProperty('base-satellite', 'visibility', basemap === 'satellite' ? 'visible' : 'none');
  }, [loaded, basemap]);

  return (
    <div
      ref={containerRef}
      className="mw-mapcanvas"
      role="region"
      aria-label="Map of East Arm, Darwin Harbour. Use arrow keys to pan and plus or minus to zoom."
    />
  );
}

// Built with DOM nodes (not innerHTML) so API values are never parsed as HTML.
function popupContent(feature, { year, prevYear }) {
  const p = feature.properties ?? {};
  const isChange = feature.layer.id.startsWith('change');
  const isGain = p.type === 'gain';

  const title = isChange
    ? `${isGain ? 'Gain' : 'Loss'} since ${prevYear}`
    : `Mangrove patch${p.id ? ` ${p.id}` : ''}`;

  const area = Number(p.area_ha);
  const rows = isChange
    ? [
        ['Area changed', Number.isFinite(area) ? `${isGain ? '+' : MINUS}${ha(area)} ha` : '—', isGain ? 'mw-gain' : 'mw-loss'],
        ['Period', `${prevYear} → ${year}`],
      ]
    : [
        ['Area', Number.isFinite(area) ? `${ha(area)} ha` : '—'],
        ['Year', String(year)],
      ];

  const root = document.createElement('div');
  root.className = 'mw-popup';
  const h = document.createElement('p');
  h.className = 'mw-popup-title';
  h.textContent = title;
  root.append(h);
  for (const [k, v, cls] of rows) {
    const row = document.createElement('div');
    row.className = 'mw-popup-row';
    const key = document.createElement('span');
    key.textContent = k;
    const val = document.createElement('span');
    val.textContent = v;
    val.className = `mw-popup-val${cls ? ` ${cls}` : ''}`;
    row.append(key, val);
    root.append(row);
  }
  return root;
}
