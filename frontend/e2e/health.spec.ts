import { test, expect } from "@playwright/test";

test("la portada consulta el backend por el mismo origen", async ({ page }) => {
  await page.goto("http://localhost:5173");
  await expect(page.getByRole("status")).toHaveText("Servicio disponible");
  const missing = await page.request.get("http://localhost:5173/api/v1/inexistente");
  expect(missing.status()).toBe(404);
  expect((await missing.json()).code).toBe("not_found");
});
