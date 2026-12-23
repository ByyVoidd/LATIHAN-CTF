import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';

import { ApiError, api, getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { CategoryBadge, DifficultyBadge } from '../components/Badges';
import { ErrorPanel, LoadingPanel } from '../components/Feedback';
import { MarkdownContent } from '../components/MarkdownContent';
import { formatBytes } from '../lib/format';
import type {
  ChallengeDetail,
  HintUnlockResponse,
  NextHint,
  Review,
  SubmitResponse,
} from '../types';

interface Feedback {
  kind: 'success' | 'error' | 'info';
  text: string;
}

export function ChallengeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user, meta, refreshUser } = useAuth();

  const [detail, setDetail] = useState<ChallengeDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  const [flagInput, setFlagInput] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<Feedback | null>(null);

  const [unlockingId, setUnlockingId] = useState<number | null>(null);
  const [hintError, setHintError] = useState<string | null>(null);

  const [review, setReview] = useState<Review | null>(null);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);

  useEffect(() => {
    setDetail(null);
    setError(null);
    setFeedback(null);
    setFlagInput('');
    setHintError(null);
    setReview(null);
    setReviewError(null);

    if (!id) {
      setLoading(false);
      setError('ID challenge tidak ditemukan.');
      return;
    }

    let cancelled = false;
    setLoading(true);
    api
      .get<ChallengeDetail>(`/api/challenges/${encodeURIComponent(id)}`)
      .then((response) => {
        if (!cancelled) setDetail(response);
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
  }, [id, user?.id, retryKey]);

  const refreshDetail = useCallback(async () => {
    if (!id) return;
    try {
      const fresh = await api.get<ChallengeDetail>(`/api/challenges/${encodeURIComponent(id)}`);
      setDetail(fresh);
    } catch {
      // Keep the current detail visible. The action feedback already explains the result.
    }
  }, [id]);

  const loadReview = useCallback(async () => {
    if (!id) return;
    setReviewLoading(true);
    setReviewError(null);
    try {
      const response = await api.get<Review>(`/api/challenges/${encodeURIComponent(id)}/review`);
      setReview(response);
    } catch (caught: unknown) {
      setReviewError(getErrorMessage(caught));
    } finally {
      setReviewLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (detail?.solved && detail.id && id) {
      setReview(null);
      void loadReview();
    } else {
      setReview(null);
      setReviewError(null);
    }
  }, [detail?.solved, detail?.id, id, loadReview]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!detail || submitting) return;
    const value = flagInput.trim();
    if (!value) return;

    setSubmitting(true);
    setFeedback(null);
    try {
      const result = await api.post<SubmitResponse>(
        `/api/challenges/${encodeURIComponent(detail.id)}/submit`,
        { flag: value },
      );

      if (result.status === 'correct') {
        setFeedback({
          kind: 'success',
          text: `Benar! Kamu mendapat +${result.points_awarded} poin. Total skor: ${result.total_score}.`,
        });
        setFlagInput('');
        await refreshDetail();
      } else if (result.status === 'already_solved') {
        setFeedback({
          kind: 'info',
          text: 'Challenge ini sudah kamu selesaikan. Poin tambahan tidak diberikan.',
        });
        setFlagInput('');
        await refreshDetail();
      } else {
        setFeedback({ kind: 'error', text: 'Flag belum benar. Periksa kembali langkah analisis kamu.' });
      }
    } catch (caught: unknown) {
      if (caught instanceof ApiError) {
        if (caught.status === 401) {
          setFeedback({ kind: 'error', text: 'Sesi kamu berakhir. Silakan masuk kembali.' });
          void refreshUser();
        } else if (caught.status === 429) {
          const wait = caught.retryAfter ? ` Coba lagi dalam ${caught.retryAfter} detik.` : '';
          setFeedback({ kind: 'error', text: `${caught.message}${wait}` });
        } else {
          setFeedback({ kind: 'error', text: caught.message });
        }
      } else {
        setFeedback({ kind: 'error', text: getErrorMessage(caught) });
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleUnlockHint(hint: NextHint) {
    if (!detail || unlockingId !== null) return;
    setUnlockingId(hint.id);
    setHintError(null);
    try {
      await api.post<HintUnlockResponse>(
        `/api/challenges/${encodeURIComponent(detail.id)}/hints/${hint.id}/unlock`,
      );
      await refreshDetail();
    } catch (caught: unknown) {
      setHintError(getErrorMessage(caught));
      if (caught instanceof ApiError && caught.status === 401) {
        void refreshUser();
      }
    } finally {
      setUnlockingId(null);
    }
  }

  if (loading) {
    return <LoadingPanel label="Memuat challenge..." />;
  }

  if (error || !detail) {
    return (
      <>
        <Link to="/challenges" className="back-link">
          ← Challenges
        </Link>
        <ErrorPanel
          title="Challenge tidak dapat dimuat"
          message={error ?? 'Challenge tidak ditemukan.'}
          onRetry={() => setRetryKey((value) => value + 1)}
        />
      </>
    );
  }

  const nextHint = detail.next_hint;
  const hasLockedHints = detail.hint_count > detail.unlocked_hints.length;
  const loginNext = encodeURIComponent(`/challenges/${detail.id}`);

  return (
    <div className="detail-page">
      <Link to="/challenges" className="back-link">
        ← Challenges
      </Link>

      <div className="detail-grid">
        <article className="panel detail-main">
          <header className="detail-head">
            <div className="detail-badges">
              <span className="challenge-id">{detail.id}</span>
              <CategoryBadge category={detail.category} meta={meta} />
              <DifficultyBadge difficulty={detail.difficulty} meta={meta} />
              {detail.solved ? <span className="solved-badge">✓ Solved</span> : null}
            </div>
            <h1>{detail.name}</h1>
            <p className="detail-meta-line">
              <strong>{detail.points} pts</strong>
              <span>{detail.author}</span>
              <span>v{detail.version}</span>
              <span>{detail.solved ? 'Sudah diselesaikan' : 'Belum diselesaikan'}</span>
            </p>
          </header>

          <section className="detail-section">
            <h2>Deskripsi</h2>
            {detail.scenario ? <p className="briefing-text">{detail.scenario}</p> : null}
            <MarkdownContent>{detail.description}</MarkdownContent>
          </section>

          {detail.objectives.length > 0 ? (
            <section className="detail-section">
              <h2>Objective</h2>
              <ul className="check-list">
                {detail.objectives.map((objective) => (
                  <li key={objective}>
                    <span className="check-mark" aria-hidden="true">
                      ▸
                    </span>
                    <span>{objective}</span>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <section className="detail-section">
            <div className="section-heading">
              <h2>Files</h2>
              <span className="muted">{detail.files.length} file</span>
            </div>
            {detail.files.length > 0 ? (
              <ul className="file-list">
                {detail.files.map((file) => (
                  <li key={file.id} className="file-item">
                    <div className="file-info">
                      <span className="file-icon" aria-hidden="true">
                        ↓
                      </span>
                      <div>
                        <strong>{file.display_name}</strong>
                        <span className="file-meta">
                          {formatBytes(file.size_bytes)} <span aria-hidden="true">·</span>{' '}
                          {file.content_type} <span aria-hidden="true">·</span> SHA-256{' '}
                          <code title={file.sha256}>{file.sha256.slice(0, 12)}…</code>
                        </span>
                      </div>
                    </div>
                    <a
                      className="btn btn-ghost btn-small"
                      href={`/api/challenges/${encodeURIComponent(detail.id)}/files/${file.id}`}
                      download={file.display_name}
                    >
                      Unduh
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">
                Challenge ini tidak memiliki file unduhan. Gunakan target lab atau informasi pada
                deskripsi.
              </p>
            )}
          </section>

          <section className="detail-section" id="hints">
            <div className="section-heading">
              <h2>Hints</h2>
              <span className="muted">
                {detail.unlocked_hints.length}/{detail.hint_count} unlocked
              </span>
            </div>

            {detail.hint_count === 0 ? (
              <p className="muted">Challenge ini tidak memiliki hint.</p>
            ) : (
              <>
                {detail.unlocked_hints.length > 0 ? (
                  <div className="hint-list">
                    {detail.unlocked_hints.map((hint) => (
                      <div className="hint-item" key={hint.id}>
                        <span className="hint-num" aria-hidden="true">
                          {String(hint.sequence).padStart(2, '0')}
                        </span>
                        <div>
                          <span className="hint-label">Hint {hint.sequence}</span>
                          <p>{hint.text}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}

                {nextHint && user ? (
                  <div className="hint-next">
                    <p>
                      Hint <strong>#{nextHint.sequence}</strong> masih terkunci. Hint dibuka berurutan
                      dan tidak mengurangi poin.
                    </p>
                    <button
                      type="button"
                      className="btn btn-ghost btn-small"
                      onClick={() => void handleUnlockHint(nextHint)}
                      disabled={unlockingId !== null}
                    >
                      {unlockingId === nextHint.id ? 'Membuka hint...' : `Buka hint ${nextHint.sequence}`}
                    </button>
                  </div>
                ) : null}

                {hasLockedHints && !user ? (
                  <div className="hint-next">
                    <p>Masuk untuk membuka hint berikutnya secara bertahap.</p>
                    <Link className="btn btn-ghost btn-small" to={`/login?next=${loginNext}`}>
                      Login
                    </Link>
                  </div>
                ) : null}

                {!hasLockedHints ? (
                  <p className="muted hint-complete">Semua hint sudah dibuka. Waktunya uji analisismu.</p>
                ) : null}

                {hintError ? (
                  <div className="alert alert-error" role="alert">
                    {hintError}
                  </div>
                ) : null}
              </>
            )}
          </section>

          <section className="detail-section submit-panel" id="submit">
            <div className="section-heading">
              <h2>Submit Flag</h2>
            </div>

            {detail.solved ? (
              <div className="solve-success" role="status">
                <span className="solve-mark" aria-hidden="true">
                  ✓
                </span>
                <div>
                  <strong>Challenge selesai.</strong>
                  <p>Pembahasan sudah terbuka di bagian bawah halaman ini.</p>
                </div>
                <a href="#review" className="btn btn-ghost btn-small">
                  Lihat pembahasan
                </a>
              </div>
            ) : user ? (
              <form className="flag-form" onSubmit={handleSubmit}>
                <label htmlFor="flag-input" className="field-label">
                  Flag
                </label>
                <div className="flag-row">
                  <input
                    id="flag-input"
                    className="mono-input"
                    type="text"
                    value={flagInput}
                    onChange={(event) => setFlagInput(event.target.value)}
                    placeholder="LKS{...}"
                    autoComplete="off"
                    autoCapitalize="none"
                    spellCheck={false}
                    maxLength={meta?.limits.flag_max_length ?? 200}
                    disabled={submitting}
                  />
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={submitting || !flagInput.trim()}
                  >
                    {submitting ? 'Memeriksa...' : 'Submit flag'}
                  </button>
                </div>
                <p className="field-hint">
                  Format: LKS{'{...}'} · Perbandingan case-sensitive · Jawaban salah tidak mengurangi
                  poin.
                </p>
              </form>
            ) : (
              <div className="login-cta">
                <p>Masuk untuk mengirim flag, membuka hint, dan menyimpan progres challenge ini.</p>
                <div className="login-cta-actions">
                  <Link to={`/login?next=${loginNext}`} className="btn btn-primary btn-small">
                    Login
                  </Link>
                  <Link to={`/register?next=${loginNext}`} className="btn btn-ghost btn-small">
                    Register
                  </Link>
                </div>
              </div>
            )}

            {feedback ? (
              <div
                className={`alert alert-${feedback.kind}`}
                role={feedback.kind === 'error' ? 'alert' : 'status'}
              >
                {feedback.text}
              </div>
            ) : null}
          </section>

          {detail.solved ? (
            <section className="detail-section review-panel" id="review">
              <div className="section-heading">
                <h2>Pembahasan</h2>
                <span className="muted">Terbuka setelah solved</span>
              </div>
              {reviewLoading ? (
                <div className="review-loading" role="status">
                  <div className="spinner" aria-hidden="true" />
                  <span>Memuat pembahasan...</span>
                </div>
              ) : reviewError ? (
                <div className="alert alert-error" role="alert">
                  <span>{reviewError}</span>
                  <button
                    type="button"
                    className="btn btn-ghost btn-small"
                    onClick={() => void loadReview()}
                  >
                    Coba lagi
                  </button>
                </div>
              ) : review ? (
                <>
                  <MarkdownContent>{review.writeup_md}</MarkdownContent>
                  <div className="review-objectives">
                    <h3>Yang kamu latih</h3>
                    <ul className="chip-list">
                      {review.learning_objectives.map((item) => (
                        <li key={item} className="chip">
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </>
              ) : null}
            </section>
          ) : null}
        </article>

        <aside className="detail-side">
          <section className="side-box">
            <div className="side-points">
              {detail.points}
              <span>points</span>
            </div>
            <div className={`status-line${detail.solved ? ' is-solved' : ''}`}>
              <span aria-hidden="true">{detail.solved ? '✓' : '○'}</span>
              {detail.solved ? 'Sudah diselesaikan' : 'Belum diselesaikan'}
            </div>
            <div className="score-facts">
              <div>
                <span>Hints</span>
                <strong>
                  {detail.unlocked_hints.length}/{detail.hint_count}
                </strong>
              </div>
              <div>
                <span>Files</span>
                <strong>{detail.files.length}</strong>
              </div>
            </div>
          </section>

          {detail.lab ? (
            <section className="side-box">
              <h2>Lab target</h2>
              <code className="lab-target">{detail.lab.target}</code>
              <p className="side-note">
                Layanan berjalan di container terpisah dan hanya bind ke loopback mesin lokal.
              </p>
            </section>
          ) : null}

          {detail.topics.length > 0 || detail.tools.length > 0 || detail.learning_objectives.length > 0 ? (
            <section className="side-box">
              {detail.topics.length > 0 ? (
                <>
                  <h2>Topics</h2>
                  <ul className="chip-list">
                    {detail.topics.map((topic) => (
                      <li key={topic} className="chip">
                        {topic}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}

              {detail.tools.length > 0 ? (
                <>
                  <h2 className="side-subhead">Tools</h2>
                  <ul className="chip-list">
                    {detail.tools.map((tool) => (
                      <li key={tool} className="chip chip-tool">
                        {tool}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}

              {detail.learning_objectives.length > 0 ? (
                <>
                  <h2 className="side-subhead">Learning objectives</h2>
                  <ul className="side-list">
                    {detail.learning_objectives.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </>
              ) : null}
            </section>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
