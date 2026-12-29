import { test, expect } from "@playwright/test";
import { origin } from "./origin";

for (const width of [320, 390, 768, 1280, 1920, 2560]) {
  test(`portada y acceso utilizables a ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: width < 768 ? 800 : 960 });
    await page.goto(origin);
    await expect(page.getByRole("status")).toHaveText("Servicio disponible");
    await page.getByRole("link", { name: "Ingresar" }).click();
    await expect(page.locator('input[type=password]').first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (process.env.E2E_SCREENSHOTS_DIR && [390, 1920].includes(width)) {
      await page.screenshot({ path: `${process.env.E2E_SCREENSHOTS_DIR}/acceso-${width}.png` });
    }
  });
}
