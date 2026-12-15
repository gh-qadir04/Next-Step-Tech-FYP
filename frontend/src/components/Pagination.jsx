// Pagination controls (v3.1) for DRF page-number APIs.
export default function Pagination({ page, count, pageSize, onPage }) {
  const pages = Math.max(1, Math.ceil((count || 0) / pageSize));
  if (pages <= 1) return null;
  return (
    <nav className="pagination" aria-label="Pagination">
      <button type="button" className="btn small secondary" disabled={page <= 1}
        onClick={() => onPage(page - 1)}>← Previous</button>
      <span className="muted">Page {page} of {pages} ({count} items)</span>
      <button type="button" className="btn small secondary" disabled={page >= pages}
        onClick={() => onPage(page + 1)}>Next →</button>
    </nav>
  );
}
