import { categoryLabel, difficultyLabel } from '../lib/format';
import type { Meta } from '../types';

export function DifficultyBadge({ difficulty, meta }: { difficulty: string; meta: Meta | null }) {
  return <span className={`badge difficulty-badge diff-${difficulty}`}>{difficultyLabel(meta, difficulty)}</span>;
}

export function CategoryBadge({ category, meta }: { category: string; meta: Meta | null }) {
  return (
    <span className={`badge category-badge cat-${category}`}>
      <span className="category-dot" aria-hidden="true" />
      {categoryLabel(meta, category)}
    </span>
  );
}
