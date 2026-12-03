const { chromium } = require('playwright');
const { readFile } = require('node:fs/promises');

async function capture() {
  const [input, output, ready] = process.argv.slice(2);
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    if (input.startsWith('http://')) {
      const response = await page.goto(input, { waitUntil: 'domcontentloaded' });
      if (!response?.ok()) throw new Error(`Page returned ${response?.status()}`);
      if (ready) {
        await page.getByText(ready, { exact: true }).first().waitFor();
        await page.waitForTimeout(2200);
      }
    } else {
      await page.setContent('<body style="background:#111827;color:#e5e7eb;padding:30px"><pre style="font-size:16px;white-space:pre-wrap"></pre></body>');
      const output = await readFile(input, 'utf8');
      await page.locator('pre').evaluate((element, log) => { element.textContent = log; }, output);
    }
    await page.screenshot({ path: output, fullPage: true });
  } finally {
    await browser.close();
  }
}

capture().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
