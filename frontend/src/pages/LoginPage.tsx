import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { LoadingPanel } from '../components/Feedback';
import { safeNextPath } from '../lib/format';

export function LoginPage() {
  const { user, loading, login, meta } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const next = safeNextPath(searchParams.get('next'));

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && user) {
      navigate(next, { replace: true });
    }
  }, [loading, user, next, navigate]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await login(username.trim(), password);
      navigate(next, { replace: true });
    } catch (caught: unknown) {
      setError(getErrorMessage(caught));
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return <LoadingPanel label="Memeriksa sesi..." />;
  }

  if (user) {
    return <LoadingPanel label="Mengalihkan..." />;
  }

  const registerHref = next === '/' ? '/register' : `/register?next=${encodeURIComponent(next)}`;
  const usernameMax = meta?.limits.username_max_length ?? 32;

  return (
    <div className="auth-wrap">
      <div className="panel auth-card">
        <Link to="/" className="auth-back">
          ← LKS CTF LAB
        </Link>
        <p className="eyebrow">Masuk</p>
        <h1>Lanjutkan latihan.</h1>
        <p className="auth-lead">
          Gunakan akun lokal yang kamu buat di mesin ini. Tidak ada data yang dikirim ke layanan
          eksternal.
        </p>

        {error ? (
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        ) : null}

        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="form-field">
            <span>Username</span>
            <input
              type="text"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              maxLength={usernameMax}
              placeholder="nama_peserta"
              required
              autoFocus
            />
          </label>
          <label className="form-field">
            <span>Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              maxLength={128}
              placeholder="••••••••••"
              required
            />
          </label>
          <button
            type="submit"
            className="btn btn-primary btn-block"
            disabled={submitting || !username.trim() || !password}
          >
            {submitting ? 'Memeriksa...' : 'Masuk'}
          </button>
        </form>

        <p className="auth-switch">
          Belum punya akun lokal?{' '}
          <Link to={registerHref} className="text-link">
            Daftar
          </Link>
        </p>
      </div>
    </div>
  );
}
