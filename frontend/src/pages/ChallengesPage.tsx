import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { CategoryBadge, DifficultyBadge } from '../components/Badges';
import { EmptyState, ErrorPanel } from '../components/Feedback';
import {
  buildChallengeQuery,
  catalogTotalFromCounts,
  visibleCategories,
  type CategoryCounts,
} from '../lib/format';
import type { ChallengeListResponse, Dashboard } from '../types';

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
  const [categoryCounts, setCategoryCounts] = useState<CategoryCounts | null>(null);
  const [solvedCount, setSolvedCount] = useState<number | null>(null);

  useEffect(() => {
    setSearchInput(q);
  }, [q]);

  useEffect(() => {
    if (!meta) {
      setCategoryCounts(null);
      return;
    }

    let cancelled = false;
    const loadCounts = async () => {
      const entries = await Promise.all(
        meta.categories.map(async (item) => {
          try {
            const response = await api.get<ChallengeListResponse>(
              buildChallengeQuery({ category: item.key, page: 1, limit: 1 }),
            );
            return [item.key, response.total] as const;
          } catch {
            return [item.key, null] as const;
          }
        }),
      );
      if (!cancelled) {
        setCategoryCounts(Object.fromEntries(entries) as CategoryCounts);
      }
    };
    void loadCounts();
    return () => {
      cancelled = true;
    };
  }, [meta]);

  useEffect(() => {
    if (!user) {
      setSolvedCount(null);
      return;
    }

    let cancelled = false;
    api
      .get<Dashboard>('/api/dashboard')
      .then((response) => {
        if (!cancelled) setSolvedCount(response.solved_challenges);
      })
      .catch(() => {
        if (!cancelled) setSolvedCount(null);
      });
    return () => {
      cancelled = true;
    };
  }, [user?.id]);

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

  const availableCategories = visibleCategories(meta, categoryCounts);
  const totalChallenges = catalogTotalFromCounts(categoryCounts);
  const canReset = Boolean(category || difficulty || q || effectiveStatus);
  const showStatusFilter = Boolean(user);

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Challenges</h1>
          <p className="page-sub">Pilih challenge, analisis targetnya, lalu submit flag.</p>
        </div>
        <div className="header-stats">
          <div className="header-stat">
            <strong>{totalChallenges ?? '—'}</strong>
            <span>Total challenges</span>
          </div>
          {user ? (
            <div className="header-stat">
              <strong>{solvedCount ?? '—'}</strong>
              <span>Solved</span>
            </div>
          ) : null}
        </div>
      </header>

      <section className="challenge-controls" aria-label="Filter challenge">
        <div className="category-tabs" role="group" aria-label="Kategori challenge">
          <button
            type="button"
            className={`filter-chip${!category ? ' is-active' : ''}`}
            aria-pressed={!category}
            onClick={() => updateParams({ category: undefined, page: undefined })}
          >
            All
          </button>
          {availableCategories.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`filter-chip${category === item.key ? ' is-active' : ''}`}
              aria-pressed={category === item.key}
              onClick={() => updateParams({ category: item.key, page: undefined })}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="filter-bar">
          <form className="search-form" onSubmit={handleSearchSubmit} role="search">
            <label htmlFor="challenge-search" className="sr-only">
              Cari challenge
            </label>
            <input
              id="challenge-search"
              className="search-input"
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Cari nama challenge..."
              maxLength={100}
              autoComplete="off"
            />
            <button type="submit" className="btn btn-primary btn-small">
              Search
            </button>
          </form>

          <label className="filter-field">
            <span>Difficulty</span>
            <select
              value={difficulty}
              onChange={(event) =>
                updateParams({ difficulty: event.target.value || undefined, page: undefined })
              }
            >
              <option value="">All</option>
              {meta?.difficulties.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>

          {showStatusFilter ? (
            <label className="filter-field">
              <span>Status</span>
              <select
                value={statusParam}
                onChange={(event) =>
                  updateParams({ status: event.target.value || undefined, page: undefined })
                }
              >
                <option value="">All</option>
                <option value="unsolved">Unsolved</option>
                <option value="solved">Solved</option>
              </select>
            </label>
          ) : null}

          {canReset ? (
            <button type="button" className="btn btn-ghost btn-small reset-button" onClick={resetFilters}>
              Reset
            </button>
          ) : null}
        </div>
      </section>

      {!meta && !loading ? (
        <ErrorPanel message="Metadata kategori belum tersedia." />
      ) : loading ? (
        <div className="challenge-list" aria-busy="true" aria-label="Memuat challenge">
          {Array.from({ length: 6 }).map((_, index) => (
            <div className="challenge-row skeleton-row" key={index}>
              <div className="skeleton-line skeleton-id" />
              <div className="skeleton-line" />
              <div className="skeleton-line skeleton-short" />
              <div className="skeleton-line skeleton-short" />
              <div className="skeleton-line skeleton-short" />
              <div className="skeleton-line skeleton-short" />
            </div>
          ))}
        </div>
      ) : error ? (
        <ErrorPanel
          title="Challenge gagal dimuat"
          message={error}
          onRetry={() => setRetryKey((value) => value + 1)}
        />
      ) : data && data.total > 0 ? (
        <>
          <div className="results-meta">
            <span>
              Menampilkan{' '}
              <strong>
                {(data.page - 1) * data.limit + 1}–{Math.min(data.page * data.limit, data.total)}
              </strong>{' '}
              dari <strong>{data.total}</strong> challenge
            </span>
            {data.pages > 1 ? (
              <span>
                Page {data.page} / {data.pages}
              </span>
            ) : null}
          </div>

          <div className="challenge-table-head" aria-hidden="true">
            <span>ID</span>
            <span>Challenge</span>
            <span>Category</span>
            <span>Difficulty</span>
            <span>Points</span>
            <span>Status</span>
          </div>

          <div className="challenge-list">
            {data.items.map((challenge) => (
              <Link
                key={challenge.id}
                to={`/challenges/${challenge.id}`}
                className={`challenge-row${challenge.solved ? ' is-solved' : ''}`}
              >
                <span className="challenge-id">{challenge.id}</span>
                <span className="challenge-name">{challenge.name}</span>
                <span className="challenge-category">
                  <CategoryBadge category={challenge.category} meta={meta} />
                </span>
                <span className="challenge-difficulty">
                  <DifficultyBadge difficulty={challenge.difficulty} meta={meta} />
                </span>
                <span className="challenge-points">
                  <strong>{challenge.points}</strong> pts
                </span>
                <span className="challenge-status">
                  {challenge.solved ? (
                    <span className="solved-badge">✓ Solved</span>
                  ) : (
                    <span className="unsolved-mark" aria-hidden="true">
                      —
                    </span>
                  )}
                </span>
              </Link>
            ))}
          </div>

          {data.pages > 1 ? (
            <nav className="pagination" aria-label="Navigasi halaman challenge">
              <button
                type="button"
                className="btn btn-ghost btn-small"
                disabled={data.page <= 1}
                onClick={() => updateParams({ page: String(data.page - 1) })}
              >
                ← Previous
              </button>
              <span className="pagination-info">
                Page {data.page} / {data.pages}
              </span>
              <button
                type="button"
                className="btn btn-ghost btn-small"
                disabled={data.page >= data.pages}
                onClick={() => updateParams({ page: String(data.page + 1) })}
              >
                Next →
              </button>
            </nav>
          ) : null}
        </>
      ) : (
        <EmptyState
          title="Tidak ada challenge yang cocok"
          action={
            canReset ? (
              <button type="button" className="btn btn-primary btn-small" onClick={resetFilters}>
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
