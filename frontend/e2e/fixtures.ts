import { test, expect } from "@playwright/test";

// Every functional scenario also checks the rendered document at its project viewport.
// This is browser-test code; test discovery alone does not execute this assertion.
test.afterEach(async ({ page }) => {
  const size = await page.evaluate(() => ({
    contentWidth: document.documentElement.scrollWidth,
    viewportWidth: document.documentElement.clientWidth,
  }));
  expect
    .soft(size.contentWidth, "The document must not overflow horizontally")
    .toBeLessThanOrEqual(size.viewportWidth);
});

export { test, expect };
