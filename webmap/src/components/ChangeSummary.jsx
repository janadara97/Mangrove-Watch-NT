import { signedHa, signedPct, MINUS, ha, NOISE_PCT } from '../lib/format.js';

export default function ChangeSummary({ year, prevYear, entry, prevEntry, status }) {
  const hasPrev = prevYear != null;

  return (
    <section aria-labelledby="chg-h">
      <h2 id="chg-h" className="mw-h2">
        {hasPrev ? (
          <>
            Change since {prevYear} <span className="mw-unit-lower">(ha)</span>
          </>
        ) : (
          'Change since previous year'
        )}
      </h2>

      {!hasPrev && status !== 'error' && (
        <div className="mw-empty">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <rect x="3" y="5" width="18" height="16" rx="2" />
            <path d="M3 10h18M8 3v4M16 3v4" />
          </svg>
          <div>
            <p className="mw-empty-title">No earlier year to compare</p>
            <p className="mw-empty-text">{year} is the first year in this series. Pick a later year to see change.</p>
          </div>
        </div>
      )}

      {hasPrev && status === 'loading' && (
        <div className="mw-stats" aria-hidden="true">
          <div className="mw-skel" style={{ height: 64 }} />
          <div className="mw-skel" style={{ height: 64 }} />
          <div className="mw-skel" style={{ height: 64 }} />
        </div>
      )}

      {hasPrev && status === 'error' && (
        <div className="mw-alert">Change figures could not be loaded. Check the API and retry from the map.</div>
      )}

      {hasPrev && status === 'ready' && <ChangeStats entry={entry} prevEntry={prevEntry} prevYear={prevYear} />}
    </section>
  );
}

function ChangeStats({ entry, prevEntry, prevYear }) {
  const gain = entry?.gain_ha;
  const loss = entry?.loss_ha;
  const net = entry?.net_ha ?? (gain != null && loss != null ? gain - loss : null);
  const pct = net != null && prevEntry?.area_ha ? (net / prevEntry.area_ha) * 100 : null;

  return (
    <>
      <div className="mw-stats">
        <div className="mw-stat">
          <p className="mw-stat-label">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" aria-hidden="true" className="mw-gain">
              <path d="M12 5v14M5 12h14" />
            </svg>
            Gain
          </p>
          <p className="mw-stat-value mw-gain">
            {gain != null ? `+${ha(gain)}` : '—'}
          </p>
        </div>
        <div className="mw-stat">
          <p className="mw-stat-label">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" aria-hidden="true" className="mw-loss">
              <path d="M5 12h14" />
            </svg>
            Loss
          </p>
          <p className="mw-stat-value mw-loss">
            {loss != null ? `${MINUS}${ha(loss)}` : '—'}
          </p>
        </div>
        <div className="mw-stat mw-stat-net">
          <p className="mw-stat-label">Net</p>
          <p className="mw-stat-value">
            {signedHa(net)}
          </p>
        </div>
      </div>
      <p className="mw-change-note">
        {pct != null
          ? `Net ${signedPct(pct)} of ${prevYear} area · ${
              Math.abs(pct) < NOISE_PCT ? `within the ${NOISE_PCT}% edge-noise band.` : `above the ${NOISE_PCT}% noise band.`
            }`
          : 'Change figures not available for this year.'}
      </p>
    </>
  );
}
