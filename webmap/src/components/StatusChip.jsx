export default function StatusChip({ status, year, onRetry }) {
  if (status === 'loading') {
    return (
      <div className="mw-chip" role="status">
        <span className="mw-spinner" aria-hidden="true" />
        Loading {year}…
      </div>
    );
  }
  if (status === 'error') {
    return (
      <div className="mw-chip mw-chip-error" role="alert">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 3l9.5 17h-19z" />
          <path d="M12 10v4.5M12 17.5v.5" />
        </svg>
        <span>Could not load data. Is the API running?</span>
        <button type="button" onClick={onRetry}>Retry</button>
      </div>
    );
  }
  return null;
}
