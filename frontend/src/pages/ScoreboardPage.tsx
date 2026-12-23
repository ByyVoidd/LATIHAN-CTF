import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { EmptyState, ErrorPanel, LoadingPanel } from '../components/Feedback';
import { formatDateTime, formatNumber } from '../lib/format';
import type { Scoreboard } from '../types';

export function ScoreboardPage() {
  const { user, meta } = useAuth();
  const [board, setBoard] = useState<Scoreboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .get<Scoreboard>('/api/scoreboard')
      .then((response) => {
        if (!cancelled) setBoard(response);
      })
      .catch((caught: unknown) => {
        if (!cancelled) setError(getErrorMessage(caught));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [user?.id, retryKey]);

  if (loading && !board) {
    return <LoadingPanel label="Memuat scoreboard..." />;
  }

  if (error && !board) {
    return (
      <ErrorPanel
        title="Scoreboard gagal dimuat"
        message={error}
        onRetry={() => setRetryKey((value) => value + 1)}
      />
    );
  }

  if (!board) {
    return <LoadingPanel label="Memuat scoreboard..." />;
  }

  const currentInTop = board.entries.some((entry) => entry.is_current_user);
  const maxPoints = board.max_points || meta?.max_points || 0;

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Scoreboard</h1>
          <p className="page-sub">
            Peringkat peserta berdasarkan skor dari solve pertama tiap challenge.
          </p>
        </div>
        <div className="header-stats">
          <div className="header-stat">
            <strong>{formatNumber(board.total_participants)}</strong>
            <span>Participants</span>
          </div>
          <div className="header-stat">
            <strong>{formatNumber(maxPoints)}</strong>
            <span>Max points</span>
          </div>
        </div>
      </header>

      {user && board.current_user ? (
        <div className="rank-banner">
          <div>
            <strong>
              #{board.current_user.rank} · {formatNumber(board.current_user.score)} pts ·{' '}
              {board.current_user.solved_count} solved
            </strong>
          </div>
          {!currentInTop ? (
            <span className="rank-banner-note">Di luar {board.entries.length} besar yang ditampilkan.</span>
          ) : (
            <span className="rank-banner-note">Baris bertanda “kamu” adalah akunmu.</span>
          )}
        </div>
      ) : null}

      {!user ? (
        <div className="rank-banner rank-banner-guest">
          <span>Login untuk melihat posisimu di scoreboard.</span>
          <Link to="/login?next=%2Fscoreboard" className="btn btn-ghost btn-small">
            Login
          </Link>
        </div>
      ) : null}

      {board.entries.length === 0 ? (
        <EmptyState
          title="Belum ada peserta"
          action={
            <Link to="/register" className="btn btn-primary btn-small">
              Register
            </Link>
          }
        >
          Buat akun lokal untuk mulai mengerjakan challenge dan masuk ke scoreboard.
        </EmptyState>
      ) : (
        <section className="panel scoreboard-panel" aria-label="Tabel scoreboard">
          <div className="table-scroll">
            <table className="score-table">
              <thead>
                <tr>
                  <th scope="col">Rank</th>
                  <th scope="col">Username</th>
                  <th scope="col">Score</th>
                  <th scope="col">Solved challenges</th>
                </tr>
              </thead>
              <tbody>
                {board.entries.map((entry) => (
                  <tr key={entry.username} className={entry.is_current_user ? 'is-current' : ''}>
                    <td className="col-rank">
                      <span className={`rank rank-${entry.rank}`}>{entry.rank}</span>
                    </td>
                    <td className="col-user">
                      <div className="player">
                        <strong>@{entry.username}</strong>
                        {entry.is_current_user ? <span className="you-badge">kamu</span> : null}
                      </div>
                      {entry.display_name && entry.display_name !== entry.username ? (
                        <span className="player-handle">{entry.display_name}</span>
                      ) : null}
                    </td>
                    <td className="col-score">{formatNumber(entry.score)}</td>
                    <td
                      className="col-solved"
                      title={
                        entry.last_solved_at
                          ? `Solve terakhir: ${formatDateTime(entry.last_solved_at)}`
                          : 'Belum ada solve'
                      }
                    >
                      {entry.solved_count}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {board.total_participants > board.entries.length ? (
            <p className="table-note">
              Menampilkan {board.entries.length} dari {board.total_participants} peserta.
            </p>
          ) : null}
        </section>
      )}
    </>
  );
}
