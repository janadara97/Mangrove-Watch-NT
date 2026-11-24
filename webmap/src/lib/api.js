// All calls to the FastAPI backend (api/main.py).
// '/api' is forwarded to FastAPI on port 8000 by vite.config.js.
//
//   GET /area              -> [{ year, patches, area_ha }]
//   GET /change            -> [{ from_year, to_year, gain_ha, loss_ha, net_ha }]
//   GET /mangroves/{year}  -> GeoJSON, properties { area_ha }
//   GET /change/{year}     -> GeoJSON, properties { change: "gain" | "loss", area_ha }

const API = '/api';

export const EMPTY_FC = { type: 'FeatureCollection', features: [] };

// Fetches one address and returns its JSON, or throws a clear error
async function getJson(path, signal) {
  const response = await fetch(API + path, { signal });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} for ${path}`);
  }
  return response.json();
}

// One row per year: area, patches, and change since the year before
export async function fetchSummary(signal) {
  const [areas, changes] = await Promise.all([
    getJson('/area', signal),
    getJson('/change', signal),
  ]);

  const years = areas.map((row) => {
    const change = changes.find((c) => c.to_year === row.year); // none for the first year
    return {
      year: row.year,
      area_ha: row.area_ha,
      patches: row.patches,
      gain_ha: change ? change.gain_ha : null,
      loss_ha: change ? change.loss_ha : null,
      net_ha: change ? change.net_ha : null,
    };
  });
  return { years };
}

// The two map layers for one year. withChange = false for the first year.
export async function fetchYearLayers(year, { withChange }, signal) {
  const [mangroves, change] = await Promise.all([
    getJson(`/mangroves/${year}`, signal),
    withChange ? getJson(`/change/${year}`, signal) : EMPTY_FC,
  ]);

  // The map colours change patches by a "type" property; the API calls it "change"
  for (const feature of change.features) {
    feature.properties.type = feature.properties.change;
  }
  return { mangroves, change };
}
