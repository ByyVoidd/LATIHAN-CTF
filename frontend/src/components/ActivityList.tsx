import { Link } from 'react-router-dom';

import { formatDateTime } from '../lib/format';
import type { ActivityItem, Meta } from '../types';
import { CategoryBadge } from './Badges';

export function ActivityList({ items, meta }: { items: ActivityItem[]; meta: Meta | null }) {
  if (items.length === 0) {
    return (
      <div className="activity-empty">
        <p>Belum ada aktivitas.</p>
        <Link to="/challenges" className="text-link">
          Mulai challenge pertamamu →
        </Link>
      </div>
    );
  }

  return (
    <ol className="activity-list">
      {items.map((item) => {
        const isSolved = item.type === 'solved';
        const points = typeof item.metadata?.points === 'number' ? item.metadata.points : null;
        const sequence =
          typeof item.metadata?.sequence === 'number' ? item.metadata.sequence : null;
        return (
          <li key={item.id} className="activity-item">
            <span className={`activity-mark ${isSolved ? 'mark-solved' : 'mark-hint'}`} aria-hidden="true">
              {isSolved ? '✓' : '?'}
            </span>
            <div className="activity-body">
              <p>
                {isSolved ? 'Menyelesaikan ' : 'Membuka hint '}
                {!isSolved && sequence !== null ? <strong>#{sequence} </strong> : null}
                <Link to={`/challenges/${item.challenge_id}`} className="activity-link">
                  {item.challenge_name}
                </Link>
                {isSolved && points !== null ? <span className="points-chip">+{points}</span> : null}
              </p>
              <div className="activity-meta">
                <CategoryBadge category={item.category} meta={meta} />
                <time dateTime={item.created_at}>{formatDateTime(item.created_at)}</time>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
