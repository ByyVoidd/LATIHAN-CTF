import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { expect, test, type Page } from '@playwright/test';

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

function watchProblems(page: Page): string[] {
  const problems: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(`console: ${message.text()}`);
  });
  page.on('pageerror', (error) => {
    problems.push(`pageerror: ${error.message}`);
  });
  page.on('requestfailed', (request) => {
    const reason = request.failure()?.errorText ?? '';
    if (reason.includes('ERR_ABORTED')) return;
    problems.push(`requestfailed: ${request.method()} ${request.url()} ${reason}`);
  });
  page.on('response', (response) => {
    if (response.status() >= 400) {
      problems.push(`http ${response.status()}: ${response.url()}`);
    }
  });
  return problems;
}

test('alur peserta: daftar, login, hint, submit, review, dashboard, scoreboard', async ({ page }) => {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const problems = watchProblems(page);
  const flag = solvedFlag();
  const username = `smoke_${Date.now()}`;
  const password = 'SmokeTestPass123!';

  await page.goto('/');
  await expect(page).toHaveURL(/\/challenges$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Challenges' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Web Exploitation', exact: true })).toBeVisible();
  const categoryTabs = page.getByRole('group', { name: 'Kategori challenge' });
  await expect(categoryTabs).not.toContainText('OSINT');
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '01-challenges-guest.png'), fullPage: true });

  await page.goto(`/register?next=%2Fchallenges%2F${CHALLENGE_ID}`);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Ulangi password').fill(password);
  await page.getByRole('button', { name: 'Register', exact: true }).click();

  await expect(page).toHaveURL(new RegExp(`/challenges/${CHALLENGE_ID}$`));
  await expect(page.getByRole('heading', { level: 1, name: CHALLENGE_NAME })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Buka hint 1' })).toBeVisible();

  let bodyText = await page.locator('body').innerText();
  expect(bodyText).not.toContain(flag);
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toHaveCount(0);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '02-challenge-before.png'),
    fullPage: true,
  });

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
  await expect(
    page.getByText('Flag belum benar. Periksa kembali langkah analisis kamu.'),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toHaveCount(0);

  await page.getByLabel('Flag').fill(flag);
  await page.getByRole('button', { name: 'Submit flag' }).click();
  await expect(page.getByText(/Benar! Kamu mendapat \+100 poin/)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toBeVisible();
  await expect(
    page.getByText('Header kustom adalah bagian dari respons HTTP', { exact: false }).first(),
  ).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);

  bodyText = await page.locator('body').innerText();
  expect(bodyText).not.toContain(flag);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '03-challenge-solved.png'),
    fullPage: true,
  });

  // Logout then login again to verify the local login flow and preserved progress.
  await page.getByRole('button', { name: 'Logout' }).click();
  await expect(page.getByRole('link', { name: 'Login', exact: true }).first()).toBeVisible();
  await page.goto(`/login?next=%2Fchallenges%2F${CHALLENGE_ID}`);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Login', exact: true }).click();
  await expect(page).toHaveURL(new RegExp(`/challenges/${CHALLENGE_ID}$`));
  await expect(page.getByRole('heading', { name: 'Pembahasan', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);

  await page.getByRole('link', { name: 'LKS CTF LAB' }).click();
  await expect(page).toHaveURL(/\/challenges$/);
  await expect(page.locator('.header-stat').filter({ hasText: 'Total challenges' })).toContainText(
    '75',
  );
  await expect(page.locator('.header-stat').filter({ hasText: 'Solved' })).toContainText('1');
  await expect(
    page.locator('.challenge-row').filter({ hasText: CHALLENGE_NAME }),
  ).toContainText('Solved');

  await page.getByRole('link', { name: `@${username}` }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole('heading', { level: 1, name: `@${username}` })).toBeVisible();
  await expect(page.locator('.stat-card').filter({ hasText: 'Total points' })).toContainText('100');
  await expect(page.locator('.stat-card').filter({ hasText: 'Solved challenges' })).toContainText(
    '1/75',
  );
  await expect(page.getByText(CHALLENGE_NAME).first()).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '04-dashboard.png'), fullPage: true });

  await page.getByRole('link', { name: 'Scoreboard', exact: true }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Scoreboard' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Rank' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Username' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Score' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Solved challenges' })).toBeVisible();
  const row = page.getByRole('row').filter({ hasText: username });
  await expect(row).toBeVisible();
  await expect(row).toContainText('100');
  await expect(row).toContainText('kamu');
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '05-scoreboard.png'), fullPage: true });

  expect(problems).toEqual([]);
});

