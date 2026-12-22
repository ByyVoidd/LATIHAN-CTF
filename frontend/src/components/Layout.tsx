import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';
import { totalCatalogChallenges } from '../lib/format';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', index: '01', end: true },
  { to: '/challenges', label: 'Challenge', index: '02', end: false },
  { to: '/scoreboard', label: 'Scoreboard', index: '03', end: false },
];

export function Layout() {
  const { user, meta, metaError, logout, reload } = useAuth();
  const location = useLocation();
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [location.pathname]);

  async function handleLogout() {
    setLoggingOut(true);
    try {
      await logout();
    } catch {
      // logout() always clears the local user state, even if the request fails.
    } finally {
      setLoggingOut(false);
    }
  }

  const catalogCount = totalCatalogChallenges(meta);

  return (
    <div className="shell">
      <aside className="sidebar">
        <Link to="/" className="brand" aria-label="LKS CTF Training Lab 2027 — Dashboard">
          <span className="brand-mark" aria-hidden="true">
            &gt;_
          </span>
          <span className="brand-text">
            <span className="brand-title">LKS CTF LAB</span>
            <span className="brand-sub">TRAINING / 2027</span>
          </span>
        </Link>

        <nav className="nav" aria-label="Navigasi utama">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link${isActive ? ' is-active' : ''}`}
            >
              <span className="nav-index" aria-hidden="true">
                {item.index}
              </span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="sidebar-status">
            <span className="pulse-dot" aria-hidden="true" />
            <span>LOCAL LAB ONLINE</span>
          </div>
          <p>
            {catalogCount > 0 ? `${catalogCount} challenge` : 'Katalog challenge'}
            <br />
            6 kategori · 4 level
          </p>
          <p className="sidebar-version">v0.1 · Phase 2</p>
        </div>
      </aside>

      <div className="content">
        <header className="topbar">
          <div className="topbar-inner">
            <div className="topbar-context">
              <span className="pulse-dot" aria-hidden="true" />
              <span>LOCAL TRAINING ENVIRONMENT</span>
              <span className="topbar-sep" aria-hidden="true">
                /
              </span>
              <span className="topbar-addr">127.0.0.1</span>
            </div>
            {user ? (
              <div className="user-box">
                <span className="user-avatar" aria-hidden="true">
                  {user.username.slice(0, 2).toUpperCase()}
                </span>
                <span className="user-copy">
                  <strong>@{user.username}</strong>
                  <small>Peserta</small>
                </span>
                <button
                  type="button"
                  className="btn btn-ghost btn-small"
                  onClick={() => void handleLogout()}
                  disabled={loggingOut}
                >
                  {loggingOut ? 'Keluar...' : 'Keluar'}
                </button>
              </div>
            ) : (
              <div className="auth-actions">
                <Link to="/login" className="btn btn-ghost btn-small">
                  Masuk
                </Link>
                <Link to="/register" className="btn btn-primary btn-small">
                  Daftar
                </Link>
              </div>
            )}
          </div>
        </header>

        <main className="page">
          {metaError ? (
            <div className="boot-banner" role="alert">
              <span>{metaError}</span>
              <button type="button" className="btn btn-ghost btn-small" onClick={() => void reload()}>
                Muat ulang
              </button>
            </div>
          ) : null}
          <Outlet />
        </main>

        <footer className="footer">
          <span>LKS CTF TRAINING LAB 2027</span>
          <span>Lokal · Simulasi · Etis</span>
        </footer>
      </div>
    </div>
  );
}
