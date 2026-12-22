import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { expect, test } from '@playwright/test';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CHALLENGE_ID = 'WEB-002';
const CHALLENGE_NAME = 'Header Trio';
const HINT_ONE = 'Header kustom berada di blok header, sebelum baris kosong pertama.';
const HINT_TWO = 'Ada tiga header dengan awalan X-Diag-. Perhatikan nama masing-masing.';
const ARTIFACT = path.resolve(
  HERE,
  '../../challenges/web/easy/web-002-header-trio/public/proxy_headers.txt',
);
const SCREENSHOT_DIR = path.resolve(HERE, '../test-results/screenshots');

function solvedFlag(): string {
  const raw = fs.readFileSync(ARTIFACT, 'utf8');
  const head = raw.split(/\r?\n\r?\n/, 1)[0];
  const headers = new Map<string, string>();
  for (const line of head.split(/\r?\n/).slice(1)) {
    const index = line.indexOf(':');
    if (index === -1) continue;
    headers.set(line.slice(0, index).trim().toLowerCase(), line.slice(index + 1).trim());
  }
  const method = headers.get('x-diag-method');
  const service = headers.get('x-diag-service');
  const region = headers.get('x-diag-region');
  if (!method || !service || !region) throw new Error('Header X-Diag tidak lengkap pada artefak.');
  return `LKS{${method}_${service}_${region}}`;
}

test('alur peserta: daftar, login, buka hint, submit, review, dashboard, scoreboard', async ({ page }) => {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const flag = solvedFlag();
  const username = `smoke_${Date.now()}`;
  const password = 'SmokeTestPass123!';

  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Latih cara berpikir. Bukan hafalan flag.' })).toBeVisible();
  await expect(page.getByText('Enam disiplin. Satu cara berpikir.')).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '01-landing.png'), fullPage: true });

  await page.goto(`/register?next=%2Fchallenges%2F${CHALLENGE_ID}`);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Ulangi password').fill(password);
  await page.getByRole('button', { name: 'Daftar dan mulai' }).click();

  await expect(page).toHaveURL(new RegExp(`/challenges/${CHALLENGE_ID}$`));
  await expect(page.getByRole('heading', { level: 1, name: CHALLENGE_NAME })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Buka hint 1' })).toBeVisible();

  let bodyText = await page.locator('body').innerText();
  expect(bodyText).not.toContain(flag);
  expect(bodyText).not.toContain('Pembahasan');
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '02-challenge-before.png'), fullPage: true });

  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Unduh' }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe('proxy_headers.txt');

  await page.getByRole('button', { name: 'Buka hint 1' }).click();
  await expect(page.getByText(HINT_ONE)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Buka hint 2' })).toBeVisible();
  await page.getByRole('button', { name: 'Buka hint 2' }).click();
  await expect(page.getByText(HINT_TWO)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Buka hint 3' })).toBeVisible();

  await page.getByLabel('Flag').fill('LKS{wrong_flag_for_smoke_test}');
  await page.getByRole('button', { name: 'Submit flag' }).click();
  await expect(page.getByText('Flag belum benar. Periksa kembali langkah analisis kamu.')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toHaveCount(0);

  await page.getByLabel('Flag').fill(flag);
  await page.getByRole('button', { name: 'Submit flag' }).click();
  await expect(page.getByText(/Benar! Kamu mendapat \+100 poin/)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toBeVisible();
  await expect(page.getByText('Header kustom adalah bagian dari respons HTTP', { exact: false }).first()).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);

  bodyText = await page.locator('body').innerText();
  expect(bodyText).not.toContain(flag);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '03-challenge-solved.png'), fullPage: true });

  // Logout then login again to verify the local login flow and preserved progress.
  await page.getByRole('button', { name: 'Keluar' }).click();
  await expect(page.getByRole('link', { name: 'Masuk' }).first()).toBeVisible();
  await page.goto(`/login?next=%2Fchallenges%2F${CHALLENGE_ID}`);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Masuk', exact: true }).click();
  await expect(page).toHaveURL(new RegExp(`/challenges/${CHALLENGE_ID}$`));
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);

  await page.getByRole('link', { name: 'Dashboard', exact: true }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { name: `Halo, ${username}.` })).toBeVisible();
  await expect(page.locator('.stat-card').filter({ hasText: 'Total skor' })).toContainText('100');
  await expect(page.locator('.stat-card').filter({ hasText: 'Challenge selesai' })).toContainText('1');
  await expect(page.getByText(CHALLENGE_NAME).first()).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '04-dashboard.png'), fullPage: true });

  await page.getByRole('link', { name: 'Scoreboard', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Ranking peserta.' })).toBeVisible();
  const row = page.getByRole('row').filter({ hasText: username });
  await expect(row).toBeVisible();
  await expect(row).toContainText('100');
  await expect(row).toContainText('kamu');
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '05-scoreboard.png'), fullPage: true });
});

test('guest dapat melihat challenge dan diarahkan untuk masuk saat submit', async ({ page }) => {
  await page.goto('/challenges');
  await expect(page.getByRole('heading', { name: 'Pilih target. Mulai investigasi.' })).toBeVisible();
  await expect(page.getByText(CHALLENGE_NAME)).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '06-challenge-browser.png'), fullPage: true });

  await page.getByRole('link', { name: new RegExp(CHALLENGE_NAME) }).click();
  await expect(page.getByRole('heading', { level: 1, name: CHALLENGE_NAME })).toBeVisible();
  await expect(page.getByText('Masuk untuk mengirim flag, membuka hint, dan menyimpan progres challenge ini.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);
});

test('halaman login dan tampilan mobile dapat dirender', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/login');
  await expect(page.getByRole('heading', { name: 'Lanjutkan latihan.' })).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '07-login-mobile.png'), fullPage: true });

  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Latih cara berpikir. Bukan hafalan flag.' })).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '08-landing-mobile.png'), fullPage: true });
});
