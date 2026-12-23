import { describe, expect, it } from 'vitest';

import type { Meta } from '../types';
import {
  activityDescription,
  buildChallengeQuery,
  catalogTotalFromCounts,
  categoryPrefix,
  formatBytes,
  safeNextPath,
  totalCatalogChallenges,
  visibleCategories,
} from './format';

const meta: Meta = {
  app_name: 'LKS CTF Training Lab 2027',
  max_points: 31500,
  registration_enabled: true,
  limits: {
    flag_max_length: 200,
    username_min_length: 3,
    username_max_length: 32,
    password_min_length: 10,
    page_size_default: 12,
    page_size_max: 50,
  },
  categories: [
    { key: 'web', label: 'Web Exploitation', description: '', order: 1, id_prefix: 'WEB' },
    { key: 'pwn', label: 'Pwn', description: '', order: 2, id_prefix: 'PWN' },
  ],
  difficulties: [
    { key: 'easy', label: 'Easy', points: 100, per_category: 5, order: 1 },
    { key: 'medium', label: 'Medium', points: 250, per_category: 5, order: 2 },
    { key: 'hard', label: 'Hard', points: 500, per_category: 3, order: 3 },
    { key: 'expert', label: 'Expert', points: 1000, per_category: 2, order: 4 },
  ],
};

describe('format helpers', () => {
  it('builds challenge queries in a stable order and skips empty values', () => {
    expect(
      buildChallengeQuery({
        category: 'web',
        difficulty: 'easy',
        status: undefined,
        q: 'header test',
        page: 2,
        limit: 12,
      }),
    ).toBe('/api/challenges?category=web&difficulty=easy&q=header+test&page=2&limit=12');

    expect(buildChallengeQuery({})).toBe('/api/challenges');
  });

  it('computes total catalog challenges from centralized meta', () => {
    expect(totalCatalogChallenges(meta)).toBe(30);
    expect(totalCatalogChallenges(null)).toBe(0);
  });

  it('formats byte sizes', () => {
    expect(formatBytes(512)).toBe('512 B');
    expect(formatBytes(2048)).toBe('2.0 KB');
    expect(formatBytes(1024 * 1024)).toBe('1.0 MB');
    expect(formatBytes(-1)).toBe('0 B');
  });

  it('rejects unsafe redirect targets', () => {
    expect(safeNextPath('/challenges/WEB-001')).toBe('/challenges/WEB-001');
    expect(safeNextPath(null)).toBe('/');
    expect(safeNextPath('https://evil.example')).toBe('/');
    expect(safeNextPath('//evil.example')).toBe('/');
    expect(safeNextPath('/\\evil.example')).toBe('/');
  });

  it('hides categories without active challenges and includes fallback categories on request failure', () => {
    const extendedMeta: Meta = {
      ...meta,
      categories: [
        ...meta.categories,
        { key: 'osint', label: 'OSINT', description: '', order: 3, id_prefix: 'OSINT' },
      ],
    };
    expect(visibleCategories(extendedMeta, { web: 15, pwn: 15, osint: 0 })).toEqual(meta.categories);
    expect(visibleCategories(extendedMeta, { web: 15, pwn: null, osint: 0 })).toHaveLength(2);
    expect(visibleCategories(extendedMeta, null)).toEqual([]);
    expect(catalogTotalFromCounts({ web: 15, forensics: 15, pwn: 15 })).toBe(45);
    expect(catalogTotalFromCounts({ web: 15, pwn: null })).toBeNull();
  });

  it('returns category prefixes and activity descriptions', () => {
    expect(categoryPrefix(meta, 'web')).toBe('WEB');
    expect(categoryPrefix(meta, 'unknown')).toBe('UNK');
    expect(
      activityDescription({
        id: 1,
        type: 'solved',
        challenge_id: 'WEB-001',
        challenge_name: 'Test',
        category: 'web',
        difficulty: 'easy',
        metadata: { points: 100 },
        created_at: '2026-12-22T00:00:00Z',
      }),
    ).toBe('Menyelesaikan challenge');
  });
});
