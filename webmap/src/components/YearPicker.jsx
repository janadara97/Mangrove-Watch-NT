// Toggle buttons — exactly one is always pressed.
export default function YearPicker({ years, value, onChange }) {
  return (
    <section aria-labelledby="yr-h">
      <h2 id="yr-h" className="mw-h2">Year</h2>
      <div role="group" aria-labelledby="yr-h" className="mw-years">
        {years.map((y) => {
          const selected = y === value;
          return (
            <button
              key={y}
              type="button"
              className="mw-year"
              aria-pressed={selected}
              onClick={() => onChange(y)}
            >
              {selected && (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12l5 5L20 7" />
                </svg>
              )}
              {y}
            </button>
          );
        })}
      </div>
    </section>
  );
}
