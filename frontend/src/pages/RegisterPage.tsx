import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { getErrorMessage } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { LoadingPanel } from '../components/Feedback';
import { safeNextPath } from '../lib/format';

export function RegisterPage() {
  const { user, loading, register, meta } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const next = safeNextPath(searchParams.get('next'));

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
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

    const normalizedUsername = username.trim().toLowerCase();
    const minLength = meta?.limits.password_min_length ?? 10;

    if (password.length < minLength) {
      setError(`Password minimal ${minLength} karakter.`);
      return;
    }
    if (password !== confirmPassword) {
      setError('Konfirmasi password belum sama.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await register(normalizedUsername, password);
      navigate(next, { replace: true });
    } catch (caught: unknown) {
      setError(getErrorMessage(caught));
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return <LoadingPanel label="Menyiapkan pendaftaran..." />;
  }

  if (user) {
    return <LoadingPanel label="Mengalihkan..." />;
  }

  const loginHref = next === '/' ? '/login' : `/login?next=${encodeURIComponent(next)}`;
  const usernameMin = meta?.limits.username_min_length ?? 3;
  const usernameMax = meta?.limits.username_max_length ?? 32;
  const passwordMin = meta?.limits.password_min_length ?? 10;
  const registrationDisabled = meta !== null && !meta.registration_enabled;

  return (
    <div className="auth-wrap">
      <div className="panel auth-card">
        <Link to="/" className="auth-back">
          ← LKS CTF LAB
        </Link>
        <p className="eyebrow">Daftar akun lokal</p>
        <h1>Mulai jejak latihanmu.</h1>
        <p className="auth-lead">
          Akun ini hanya tersimpan di database lokal lab. Progres, hint, dan skor akan terikat pada
          akun tersebut.
        </p>

        {registrationDisabled ? (
          <div className="alert alert-info" role="status">
            Pendaftaran akun sedang dinonaktifkan oleh pengelola lab. Hubungi instruktur untuk
            mendapatkan akun.
          </div>
        ) : (
          <>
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
                  minLength={usernameMin}
                  maxLength={usernameMax}
                  placeholder="nama_peserta"
                  required
                  autoFocus
                />
                <small>
                  {usernameMin}–{usernameMax} karakter: huruf kecil, angka, titik, garis bawah, atau
                  tanda hubung.
                </small>
              </label>
              <label className="form-field">
                <span>Password</span>
                <input
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="new-password"
                  minLength={passwordMin}
                  maxLength={128}
                  placeholder="Minimal 10 karakter"
                  required
                />
              </label>
              <label className="form-field">
                <span>Ulangi password</span>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  autoComplete="new-password"
                  minLength={passwordMin}
                  maxLength={128}
                  placeholder="Ketik ulang password"
                  required
                />
              </label>
              <button
                type="submit"
                className="btn btn-primary btn-block"
                disabled={submitting || !username.trim() || !password || !confirmPassword}
              >
                {submitting ? 'Membuat akun...' : 'Daftar dan mulai'}
              </button>
            </form>
          </>
        )}

        <p className="auth-switch">
          Sudah punya akun lokal?{' '}
          <Link to={loginHref} className="text-link">
            Masuk
          </Link>
        </p>
      </div>
    </div>
  );
}
