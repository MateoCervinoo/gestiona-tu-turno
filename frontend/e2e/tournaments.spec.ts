import { expect, test } from "@playwright/test";

test("un visitante filtra el calendario y el servidor protege el wizard", async ({
  page,
}) => {
  await page.goto("http://localhost:5173");
  await page.getByRole("link", { name: "Explorar torneos" }).click();
  await page.getByLabel("Fecha").fill("1999-12-31");
  const searched = page.waitForResponse(
    (r) =>
      r.url().includes("/api/v1/tournaments?") &&
      r.url().includes("date=1999-12-31"),
  );
  await page.getByRole("button", { name: "Buscar" }).click();
  expect((await searched).status()).toBe(200);
  await page.getByRole("button", { name: "Ver calendario" }).click();
  await expect(page.getByRole("button", { name: "Ver lista" })).toBeVisible();
  await page.goto("http://localhost:5173/organizaciones/torneos");
  await expect(page.getByRole("alert")).toContainText("Sin permisos");
});
