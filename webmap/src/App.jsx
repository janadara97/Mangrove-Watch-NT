import { useEffect, useMemo, useState } from 'react';
import { fetchSummary, fetchYearLayers } from './lib/api.js';
import YearPicker from './components/YearPicker.jsx';
import AreaHeadline from './components/AreaHeadline.jsx';
import ChangeSummary from './components/ChangeSummary.jsx';
import AreaChart from './components/AreaChart.jsx';
import LayerToggles from './components/LayerToggles.jsx';
import Legend from './components/Legend.jsx';
import MapView from './components/MapView.jsx';
import StatusChip from './components/StatusChip.jsx';
import BasemapSwitch from './components/BasemapSwitch.jsx';

const DEFAULT_YEARS = [2022, 2023, 2024];

export default function App() {
  const [year, setYear] = useState(2024);
  const [basemap, setBasemap] = useState('streets');
  const [showMangroves, setShowMangroves] = useState(true);
  const [showChange, setShowChange] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);

  const [summary, setSummary] = useState(null);
  const [summaryStatus, setSummaryStatus] = useState('loading');
  const [layers, setLayers] = useState(null);
  const [layerStatus, setLayerStatus] = useState('loading');

  // Summary (all years): loaded once, and again on Retry.
  useEffect(() => {
    const ac = new AbortController();
    fetchSummary(ac.signal)
      .then((d) => {
        setSummary([...d.years].sort((a, b) => a.year - b.year));
        setSummaryStatus('ready');
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          console.error(e);
          setSummaryStatus('error');
        }
      });
    return () => ac.abort();
  }, [reloadKey]);

  const years = useMemo(() => summary?.map((r) => r.year) ?? DEFAULT_YEARS, [summary]);
  const prevYear = years.filter((y) => y < year).at(-1) ?? null;
  const hasPrev = prevYear != null;
  const entry = summary?.find((r) => r.year === year) ?? null;
  const prevEntry = summary?.find((r) => r.year === prevYear) ?? null;

  // Map layers for the selected year.
  useEffect(() => {
    const ac = new AbortController();
    fetchYearLayers(year, { withChange: hasPrev }, ac.signal)
      .then((d) => {
        setLayers(d);
        setLayerStatus('ready');
      })
      .catch((e) => {
        if (e.name !== 'AbortError') {
          console.error(e);
          setLayerStatus('error');
        }
      });
    return () => ac.abort();
  }, [year, hasPrev, reloadKey]);

  // "Loading" is set by the click that caused it, not inside the effects above
  function chooseYear(newYear) {
    if (newYear === year) return;
    setYear(newYear);
    setLayers(null);
    setLayerStatus('loading');
  }

  function retry() {
    setSummaryStatus('loading');
    setLayers(null);
    setLayerStatus('loading');
    setReloadKey((k) => k + 1);
  }

  const mapStatus =
    summaryStatus === 'error' || layerStatus === 'error'
      ? 'error'
      : layerStatus === 'loading' || summaryStatus === 'loading'
        ? 'loading'
        : 'ready';

  return (
    <div className="mw-shell">
      <aside className="mw-panel" aria-label="Mangrove data" aria-busy={summaryStatus === 'loading'}>
        <header className="mw-header">
          <h1>Mangrove Watch NT</h1>
          <p>East Arm, Darwin Harbour</p>
        </header>

        <YearPicker years={years} value={year} onChange={chooseYear} />

        <AreaHeadline year={year} entry={entry} status={summaryStatus} />

        <ChangeSummary
          year={year}
          prevYear={prevYear}
          entry={entry}
          prevEntry={prevEntry}
          status={summaryStatus}
        />

        {summary && <AreaChart rows={summary} selectedYear={year} />}

        <LayerToggles
          showMangroves={showMangroves}
          showChange={showChange}
          onMangroves={setShowMangroves}
          onChange={setShowChange}
          noChange={!hasPrev}
          firstYear={years[0]}
        />

        <Legend />

        <p className="mw-note">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 11v6M12 7.5v.5" />
          </svg>
          <span>Year-to-year change under 0.5% is mostly edge noise (tide, season, cloud).</span>
        </p>

        <footer className="mw-footer">
          <p>Contains modified Copernicus Sentinel data</p>
          <p>Base map © OpenStreetMap contributors</p>
        </footer>
      </aside>

      <main className="mw-map">
        <MapView
          mangroves={layers?.mangroves}
          change={layers?.change}
          showMangroves={showMangroves}
          showChange={showChange && hasPrev}
          basemap={basemap}
          year={year}
          prevYear={prevYear}
        />
        <StatusChip status={mapStatus} year={year} onRetry={retry} />
        <BasemapSwitch value={basemap} onChange={setBasemap} />
      </main>
    </div>
  );
}
