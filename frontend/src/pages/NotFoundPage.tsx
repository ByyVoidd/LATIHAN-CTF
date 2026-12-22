import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="panel empty-state not-found">
      <p className="eyebrow">Error 404</p>
      <div className="not-found-code">404</div>
      <h1>Halaman tidak ditemukan.</h1>
      <p>Alamat yang kamu buka tidak ada di lingkungan lab ini.</p>
      <div className="empty-action">
        <Link to="/" className="btn btn-primary">
          Kembali ke dashboard
        </Link>
      </div>
    </div>
  );
}
