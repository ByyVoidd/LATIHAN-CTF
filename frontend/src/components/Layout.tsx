import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';

const NAV_ITEMS = [
  { to: '/challenges', label: 'Challenges', end: false },
  { to: '/scoreboard', label: 'Scoreboard', end: false },
];

export function Layout() {
  const { user, metaError, logout, reload } = useAuth();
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

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="navbar-inner">
          <Link to="/challenges" className="brand" aria-label="LKS CTF LAB">
            <span className="brand-mark" aria-hidden="true" />
            <span className="brand-name">LKS CTF LAB</span>
          </Link>

          <nav className="nav" aria-label="Navigasi utama">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) => `nav-link${isActive ? ' is-active' : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="nav-account">
            {user ? (
              <>
                <NavLink
                  to="/dashboard"
                  className={({ isActive }) => `nav-user${isActive ? ' is-active' : ''}`}
                  title="Dashboard"
                >
                  <span className="nav-user-name">@{user.username}</span>
                </NavLink>
                <button
                  type="button"
                  className="btn btn-ghost btn-small"
                  onClick={() => void handleLogout()}
                  disabled={loggingOut}
                >
                  {loggingOut ? '...' : 'Logout'}
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost btn-small">
                  Login
                </Link>
                <Link to="/register" className="btn btn-primary btn-small">
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="page">
        {metaError ? (
          <div className="banner banner-error" role="alert">
            <span>{metaError}</span>
            <button type="button" className="btn btn-ghost btn-small" onClick={() => void reload()}>
              Muat ulang
            </button>
          </div>
        ) : null}
        <Outlet />
      </main>

      <footer className="footer">
        <span>LKS CTF Training Lab 2027</span>
        <span>Local training environment</span>
      </footer>
    </div>
  );
}
