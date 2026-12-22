import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { EmptyState, ErrorPanel, LoadingPanel } from '../components/Feedback';
import { categoryPrefix, formatDateTime, formatNumber } from '../lib/format';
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
    return <LoadingPanel label="Memuat scoreboard lokal..." />;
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
    return <LoadingPanel label="Memuat scoreboard lokal..." />;
  }

  const currentInTop = board.entries.some((entry) => entry.is_current_user);
  const maxPoints = board.max_points || meta?.max_points || 0;

  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">Scoreboard lokal</p>
          <h1>Ranking peserta.</h1>
          <p className="page-sub">
            Skor berasal dari solve pertama tiap challenge. Hint tidak mengurangi poin.
          </p>
        </div>
        <div className="head-stat">
          <span className="head-stat-value">{formatNumber(maxPoints)}</span>
          <span className="head-stat-label">poin maksimum</span>
        </div>
      </header>

      <div className="score-summary">
        <div className="mini-stat">
          <span>Peserta terdaftar</span>
          <strong>{formatNumber(board.total_participants)}</strong>
        </div>
        <div className="mini-stat">
          <span>Ditampilkan</span>
          <strong>{board.entries.length}</strong>
        </div>
        <div className="mini-stat mini-stat-wide">
          <span>Aturan ranking</span>
          <strong>Skor tertinggi → solve terakhir paling awal → username</strong>
        </div>
      </div>

      {user && board.current_user ? (
        <div className="rank-banner">
          <div>
            <p className="eyebrow">Posisi kamu</p>
            <strong>
              #{board.current_user.rank} · {formatNumber(board.current_user.score)} poin ·{' '}
              {board.current_user.solved_count} challenge selesai
            </strong>
          </div>
          {!currentInTop ? (
            <p className="rank-banner-note">
              Kamu berada di luar {board.entries.length} besar yang ditampilkan.
            </p>
          ) : (
            <p className="rank-banner-note">Baris dengan tanda “kamu” adalah akunmu.</p>
          )}
        </div>
      ) : null}

      {!user ? (
        <div className="rank-banner rank-banner-guest">
          <p>Masuk untuk melihat posisimu dan membandingkan performa per kategori.</p>
          <Link to="/login?next=%2Fscoreboard" className="btn btn-ghost btn-small">
            Masuk
          </Link>
        </div>
      ) : null}

      {board.entries.length === 0 ? (
        <EmptyState
          title="Belum ada peserta"
          action={
            <Link to="/register" className="btn btn-primary">
              Daftar sebagai peserta pertama
            </Link>
          }
        >
          Buat akun lokal untuk mulai mengerjakan challenge dan masuk ke scoreboard.
        </EmptyState>
      ) : (
        <section className="panel table-panel" aria-label="Tabel scoreboard">
          <div className="table-scroll">
            <table className="score-table">
              <thead>
                <tr>
                  <th scope="col">#</th>
                  <th scope="col">Peserta</th>
                  <th scope="col">Skor</th>
                  <th scope="col">Solved</th>
                  <th scope="col">Performa per kategori</th>
                </tr>
              </thead>
              <tbody>
                {board.entries.map((entry) => (
                  <tr key={entry.username} className={entry.is_current_user ? 'is-current' : ''}>
                    <td>
                      <span className={`rank-badge rank-${entry.rank}`}>{entry.rank}</span>
                    </td>
                    <td>
                      <div className="player">
                        <span className="player-avatar" aria-hidden="true">
                          {entry.username.slice(0, 2).toUpperCase()}
                        </span>
                        <div>
                          <div className="player-name">
                            <strong>{entry.display_name}</strong>
                            {entry.is_current_user ? <span className="you-pill">kamu</span> : null}
                          </div>
                          <span className="player-handle">@{entry.username}</span>
                        </div>
                      </div>
                    </td>
                    <td className="score-cell">{formatNumber(entry.score)}</td>
                    <td>
                      <span title={entry.last_solved_at ? `Solve terakhir: ${formatDateTime(entry.last_solved_at)}` : 'Belum ada solve'}>
                        {entry.solved_count}
                      </span>
                    </td>
                    <td>
                      <div className="cat-scores">
                        {entry.category_scores.map((score) => (
                          <span
                            key={score.key}
                            className={`cat-score cat-${score.key}`}
                            title={`${score.label}: ${score.solved}/${score.total} solved · ${score.points}/${score.points_max} poin`}
                          >
                            <span className="cat-score-code">{categoryPrefix(meta, score.key)}</span>
                            <strong>
                              {score.solved}/{score.total}
                            </strong>
                          </span>
                        ))}
                      </div>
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
