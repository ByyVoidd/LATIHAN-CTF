import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { ActivityList } from '../components/ActivityList';
import { CategoryBadge } from '../components/Badges';
import { ErrorPanel, LoadingPanel } from '../components/Feedback';
import { ProgressBar } from '../components/ProgressBar';
import { StatCard } from '../components/StatCard';
import { formatNumber } from '../lib/format';
import type { Dashboard } from '../types';

export function DashboardPage() {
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
    return <LoadingPanel label="Menyiapkan sesi..." />;
  }

  if (!user) {
    return <Navigate to="/login?next=%2Fdashboard" replace />;
  }

  if (!meta) {
    return (
      <ErrorPanel
        title="Metadata belum tersedia"
        message="Konfigurasi platform belum dapat dimuat dari backend."
        onRetry={() => void reload()}
      />
    );
  }

  if (dashLoading && !dashboard) {
    return <LoadingPanel label="Memuat dashboard..." />;
  }

  if (dashError && !dashboard) {
    return (
      <ErrorPanel
        title="Dashboard gagal dimuat"
        message={dashError}
        onRetry={() => setRetryKey((value) => value + 1)}
      />
    );
  }

  if (!dashboard) {
    return <LoadingPanel label="Memuat dashboard..." />;
  }

  const progressPercent =
    dashboard.total_challenges > 0
      ? (dashboard.solved_challenges / dashboard.total_challenges) * 100
      : 0;
  const activeProgress = dashboard.progress.filter((item) => item.total > 0);

  return (
    <>
      <header className="page-header">
        <div>
          <p className="eyebrow">Dashboard</p>
          <h1>@{user.username}</h1>
          <p className="page-sub">Ringkasan progres latihanmu.</p>
        </div>
        <Link to="/challenges?status=unsolved" className="btn btn-primary btn-small">
          Lanjutkan Challenge
        </Link>
      </header>

      <div className="stats-grid">
        <StatCard
          label="Total points"
          value={formatNumber(dashboard.total_score)}
          hint={`dari ${formatNumber(dashboard.max_points)} poin`}
          tone="accent"
        />
        <StatCard
          label="Solved challenges"
          value={`${dashboard.solved_challenges}/${dashboard.total_challenges}`}
          hint={`${dashboard.unsolved_challenges} belum selesai`}
        />
        <StatCard
          label="Progress"
          value={`${Math.round(progressPercent)}%`}
          hint={`${activeProgress.length} kategori`}
        />
      </div>

      <div className="dash-grid">
        <section className="panel">
          <div className="section-heading">
            <h2>Progress per kategori</h2>
            <span className="muted">
              {dashboard.solved_challenges}/{dashboard.total_challenges} solved
            </span>
          </div>
          <div className="progress-list">
            {activeProgress.map((item) => (
              <div className="progress-row" key={item.key}>
                <div className="progress-row-head">
                  <CategoryBadge category={item.key} meta={meta} />
                  <span className="progress-count">
                    <strong>{item.solved}</strong>/{item.total}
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
                    {formatNumber(item.points_earned)} / {formatNumber(item.points_max)} pts
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <div className="section-heading">
            <h2>Recent activity</h2>
            <Link to="/challenges" className="text-link text-link-small">
              Challenges
            </Link>
          </div>
          <ActivityList items={dashboard.recent_activity} meta={meta} />
        </section>
      </div>
    </>
  );
}
