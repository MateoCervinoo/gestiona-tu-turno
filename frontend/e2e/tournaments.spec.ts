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

test("el alta de club indica qué horario corregir y conserva los datos", async ({
  page,
}) => {
  await page.route("**/api/v1/accounts/session", (route) =>
    route.fulfill({ json: { csrf: "test" } }),
  );
  await page.route("**/api/v1/admin/sport-rules", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/admin/clubs", (route) => {
    if (route.request().method() === "GET") return route.fulfill({ json: [] });
    expect(route.request().postDataJSON()).not.toHaveProperty("timezone");
    return route.fulfill({
      status: 400,
      json: {
        code: "validation_error",
        message: "Revisá los datos del formulario.",
        field_errors: {
          openings: [
            {
              end: [
                "El cierre debe ser posterior a la apertura del mismo día.",
              ],
            },
          ],
        },
      },
    });
  });
  await page.goto("http://localhost:5173/administracion/deporte");
  await page.getByLabel("Nombre del club").fill("Club de prueba");
  await page.getByLabel("Enlace al mapa").fill("https://example.invalid/map");
  await page.getByLabel("Apertura").fill("14:00");
  await page.getByLabel("Cierre", { exact: true }).fill("12:00");
  await page
    .getByRole("button", { name: "Agregar horario al formulario" })
    .click();
  await page.getByRole("button", { name: "Guardar club y horarios" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Horario 1 · Fin: El cierre debe ser posterior",
  );
  await expect(page.getByLabel("Nombre del club")).toHaveValue(
    "Club de prueba",
  );
});
