import { ha } from '../lib/format.js';

// Bar chart with the y-axis starting at 0, so small year-to-year
// changes are shown at their true size. Values are printed under
// each bar, so the chart reads as a table for screen readers too.
export default function AreaChart({ rows, selectedYear }) {
  const maxVal = Math.max(...rows.map((r) => r.area_ha ?? 0));
  const top = Math.max(2000, Math.ceil(maxVal / 2000) * 2000);
  const ticks = [top, (top * 2) / 3, top / 3, 0];

  return (
    <section aria-labelledby="chart-h">
      <h2 id="chart-h" className="mw-h2">Area by year</h2>
      <div className="mw-chart">
        <div className="mw-chart-axis" aria-hidden="true">
          {ticks.map((t, i) => (
            <span key={t} style={{ top: `calc(${(i / 3) * 100}% - 7px)` }}>
              {Math.round(t).toLocaleString('en-AU')}
            </span>
          ))}
        </div>
        <div className="mw-chart-main">
          <div className="mw-chart-plot">
            <div className="mw-grid" style={{ top: 0 }} />
            <div className="mw-grid" style={{ top: '33.33%' }} />
            <div className="mw-grid" style={{ top: '66.66%' }} />
            <div className="mw-bars" aria-hidden="true" style={{ gridTemplateColumns: `repeat(${rows.length}, minmax(0, 1fr))` }}>
              {rows.map((r) => (
                <div
                  key={r.year}
                  className={`mw-bar${r.year === selectedYear ? ' is-selected' : ''}`}
                  style={{ height: `${((r.area_ha ?? 0) / top) * 100}%` }}
                />
              ))}
            </div>
          </div>
          <dl className="mw-chart-labels" style={{ gridTemplateColumns: `repeat(${rows.length}, minmax(0, 1fr))` }}>
            {rows.map((r) => (
              <div key={r.year} className={r.year === selectedYear ? 'is-selected' : ''}>
                <dt>{r.year}</dt>
                <dd>{ha(r.area_ha)}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
      <p className="mw-caption">Hectares. Axis starts at 0 so small changes are not exaggerated.</p>
    </section>
  );
}
