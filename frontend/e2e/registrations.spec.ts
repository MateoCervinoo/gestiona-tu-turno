import { expect, test, type Page } from "@playwright/test";

const origin = process.env.E2E_REGISTRATIONS_ORIGIN;
test("dos consentimientos, disponibilidad individual y reserva del organizador", async ({
  browser,
}) => {
  test.skip(
    !origin,
    "Requiere una base aislada con seed_dev_data --registrations.",
  );
  const contexts = await Promise.all([
    browser.newContext({ viewport: { width: 390, height: 844 } }),
    browser.newContext(),
    browser.newContext(),
  ]);
  async function login(page: Page, alias: string) {
    await page.goto(origin + "/cuenta/login");
    await page.getByLabel("Cuenta de prueba local").selectOption(alias);
    await expect(page).toHaveURL(/panel$/);
  }
  try {
    const [first, partner, organizer] = await Promise.all(
      contexts.map((c) => c.newPage()),
    );
    await login(first, "jugador-1");
    await first.goto(origin + "/torneos");
    const tournaments = await first.request.get(origin + "/api/v1/tournaments");
    const tournament = (await tournaments.json()).results.find(
      (t: { name: string }) => t.name === "Copa de prueba de inscripciones",
    );
    await first.goto(origin + "/torneos/" + tournament.id);
    await first.getByRole("link", { name: "Inscribirse" }).first().click();
    await first
      .getByLabel("Correo del compañero")
      .fill("jugador-2@dev.example.invalid");
    await first
      .getByRole("button", { name: "Confirmar mi participación e invitar" })
      .click();
    await expect(first.getByRole("status").first()).toHaveText(
      "Pendiente de consentimiento",
    );
    await login(partner, "jugador-2");
    await partner
      .getByRole("main")
      .getByRole("link", { name: "Inscripciones" })
      .click();
    await partner
      .getByRole("button", { name: "Aceptar estas condiciones y participar" })
      .click();
    await expect(
      partner.getByText(/Preinscripción presentada/).first(),
    ).toBeVisible();
    await partner
      .getByRole("button", { name: /Disponibilidad de/ })
      .first()
      .click();
    await partner
      .getByRole("group")
      .getByRole("combobox")
      .selectOption("preferred");
    await partner
      .getByRole("button", { name: "Guardar disponibilidad" })
      .click();
    await expect(partner.getByText("Disponibilidad guardada.")).toBeVisible();
    await login(organizer, "organizador-1");
    await organizer
      .getByRole("main")
      .getByRole("link", { name: "Inscripciones" })
      .click();
    await organizer.getByLabel("Decisión").selectOption("approve");
    await organizer.getByRole("button", { name: "Registrar decisión" }).click();
    await expect(organizer.getByText(/Cupo reservado/).first()).toBeVisible();
    await organizer.getByLabel("Decisión").selectOption("cancel");
    await organizer.getByRole("button", { name: "Registrar decisión" }).click();
    await expect(organizer.getByText(/Cancelada/).first()).toBeVisible();
  } finally {
    await Promise.all(contexts.map((c) => c.close()));
  }
});
