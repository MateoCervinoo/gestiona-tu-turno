import { expect, test } from "@playwright/test";

const origin = process.env.E2E_COMPETITIONS_ORIGIN;
test("organizador consulta un grupo publicado y un visitante ve el retiro y el WO", async ({
  browser,
}) => {
  test.skip(
    !origin,
    "Requiere seed_dev_data --competitions en una base aislada.",
  );
  const manager = await browser.newPage({
    viewport: { width: 1366, height: 900 },
  });
  const visitor = await browser.newPage({
    viewport: { width: 390, height: 844 },
  });
  try {
    await manager.goto(origin + "/cuenta/login");
    await manager
      .getByLabel("Cuenta de prueba local")
      .selectOption("organizador-1");
    await expect(manager).toHaveURL(/panel$/);
    await manager
      .getByRole("link", { name: "Preparación competitiva" })
      .first()
      .click();
    await manager
      .getByRole("combobox", { name: "Torneo", exact: true })
      .selectOption({ label: "Copa de resultados de prueba" });
    const select = manager.getByRole("combobox", {
      name: "Competencia",
      exact: true,
    });
    await expect(select.locator("option")).toHaveCount(3);
    await select.selectOption({ index: 1 });
    await expect(
      manager.getByRole("heading", { name: "Parejas habilitadas (11)" }),
    ).toBeVisible();
    const tournaments = await visitor.request.get(
      origin + "/api/v1/tournaments",
    );
    const tournament = (await tournaments.json()).results.find(
      (t: { name: string }) => t.name === "Copa de resultados de prueba",
    );
    await visitor.goto(origin + "/torneos/" + tournament.id);
    await expect(visitor.getByRole("listitem").filter({hasText:/Abandono por lesión/})).toBeVisible();
    await expect(visitor.getByText(/Dos sets sin games/)).toBeVisible();
    await expect(visitor.getByText(/Campeón · Pareja/)).toBeVisible();
    if (process.env.E2E_SCREENSHOTS_DIR) {
      await manager.screenshot({
        path: process.env.E2E_SCREENSHOTS_DIR + "/organizador.png",
      });
      await visitor.getByRole("listitem").filter({hasText:/Abandono por lesión/}).scrollIntoViewIfNeeded();
      await visitor.screenshot({
        path: process.env.E2E_SCREENSHOTS_DIR + "/resultados-movil.png",
      });
    }
  } finally {
    await manager.close();
    await visitor.close();
  }
});

test("una revisión del organizador llega al visitante con la vista abierta", async ({
  browser,
}) => {
  test.skip(!origin, "Requiere el seed competitivo local.");
  test.setTimeout(55000);
  const manager = await browser.newPage();
  const guest = await browser.newPage();
  try {
    await manager.goto(origin + "/cuenta/login");
    await manager
      .getByLabel("Cuenta de prueba local")
      .selectOption("organizador-1");
    await expect(manager).toHaveURL(/panel$/);
    const session = await (
      await manager.request.get(origin + "/api/v1/accounts/session")
    ).json();
    const tournaments = await (
      await manager.request.get(origin + "/api/v1/org/tournaments")
    ).json();
    const tournament = tournaments.find(
      (t: { name: string }) => t.name === "Copa de grupos y llaves de prueba",
    );
    const tournamentData = await (
      await manager.request.get(
        origin + "/api/v1/org/tournaments/" + tournament.id,
      )
    ).json();
    const comp = tournamentData.competitions[0];
    const base = origin + "/api/v1/org/competitions/" + comp.id;
    const command = async (path: string, args: Record<string, unknown>) => {
      const response = await manager.request.post(base + path, {
        headers: { "X-CSRFToken": session.csrf },
        data: { ...args, key: crypto.randomUUID() },
      });
      expect(response.ok(), await response.text()).toBeTruthy();
    };
    let roster = await (
      await manager.request.get(base + "/group-preview")
    ).json();
    if (!roster.published) {
      await command("/groups", {
        publish: true,
        expected_version: roster.version,
        format_revision: comp.format.id,
        minimum: 6,
        preferred: 4,
        qualifying: 2,
        seed: 41,
      });
      roster = await (
        await manager.request.get(base + "/group-preview")
      ).json();
    }
    const match = roster.matches.find(
      (m: { state: string }) => m.state === "READY",
    );
    await guest.goto(origin + "/torneos/" + tournament.id);
    const row = guest
      .locator("li")
      .filter({
        hasText: match.left_id + " vs. " + match.right_id + " · Preparado",
      });
    await expect(row).toBeVisible();
    await command("/matches/" + match.number, {
      action: "walkover",
      expected_version: match.version,
      side: 1,
      award: "six_zero",
      reason: "Escenario de incomparecencia ficticio",
    });
    await expect(
      guest
        .locator("li")
        .filter({
          hasText:
            match.left_id + " vs. " + match.right_id + " · Incomparecencia",
        }),
    ).toBeVisible({ timeout: 16000 });
  } finally {
    await manager.close();
    await guest.close();
  }
});
