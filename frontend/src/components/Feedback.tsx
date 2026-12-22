import type { ReactNode } from 'react';

export function LoadingPanel({ label = 'Memuat data...' }: { label?: string }) {
  return (
    <div className="panel loading-panel" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <div>
        <p className="loading-label">{label}</p>
        <div className="skeleton-line" />
        <div className="skeleton-line skeleton-short" />
      </div>
    </div>
  );
}

export function ErrorPanel({
  message,
  onRetry,
  title = 'Tidak dapat memuat data',
}: {
  message: string;
  onRetry?: () => void;
  title?: string;
}) {
  return (
    <div className="panel error-panel" role="alert">
      <span className="error-mark" aria-hidden="true">
        !
      </span>
      <div>
        <h2>{title}</h2>
        <p>{message}</p>
        {onRetry ? (
          <button type="button" className="btn btn-ghost btn-small" onClick={onRetry}>
            Coba lagi
          </button>
        ) : null}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  children,
  action,
}: {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="panel empty-state">
      <div className="empty-mark" aria-hidden="true">
        ∅
      </div>
      <h2>{title}</h2>
      {children ? <p>{children}</p> : null}
      {action ? <div className="empty-action">{action}</div> : null}
    </div>
  );
}
