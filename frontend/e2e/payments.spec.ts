import { expect, test } from "@playwright/test";

test("pago parcial desde celular y revisión por la organización", async ({
  browser,
}) => {
  const origin = process.env.E2E_PAYMENTS_ORIGIN;
  test.skip(!origin, "Requiere --payments en un entorno local.");
  const player = await browser.newPage({
    viewport: { width: 390, height: 844 },
  });
  const owner = await browser.newPage();
  try {
    for (const [page, alias] of [
      [player, "jugador-1"],
      [owner, "organizador-1"],
    ] as const) {
      await page.goto(origin + "/cuenta/login");
      await page.getByLabel("Cuenta de prueba local").selectOption(alias);
      await expect(page).toHaveURL(/panel$/);
      await page
        .getByRole("main")
        .getByRole("link", { name: "Pagos", exact: true })
        .click();
    }
    const id = "E2E-" + Date.now();
    const row = player
      .locator("section")
      .filter({
        has: player.getByRole("heading", {
          name: /Pagos de prueba · pendiente · Inscripción/,
        }),
      })
      .filter({ has: player.getByText("Cupo reservado", { exact: false }) });
    await row.getByLabel("Importe en ARS").fill("0.01");
    await row.getByLabel("Referencia bancaria").fill(id);
    await row.getByLabel(/Comprobante PDF/).setInputFiles({
      name: "ficticio.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4\n%%EOF"),
    });
    await row.getByRole("button", { name: "Presentar transferencia" }).click();
    await expect(
      row.getByRole("heading", { name: "Transferencia " + id }),
    ).toBeVisible();
    await owner.reload();
    const movement = owner.locator("article").filter({
      has: owner.getByRole("heading", { name: "Transferencia " + id }),
    });
    await movement
      .getByRole("button", { name: "Validar", exact: true })
      .click();
    await expect(movement.getByText(/Validado/)).toBeVisible();
  } finally {
    await player.close();
    await owner.close();
  }
});

test("auditoría global en tablet y denegación al fiscal", async ({
  browser,
}) => {
  const origin = process.env.E2E_PAYMENTS_ORIGIN;
  test.skip(!origin, "Requiere --payments en un entorno local.");
  for (const [alias, allowed] of [
    ["admin", true],
    ["fiscal-1", false],
  ] as const) {
    const page = await browser.newPage({
      viewport: { width: 820, height: 1180 },
    });
    try {
      await page.goto(origin + "/cuenta/login");
      await page.getByLabel("Cuenta de prueba local").selectOption(alias);
      await expect(page).toHaveURL(/panel$/);
      await page.goto(origin + "/pagos");
      if (allowed) {
        await expect(
          page.getByRole("heading", {
            name: "Resumen · Pagos de prueba · parcial",
            exact: true,
          }),
        ).toBeVisible();
        await expect(
          page.getByRole("heading", {
            name: "Resumen · Pagos de prueba · pendiente",
            exact: true,
          }),
        ).toBeVisible();
      } else {
        await expect(page.getByRole("status")).not.toBeEmpty();
        expect(
          (await page.request.get(origin + "/api/v1/payments")).status(),
        ).toBe(403);
        await expect(page.getByText("Descargar comprobante")).toHaveCount(0);
      }
    } finally {
      await page.close();
    }
  }
});
