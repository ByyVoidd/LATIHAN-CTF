import type { ActivityItem, CategoryMeta, DifficultyMeta, Meta } from '../types';

export function difficultyMeta(meta: Meta | null, key: string): DifficultyMeta | null {
  return meta?.difficulties.find((item) => item.key === key) ?? null;
}

export function difficultyLabel(meta: Meta | null, key: string): string {
  return difficultyMeta(meta, key)?.label ?? key;
}

export function categoryMeta(meta: Meta | null, key: string): CategoryMeta | null {
  return meta?.categories.find((item) => item.key === key) ?? null;
}

export function categoryLabel(meta: Meta | null, key: string): string {
  return categoryMeta(meta, key)?.label ?? key;
}

export function categoryPrefix(meta: Meta | null, key: string): string {
  return categoryMeta(meta, key)?.id_prefix ?? key.slice(0, 3).toUpperCase();
}

export function totalCatalogChallenges(meta: Meta | null): number {
  if (!meta) return 0;
  const perCategory = meta.difficulties.reduce((sum, item) => sum + item.per_category, 0);
  return perCategory * meta.categories.length;
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat('id-ID').format(value);
}

export interface ChallengeQueryParams {
  category?: string;
  difficulty?: string;
  status?: string;
  q?: string;
  page?: number;
  limit?: number;
  sort?: string;
}

export function buildChallengeQuery(params: ChallengeQueryParams): string {
  const search = new URLSearchParams();
  const orderedKeys: Array<keyof ChallengeQueryParams> = [
    'category',
    'difficulty',
    'status',
    'q',
    'page',
    'limit',
    'sort',
  ];
  for (const key of orderedKeys) {
    const value = params[key];
    if (value === undefined || value === null || value === '') continue;
    search.set(key, String(value));
  }
  const query = search.toString();
  return query ? `/api/challenges?${query}` : '/api/challenges';
}

export type CategoryCounts = Record<string, number | null>;

export function visibleCategories(meta: Meta | null, counts: CategoryCounts | null): CategoryMeta[] {
  if (!meta || !counts) return [];
  return meta.categories.filter((category) => {
    if (!(category.key in counts)) return false;
    const count = counts[category.key];
    return count === null || count > 0;
  });
}

export function catalogTotalFromCounts(counts: CategoryCounts | null): number | null {
  if (!counts) return null;
  const values = Object.values(counts);
  if (values.length === 0 || values.some((value) => value === null)) return null;
  return values.reduce<number>((sum, value) => sum + (value ?? 0), 0);
}

export function activityDescription(item: ActivityItem): string {
  if (item.type === 'solved') {
    return 'Menyelesaikan challenge';
  }
  if (item.type === 'hint_unlocked') {
    return 'Membuka hint untuk';
  }
  return 'Aktivitas pada';
}

export function safeNextPath(raw: string | null | undefined): string {
  if (!raw) return '/';
  if (!raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) return '/';
  return raw;
}
