import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="panel empty-state not-found">
      <p className="eyebrow">Error 404</p>
      <div className="not-found-code">404</div>
      <h1>Halaman tidak ditemukan.</h1>
      <p>Alamat yang kamu buka tidak ada di platform ini.</p>
      <div className="empty-action">
        <Link to="/challenges" className="btn btn-primary btn-small">
          Kembali ke Challenges
        </Link>
      </div>
    </div>
  );
}
