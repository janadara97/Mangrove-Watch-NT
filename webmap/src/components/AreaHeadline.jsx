import { ha } from '../lib/format.js';

export default function AreaHeadline({ year, entry, status }) {
  return (
    <section className="mw-headline" aria-labelledby="area-h" aria-live="polite">
      <h2 id="area-h" className="mw-h2">Mangrove area · {year}</h2>

      {status === 'loading' && (
        <>
          <div className="mw-skel" style={{ height: 37, width: 170 }} aria-hidden="true" />
          <div className="mw-skel" style={{ height: 14, width: 90, marginTop: 10 }} aria-hidden="true" />
          <p className="mw-sub">Loading {year} figures…</p>
        </>
      )}

      {status === 'error' && (
        <>
          <p className="mw-big mw-muted">— <span className="mw-unit">ha</span></p>
          <p className="mw-sub">Figures unavailable</p>
        </>
      )}

      {status === 'ready' && (
        <>
          <p className="mw-big">
            {ha(entry?.area_ha)}
            <span className="mw-unit"> ha</span>
          </p>
          <p className="mw-sub">
            {entry?.patches != null ? `${entry.patches.toLocaleString('en-AU')} patches` : 'Patch count not available'}
          </p>
        </>
      )}
    </section>
  );
}