test('guest dapat memfilter, mencari, membuka detail, dan melihat scoreboard', async ({ page }) => {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const problems = watchProblems(page);

  await page.goto('/challenges');
  await expect(page.getByRole('heading', { level: 1, name: 'Challenges' })).toBeVisible();
  const categoryTabs = page.getByRole('group', { name: 'Kategori challenge' });
  for (const label of [
    'All',
    'Web Exploitation',
    'Digital Forensics',
    'Cryptography',
    'Reverse Engineering',
    'Pwn',
  ]) {
    await expect(categoryTabs.getByRole('button', { name: label, exact: true })).toBeVisible();
  }
  await expect(categoryTabs).not.toContainText('OSINT');
  await expect(page.getByText(CHALLENGE_NAME).first()).toBeVisible();
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '06-challenge-browser.png'),
    fullPage: true,
  });

  await Promise.all([
    page.waitForResponse(
      (response) =>
        response.url().includes('/api/challenges?') && response.url().includes('category=pwn'),
    ),
    categoryTabs.getByRole('button', { name: 'Pwn', exact: true }).click(),
  ]);
  await expect(page).toHaveURL(/category=pwn/);
  await expect(page.locator('.challenge-row').first()).toContainText('PWN-001');
  await expect(page.locator('.challenge-row')).not.toContainText([CHALLENGE_ID]);

  await Promise.all([
    page.waitForResponse(
      (response) =>
        response.url().includes('/api/challenges?') &&
        response.url().includes('category=pwn') &&
        response.url().includes('difficulty=easy'),
    ),
    page.getByLabel('Difficulty').selectOption('easy'),
  ]);
  await expect(page).toHaveURL(/category=pwn/);
  await expect(page).toHaveURL(/difficulty=easy/);
  const difficultyBadges = page.locator('.challenge-row .difficulty-badge');
  await expect(difficultyBadges.first()).toHaveText('Easy');
  const badgeTexts = await difficultyBadges.allTextContents();
  expect(badgeTexts.length).toBeGreaterThan(0);
  expect(badgeTexts.every((text) => text.trim() === 'Easy')).toBe(true);

  await page.getByRole('button', { name: 'Reset', exact: true }).click();
  await expect(page).toHaveURL(/\/challenges$/);
  await expect(page.getByText(CHALLENGE_NAME).first()).toBeVisible();

  await page.getByLabel('Cari challenge').fill(CHALLENGE_NAME);
  await Promise.all([
    page.waitForResponse(
      (response) =>
        response.url().includes('/api/challenges?') && response.url().includes('q=Header'),
    ),
    page.getByRole('button', { name: 'Search', exact: true }).click(),
  ]);
  await expect(page).toHaveURL(/q=Header/);
  await expect(page.locator('.challenge-row')).toHaveCount(1);
  await expect(page.locator('.challenge-row')).toContainText(CHALLENGE_NAME);

  await page.getByRole('link', { name: new RegExp(CHALLENGE_NAME) }).click();
  await expect(page).toHaveURL(new RegExp(`/challenges/${CHALLENGE_ID}$`));
  await expect(page.getByRole('heading', { level: 1, name: CHALLENGE_NAME })).toBeVisible();
  await expect(
    page.getByText('Masuk untuk mengirim flag, membuka hint, dan menyimpan progres challenge ini.'),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Files', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Hints', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Submit flag' })).toHaveCount(0);

  await page.goto('/scoreboard');
  await expect(page.getByRole('heading', { level: 1, name: 'Scoreboard' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Rank' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Username' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Score' })).toBeVisible();
  await expect(page.getByRole('columnheader', { name: 'Solved challenges' })).toBeVisible();

  expect(problems).toEqual([]);
});

test('tampilan login dan halaman utama dapat dirender di mobile tanpa overflow', async ({
  page,
}) => {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const problems = watchProblems(page);
  await page.setViewportSize({ width: 390, height: 844 });

  await page.goto('/login');
  await expect(page.getByRole('heading', { level: 1, name: 'Login' })).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, '07-login-mobile.png'), fullPage: true });

  await page.goto('/challenges');
  await expect(page.getByRole('heading', { level: 1, name: 'Challenges' })).toBeVisible();
  await expect(page.locator('.challenge-row').first()).toBeVisible();
  await expect(page.getByRole('button', { name: 'Web Exploitation', exact: true })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '08-challenges-mobile.png'),
    fullPage: true,
  });

  await page.goto('/scoreboard');
  await expect(page.getByRole('heading', { level: 1, name: 'Scoreboard' })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '09-scoreboard-mobile.png'),
    fullPage: true,
  });

  await page.goto(`/challenges/${CHALLENGE_ID}`);
  await expect(page.getByRole('heading', { level: 1, name: CHALLENGE_NAME })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, '10-detail-mobile.png'),
    fullPage: true,
  });

  expect(problems).toEqual([]);
});
