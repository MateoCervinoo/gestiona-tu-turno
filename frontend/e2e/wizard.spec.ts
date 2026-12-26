import { origin } from "./origin";
import { expect, test } from "@playwright/test";

// Browser flow against the documented DTOs. PostgreSQL exercises the same commands in test_tournaments.
test("el wizard conserva la selección y envía un precio heredado", async ({
  page,
}) => {
  const rule = (id: number, kind: string, label: string) => ({
    id,
    rule: id,
    kind,
    label,
    active: true,
    parameters: {},
  });
  const division = rule(3, "division", "Libre"),
    format = rule(4, "format", "Formato de prueba");
  const category = { id: 9, label: "Tercera" },
    organization = { id: 1, name: "Organización de prueba" };
  const options = {
    admin: false,
    organizations: [organization],
    categories: [category],
    rules: [division, format],
    clubs: [
      {
        id: 1,
        name: "Sede",
        timezone: "UTC",
        openings: [],
        courts: [{ id: 7, name: "Central", active: true }],
      },
    ],
  };
  let created = false,
    version = 1,
    state = "DRAFT";
  let general: Record<string, unknown> = {};
  let windows: Record<string, unknown>[] = [];
  let competitions: Record<string, unknown>[] = [];
  await page.route("**/api/v1/**", async (route) => {
    const req = route.request(),
      path = new URL(req.url()).pathname.split("/api/v1/")[1];
    const method = req.method();
    if (path === "accounts/session")
      return route.fulfill({ json: { csrf: "test", email: null } });
    if (path === "org/tournaments/options")
      return route.fulfill({ json: options });
    if (path === "org/tournaments" && method === "GET")
      return route.fulfill({
        json: created ? [{ id: 1, name: general.name }] : [],
      });
    if (path === "org/tournaments" && method === "POST") {
      general = req.postDataJSON();
      created = true;
      return route.fulfill({ status: 201, json: { id: 1, version } });
    }
    if (path === "org/tournaments/1/configure") {
      const body = req.postDataJSON();
      expect(body.expected_version).toBe(version);
      expect(body.competitions).toEqual([
        {
          division: 3,
          category: 9,
          format: 4,
          capacity: 8,
          price_override: null,
        },
      ]);
      windows = body.windows.map((w: object) => ({
        ...w,
        club: 1,
        club_name: "Sede",
        map_url: "https://example.invalid/map",
        court_name: "Central",
      }));
      competitions = [
        {
          id: 1,
          division,
          format,
          category,
          capacity: 8,
          price_override: null,
          effective_price: 25000,
        },
      ];
      return route.fulfill({ json: { id: 1, version: ++version, state } });
    }
    if (path === "org/tournaments/1/publish") {
      expect(req.postDataJSON().key).toBeTruthy();
      state = "PUBLISHED";
      return route.fulfill({ json: { id: 1, version: ++version, state } });
    }
    if (path === "org/tournaments/1")
      return route.fulfill({
        json: {
          ...general,
          id: 1,
          organization,
          version,
          state,
          windows,
          competitions,
        },
      });
    return route.abort();
  });
  await page.goto(origin + "/organizaciones/torneos");
  await page.getByLabel("Nombre", { exact: true }).fill("Torneo de prueba");
  await page.getByLabel("Fechas (").fill("2035-05-04");
  await page.getByLabel("Precio base").fill("25000");
  await page.getByLabel("Política de cancelación").fill("Ejemplo de prueba.");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await page.getByLabel("Inicio (").fill("2035-05-04T10:00");
  await page.getByLabel("Fin (").fill("2035-05-04T12:00");
  await page.getByRole("button", { name: "Agregar ventana" }).click();
  await page.getByRole("button", { name: "Continuar", exact: true }).click();
  await page
    .getByRole("listbox", { name: "Categorías", exact: true })
    .selectOption("9");
  await page.getByLabel("Cupo por competencia").fill("8");
  await page.getByRole("button", { name: "Agregar competencias" }).click();
  await page.getByRole("button", { name: "Continuar", exact: true }).click();
  await page.getByRole("button", { name: "Guardar configuración" }).click();
  await expect(
    page.getByRole("heading", { name: "Revisión y publicación", exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Publicar revisión" }).click();
  await expect(page.getByText("Estado actual · Publicado")).toBeVisible();
});
