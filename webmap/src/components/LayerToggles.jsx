export default function LayerToggles({ showMangroves, showChange, onMangroves, onChange, noChange, firstYear }) {
  return (
    <section aria-labelledby="lyr-h">
      <h2 id="lyr-h" className="mw-h2" style={{ marginBottom: 2 }}>Layers</h2>
      <label className="mw-check">
        <input type="checkbox" checked={showMangroves} onChange={(e) => onMangroves(e.target.checked)} />
        Mangroves
      </label>
      <label className="mw-check">
        <input type="checkbox" checked={showChange} onChange={(e) => onChange(e.target.checked)} />
        Change (gain / loss)
        {noChange && <span className="mw-hint">none for {firstYear}</span>}
      </label>
    </section>
  );
}
