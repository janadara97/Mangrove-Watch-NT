import { COLORS } from '../lib/patterns.js';

// Each entry names its pattern as well as its colour, so the legend
// still works for people who can't tell the colours apart.
export default function Legend() {
  return (
    <section aria-labelledby="lg-h">
      <h2 id="lg-h" className="mw-h2">Legend</h2>
      <ul className="mw-legend">
        <li>
          <svg width="30" height="20" aria-hidden="true">
            <rect x="1" y="1" width="28" height="18" rx="3" fill={COLORS.mangroveFill} fillOpacity="0.5" stroke={COLORS.mangroveLine} strokeWidth="1.5" />
          </svg>
          <span>Mangroves <span className="mw-muted">— solid fill</span></span>
        </li>
        <li>
          <svg width="30" height="20" aria-hidden="true">
            <defs>
              <pattern id="lg-gain" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                <rect width="6" height="6" fill={COLORS.gainFill} />
                <line x1="0" y1="0" x2="0" y2="6" stroke={COLORS.gainLine} strokeWidth="2" />
              </pattern>
            </defs>
            <rect x="1" y="1" width="28" height="18" rx="3" fill="url(#lg-gain)" stroke={COLORS.gainLine} strokeWidth="1.5" />
          </svg>
          <span>Gain <span className="mw-muted">— teal, hatched (+)</span></span>
        </li>
        <li>
          <svg width="30" height="20" aria-hidden="true">
            <defs>
              <pattern id="lg-loss" width="6" height="6" patternUnits="userSpaceOnUse">
                <rect width="6" height="6" fill={COLORS.lossFill} />
                <circle cx="3" cy="3" r="1.3" fill="#FBE3CF" />
              </pattern>
            </defs>
            <rect x="1" y="1" width="28" height="18" rx="3" fill="url(#lg-loss)" stroke={COLORS.lossLine} strokeWidth="1.5" />
          </svg>
          <span>Loss <span className="mw-muted">— orange, dotted (−)</span></span>
        </li>
      </ul>
    </section>
  );
}
