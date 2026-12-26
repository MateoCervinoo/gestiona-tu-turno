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
    const invitation = first.waitForResponse(
      (r) =>
        r.request().method() === "POST" &&
        r.url().endsWith("/api/v1/registrations"),
    );
    await first
      .getByRole("button", { name: "Confirmar mi participación e invitar" })
      .click();
    await expect(first.getByRole("status").first()).toHaveText(
      "Pendiente de consentimiento",
    );
    const { id } = await (await invitation).json();
    const pair = partner.getByTestId(`inscripcion-${id}`);
    await login(partner, "jugador-2");
    await partner
      .getByRole("main")
      .getByRole("link", { name: "Inscripciones" })
      .click();
    await pair
      .getByRole("button", { name: "Aceptar estas condiciones y participar" })
      .click();
    await expect(pair.getByText(/Preinscripción presentada/)).toBeVisible();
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
    const caseRow = organizer.getByTestId(`inscripcion-${id}`);
    await caseRow.getByLabel("Decisión").selectOption("approve");
    await caseRow.getByRole("button", { name: "Registrar decisión" }).click();
    await expect(caseRow.getByText(/Cupo reservado/)).toBeVisible();
    await caseRow.getByLabel("Decisión").selectOption("cancel");
    await caseRow.getByRole("button", { name: "Registrar decisión" }).click();
    await expect(caseRow.getByText(/Cancelada/)).toBeVisible();
  } finally {
    await Promise.all(contexts.map((c) => c.close()));
  }
});
