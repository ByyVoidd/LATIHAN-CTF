import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { ActivityList } from '../components/ActivityList';
import { CategoryBadge } from '../components/Badges';
import { ErrorPanel, LoadingPanel } from '../components/Feedback';
import { ProgressBar } from '../components/ProgressBar';
import { StatCard } from '../components/StatCard';
import { formatNumber, totalCatalogChallenges } from '../lib/format';
import type { Dashboard, Meta } from '../types';

function Landing({ meta }: { meta: Meta }) {
  const totalChallenges = totalCatalogChallenges(meta);

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">LKS SMK · Cyber Security · 2027</p>
          <h1>
            Latih cara berpikir.
            <br />
            <span className="grad-text">Bukan hafalan flag.</span>
          </h1>
          <p className="hero-lead">
            Capture The Flag training lab untuk persiapan LKS tingkat Kabupaten/Kota. Analisis artefak
            nyata, ikuti petunjuk bertahap, lalu buka pembahasan setelah kamu menemukan jawabannya.
          </p>
          <div className="hero-actions">
            <Link to="/challenges" className="btn btn-primary btn-large">
              Jelajahi challenge <span aria-hidden="true">→</span>
            </Link>
            <Link to="/register" className="btn btn-ghost btn-large">
              Buat akun lokal
            </Link>
          </div>
          <p className="hero-note">
            Latihan berjalan lokal di mesinmu. Progres dan ranking tersimpan di database lab.
          </p>
        </div>

        <div className="hero-panel" aria-label="Ringkasan lingkungan lab">
          <div className="terminal-head">
            <span className="terminal-dots" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
            <span>lab-status</span>
          </div>
          <div className="terminal-body">
            <p>
              <span className="t-muted">$</span> lab status
            </p>
            <p>
              <span className="t-ok">●</span> platform online
            </p>
            <p>
              <span className="t-muted">categories</span> <span>{meta.categories.length}</span>
            </p>
            <p>
              <span className="t-muted">challenges</span> <span>{totalChallenges}</span>
            </p>
            <p>
              <span className="t-muted">max_score</span> <span>{formatNumber(meta.max_points)}</span>
            </p>
            <p>
              <span className="t-muted">mode</span> <span>local training</span>
            </p>
            <p className="t-cursor">
              <span className="t-muted">$</span> <span className="terminal-cursor">_</span>
            </p>
          </div>
        </div>
      </section>

      <section className="section-block">
        <div className="section-head">
          <div>
            <p className="eyebrow">Ruang latihan</p>
            <h2>Enam disiplin. Satu cara berpikir.</h2>
          </div>
          <Link to="/challenges" className="text-link">
            Lihat semua challenge →
          </Link>
        </div>
        <div className="category-grid">
          {meta.categories.map((category, index) => (
            <Link
              key={category.key}
              to={`/challenges?category=${category.key}`}
              className={`category-card cat-${category.key}`}
            >
              <div className="category-card-top">
                <span className="category-num">{String(index + 1).padStart(2, '0')}</span>
                <span className="category-code">{category.id_prefix}</span>
              </div>
              <h3>{category.label}</h3>
              <p>{category.description}</p>
              <span className="category-link">
                Buka kategori <span aria-hidden="true">→</span>
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="pillars">
        <div className="pillar">
          <span className="pillar-icon" aria-hidden="true">
            01
          </span>
          <h3>Artefak nyata</h3>
          <p>Setiap challenge memiliki file, layanan, atau data simulasi yang harus dianalisis.</p>
        </div>
        <div className="pillar">
          <span className="pillar-icon" aria-hidden="true">
            02
          </span>
          <h3>Hint bertahap</h3>
          <p>Buka petunjuk satu per satu saat kamu membutuhkan dorongan, tanpa kehilangan poin.</p>
        </div>
        <div className="pillar">
          <span className="pillar-icon" aria-hidden="true">
            03
          </span>
          <h3>Pembahasan terkunci</h3>
          <p>Writeup dan learning objectives baru terbuka setelah flag yang benar dikirim.</p>
        </div>
      </section>
    </>
  );
}

function DashboardView({ dashboard, meta, username }: { dashboard: Dashboard; meta: Meta; username: string }) {
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">Dashboard peserta</p>
          <h1>Halo, {username}.</h1>
          <p className="page-sub">Pantau progresmu dan lanjutkan investigasi berikutnya.</p>
        </div>
        <Link to="/challenges?status=unsolved" className="btn btn-primary">
          Lanjutkan latihan <span aria-hidden="true">→</span>
        </Link>
      </header>

      <div className="stats-grid">
        <StatCard
          label="Total skor"
          value={formatNumber(dashboard.total_score)}
          hint={`dari ${formatNumber(dashboard.max_points)} poin tersedia`}
          tone="accent"
          icon="★"
        />
        <StatCard
          label="Challenge selesai"
          value={formatNumber(dashboard.solved_challenges)}
          hint={`${dashboard.unsolved_challenges} challenge belum selesai`}
          tone="blue"
          icon="✓"
        />
        <StatCard
          label="Belum selesai"
          value={formatNumber(dashboard.unsolved_challenges)}
          hint="Masih menunggu investigasimu"
          tone="amber"
          icon="◌"
        />
        <StatCard
          label="Total challenge"
          value={formatNumber(dashboard.total_challenges)}
          hint={`${meta.categories.length} kategori aktif`}
          tone="violet"
          icon="#"
        />
      </div>

      <div className="dash-grid">
        <section className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Progres</p>
              <h2>Per kategori</h2>
            </div>
            <span className="panel-count">
              {dashboard.solved_challenges}/{dashboard.total_challenges} selesai
            </span>
          </div>
          <div className="progress-list">
            {dashboard.progress.map((item) => (
              <div className="progress-row" key={item.key}>
                <div className="progress-row-head">
                  <CategoryBadge category={item.key} meta={meta} />
                  <span className="progress-count">
                    <strong>{item.solved}</strong>/{item.total} solved
                  </span>
                </div>
                <ProgressBar
                  value={item.percent}
                  label={`Progres ${item.label}`}
                  tone={item.total > 0 && item.solved === item.total ? 'amber' : 'accent'}
                />
                <div className="progress-row-foot">
                  <span>{Math.round(item.percent)}%</span>
                  <span>
                    {formatNumber(item.points_earned)} / {formatNumber(item.points_max)} poin
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Log</p>
              <h2>Aktivitas terbaru</h2>
            </div>
            <Link to="/challenges" className="text-link text-link-small">
              Challenge →
            </Link>
          </div>
          <ActivityList items={dashboard.recent_activity} meta={meta} />
        </section>
      </div>
    </>
  );
}

export function HomePage() {
  const { user, meta, loading, reload } = useAuth();
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [dashLoading, setDashLoading] = useState(false);
  const [dashError, setDashError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (!user) {
      setDashboard(null);
      setDashError(null);
      setDashLoading(false);
      return;
    }
    let cancelled = false;
    setDashLoading(true);
    setDashError(null);
    api
      .get<Dashboard>('/api/dashboard')
      .then((data) => {
        if (!cancelled) setDashboard(data);
      })
      .catch((error: unknown) => {
        if (!cancelled) setDashError(getErrorMessage(error));
      })
      .finally(() => {
        if (!cancelled) setDashLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [user, retryKey]);

  if (loading) {
    return <LoadingPanel label="Menyiapkan lingkungan latihan..." />;
  }

  if (!meta) {
    return (
      <ErrorPanel
        message="Konfigurasi platform belum dapat dimuat dari backend."
        onRetry={() => void reload()}
      />
    );
  }

  if (!user) {
    return <Landing meta={meta} />;
  }

  if (dashLoading && !dashboard) {
    return <LoadingPanel label="Memuat dashboard..." />;
  }

  if (dashError && !dashboard) {
    return (
      <ErrorPanel
        message={dashError}
        onRetry={() => setRetryKey((value) => value + 1)}
        title="Dashboard gagal dimuat"
      />
    );
  }

  if (!dashboard) {
    return <LoadingPanel label="Memuat dashboard..." />;
  }

  return <DashboardView dashboard={dashboard} meta={meta} username={user.display_name} />;
}
