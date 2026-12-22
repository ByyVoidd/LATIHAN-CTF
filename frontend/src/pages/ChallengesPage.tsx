import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { CategoryBadge, DifficultyBadge } from '../components/Badges';
import { EmptyState, ErrorPanel, LoadingPanel } from '../components/Feedback';
import { buildChallengeQuery } from '../lib/format';
import type { ChallengeListResponse } from '../types';

const PAGE_SIZE = 12;
type ParamPatch = Record<string, string | undefined>;

export function ChallengesPage() {
  const { user, meta } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const category = searchParams.get('category') ?? '';
  const difficulty = searchParams.get('difficulty') ?? '';
  const statusParam = searchParams.get('status') ?? '';
  const effectiveStatus = user ? statusParam : '';
  const q = searchParams.get('q') ?? '';
  const parsedPage = Number.parseInt(searchParams.get('page') ?? '1', 10);
  const page = Number.isFinite(parsedPage) && parsedPage > 0 ? parsedPage : 1;

  const [searchInput, setSearchInput] = useState(q);
  const [data, setData] = useState<ChallengeListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    setSearchInput(q);
  }, [q]);

  function updateParams(patch: ParamPatch) {
    const next = new URLSearchParams(searchParams);
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || value === '') next.delete(key);
      else next.set(key, value);
    }
    setSearchParams(next);
  }

  function resetFilters() {
    setSearchInput('');
    setSearchParams(new URLSearchParams());
  }

  function handleSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    updateParams({ q: searchInput.trim() || undefined, page: undefined });
  }

  const query = buildChallengeQuery({
    category: category || undefined,
    difficulty: difficulty || undefined,
    status: effectiveStatus || undefined,
    q: q || undefined,
    page,
    limit: PAGE_SIZE,
  });

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .get<ChallengeListResponse>(query)
      .then((response) => {
        if (!cancelled) setData(response);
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
  }, [query, user?.id, retryKey]);

  const canReset = Boolean(category || difficulty || q || effectiveStatus);
  const showStatusFilter = Boolean(user);

  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">Challenge browser</p>
          <h1>Pilih target. Mulai investigasi.</h1>
          <p className="page-sub">
            Filter berdasarkan kategori, tingkat kesulitan, atau status pengerjaanmu.
          </p>
        </div>
        {user ? (
          <div className="head-stat">
            <span className="head-stat-value">{user.username}</span>
            <span className="head-stat-label">peserta aktif</span>
          </div>
        ) : (
          <Link to="/login" className="btn btn-ghost">
            Masuk untuk melacak progres
          </Link>
        )}
      </header>

      <section className="panel filter-panel" aria-label="Filter challenge">
        <form className="search-form" onSubmit={handleSearchSubmit} role="search">
          <label htmlFor="challenge-search" className="sr-only">
            Cari challenge
          </label>
          <div className="search-box">
            <span className="search-icon" aria-hidden="true">
              ⌕
            </span>
            <input
              id="challenge-search"
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Cari nama, ID, topik, atau kata kunci..."
              maxLength={100}
              autoComplete="off"
            />
          </div>
          <button type="submit" className="btn btn-primary">
            Cari
          </button>
        </form>

        <div className="filter-row">
          <label className="filter-field">
            <span>Kategori</span>
            <select
              value={category}
              onChange={(event) => updateParams({ category: event.target.value || undefined, page: undefined })}
            >
              <option value="">Semua kategori</option>
              {meta?.categories.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>

          <label className="filter-field">
            <span>Difficulty</span>
            <select
              value={difficulty}
              onChange={(event) => updateParams({ difficulty: event.target.value || undefined, page: undefined })}
            >
              <option value="">Semua level</option>
              {meta?.difficulties.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label} · {item.points} poin
                </option>
              ))}
            </select>
          </label>

          {showStatusFilter ? (
            <label className="filter-field">
              <span>Status</span>
              <select
                value={statusParam}
                onChange={(event) => updateParams({ status: event.target.value || undefined, page: undefined })}
              >
                <option value="">Semua status</option>
                <option value="unsolved">Belum selesai</option>
                <option value="solved">Selesai</option>
              </select>
            </label>
          ) : null}

          {canReset ? (
            <button type="button" className="btn btn-ghost btn-small reset-button" onClick={resetFilters}>
              Reset filter
            </button>
          ) : null}
        </div>
      </section>

      {!meta && !loading ? (
        <ErrorPanel message="Metadata kategori belum tersedia." />
      ) : loading ? (
        <div className="challenge-grid" aria-busy="true" aria-label="Memuat challenge">
          {Array.from({ length: 6 }).map((_, index) => (
            <div className="challenge-card skeleton-card" key={index}>
              <div className="skeleton-line" />
              <div className="skeleton-line skeleton-short" />
              <div className="skeleton-line skeleton-title" />
              <div className="skeleton-line" />
              <div className="skeleton-line skeleton-short" />
            </div>
          ))}
        </div>
      ) : error ? (
        <ErrorPanel
          message={error}
          title="Challenge gagal dimuat"
          onRetry={() => setRetryKey((value) => value + 1)}
        />
      ) : data && data.total > 0 ? (
        <>
          <div className="results-bar">
            <p>
              Menampilkan{' '}
              <strong>
                {(data.page - 1) * data.limit + 1}–{Math.min(data.page * data.limit, data.total)}
              </strong>{' '}
              dari <strong>{data.total}</strong> challenge
            </p>
            {data.pages > 1 ? (
              <span className="results-page">
                Halaman {data.page} / {data.pages}
              </span>
            ) : null}
          </div>

          <div className="challenge-grid">
            {data.items.map((challenge) => (
              <Link
                key={challenge.id}
                to={`/challenges/${challenge.id}`}
                className={`challenge-card cat-${challenge.category}${challenge.solved ? ' is-solved' : ''}`}
              >
                <div className="challenge-card-top">
                  <CategoryBadge category={challenge.category} meta={meta} />
                  <DifficultyBadge difficulty={challenge.difficulty} meta={meta} />
                </div>
                <div className="challenge-card-id">{challenge.id}</div>
                <h2>{challenge.name}</h2>
                <p className="challenge-summary">{challenge.summary}</p>
                <div className="challenge-card-foot">
                  <span className="points">
                    <strong>{challenge.points}</strong> pts
                  </span>
                  <span className="card-meta">{challenge.hint_count} hint</span>
                  <span className="card-meta">{challenge.file_count} file</span>
                  {challenge.has_lab ? <span className="card-meta">lab</span> : null}
                  {challenge.solved ? <span className="solved-pill">✓ Selesai</span> : null}
                </div>
              </Link>
            ))}
          </div>

          {data.pages > 1 ? (
            <nav className="pagination" aria-label="Navigasi halaman challenge">
              <button
                type="button"
                className="btn btn-ghost"
                disabled={data.page <= 1}
                onClick={() => updateParams({ page: String(data.page - 1) })}
              >
                ← Sebelumnya
              </button>
              <span className="pagination-info">
                {data.page} / {data.pages}
              </span>
              <button
                type="button"
                className="btn btn-ghost"
                disabled={data.page >= data.pages}
                onClick={() => updateParams({ page: String(data.page + 1) })}
              >
                Berikutnya →
              </button>
            </nav>
          ) : null}
        </>
      ) : (
        <EmptyState
          title="Tidak ada challenge yang cocok"
          action={
            canReset ? (
              <button type="button" className="btn btn-primary" onClick={resetFilters}>
                Reset filter
              </button>
            ) : undefined
          }
        >
          Coba kata kunci lain atau longgarkan filter yang sedang aktif.
        </EmptyState>
      )}
    </>
  );
}
