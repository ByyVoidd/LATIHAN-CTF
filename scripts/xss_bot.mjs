// Restricted admin bot for WEB-014 Guestbook Ghost.
// Usage: node scripts/xss_bot.mjs http://127.0.0.1:18114
// The bot uses a fresh headless Chrome profile, sets only a dummy admin cookie
// on the challenge origin, blocks every request outside that origin, and exits.

import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.join(HERE, '..', 'frontend', 'package.json'));
const { chromium } = require('@playwright/test');

const rawTarget = process.argv[2];
if (!rawTarget) {
  console.error('Usage: node scripts/xss_bot.mjs http://127.0.0.1:<port>');
  process.exit(2);
}

let target;
try {
  target = new URL(rawTarget);
} catch {
  console.error('Target URL tidak valid.');
  process.exit(2);
}

const allowedPort = target.port && /^\d+$/.test(target.port);
const allowedPath = target.pathname === '/' || target.pathname === '';
if (
  target.protocol !== 'http:' ||
  target.hostname !== '127.0.0.1' ||
  !allowedPort ||
  !allowedPath ||
  target.username ||
  target.password ||
  target.search ||
  target.hash
) {
  console.error('Target harus berupa origin loopback http://127.0.0.1:<port> tanpa path, query, atau kredensial.');
  process.exit(2);
}

const origin = target.origin;
const guestbookUrl = `${origin}/guestbook`;
const port = Number(target.port);
if (port < 1024 || port > 65535 || port === 8000 || port === 5173) {
  console.error('Port target bot tidak diizinkan.');
  process.exit(2);
}

let browser;
let exitCode = 0;
try {
  browser = await chromium.launch({
    channel: 'chrome',
    headless: true,
    args: [
      '--disable-background-networking',
      '--disable-component-update',
      '--disable-default-apps',
      '--disable-domain-reliability',
      '--disable-extensions',
      '--disable-sync',
      '--metrics-recording-only',
      '--no-default-browser-check',
      '--no-first-run',
    ],
  });
  const context = await browser.newContext({
    serviceWorkers: 'block',
    acceptDownloads: false,
    ignoreHTTPSErrors: false,
  });

  // Strict navigation restriction: only the local challenge origin is reachable.
  await context.route('**/*', async (route) => {
    const requestUrl = route.request().url();
    if (requestUrl === origin || requestUrl.startsWith(`${origin}/`)) {
      await route.continue();
      return;
    }
    await route.abort();
  });

  await context.addCookies([
    {
      name: 'admin',
      value: 'yes',
      url: `${origin}/`,
    },
  ]);

  const page = await context.newPage();
  page.on('dialog', (dialog) => dialog.dismiss().catch(() => {}));
  await page.goto(guestbookUrl, { waitUntil: 'load', timeout: 15000 });
  await page.waitForTimeout(3000);
  await context.close();
} catch (error) {
  exitCode = 1;
  console.error(`Admin bot gagal: ${String(error?.message || error).split('\n')[0]}`);
} finally {
  if (browser) {
    await browser.close().catch(() => {});
  }
}
process.exit(exitCode);
