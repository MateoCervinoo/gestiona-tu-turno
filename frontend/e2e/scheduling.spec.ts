import { expect, test } from "@playwright/test";

test("el organizador valida un borrador y el jugador consulta su cronograma oficial", async ({
  browser,
}) => {
  const origin = process.env.E2E_SCHEDULE_ORIGIN;
  test.skip(
    !origin,
    "Requiere una base aislada con seed_dev_data --schedule-examples.",
  );
  const organizer = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
  });
  const player = await browser.newPage({
    viewport: { width: 390, height: 844 },
  });
  try {
    await organizer.goto(origin + "/cuenta/login");
    await organizer
      .getByLabel("Cuenta de prueba local")
      .selectOption("organizador-1");
    await organizer
      .getByRole("main")
      .getByRole("link", { name: "Programación de partidos" })
      .click();
    await organizer
      .getByRole("combobox", { name: "Torneo", exact: true })
      .selectOption({ label: "Programación de prueba · 8 parejas" });
    await expect(
      organizer.getByRole("table", { name: "Cronograma por cancha" }),
    ).toBeVisible();
    await expect(organizer.getByText(/Versión [0-9]+/).first()).toBeVisible();
    await organizer.getByText("Recursos y parámetros", { exact: true }).click();
    await organizer.getByRole("button", { name: "Guardar borrador" }).click();
    await expect(organizer.getByRole("status")).toContainText(
      "Borrador guardado",
    );
    await organizer.getByRole("button", { name: "Validar cronograma" }).click();
    await expect(organizer.getByRole("status")).toContainText("Validado");
    if (process.env.E2E_SCREENSHOTS_DIR)
      await organizer.screenshot({
        path: process.env.E2E_SCREENSHOTS_DIR + "/programacion.png",
      });
    await player.goto(origin + "/cuenta/login");
    await player.getByLabel("Cuenta de prueba local").selectOption("jugador-1");
    await player
      .getByRole("main")
      .getByRole("link", { name: "Mis competencias" })
      .click();
    const schedule = player
      .locator("section")
      .filter({
        has: player.getByRole("heading", {
          name: "Mi cronograma",
          exact: true,
        }),
      })
      .first();
    await expect(
      schedule.getByText(/Programación de prueba · 8 parejas/).first(),
    ).toBeVisible();
    if (process.env.E2E_SCREENSHOTS_DIR)
      await player.screenshot({
        path: process.env.E2E_SCREENSHOTS_DIR + "/personal-movil.png",
      });
  } finally {
    await player.close();
    await organizer.close();
  }
});
