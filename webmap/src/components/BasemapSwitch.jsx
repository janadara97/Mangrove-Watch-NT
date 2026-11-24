const OPTIONS = [
  { id: 'streets', label: 'Streets' },
  { id: 'satellite', label: 'Satellite' },
];

export default function BasemapSwitch({ value, onChange }) {
  return (
    <div className="mw-basemap" role="group" aria-label="Base map">
      {OPTIONS.map((o) => (
        <button key={o.id} type="button" aria-pressed={value === o.id} onClick={() => onChange(o.id)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}
