import { origin } from "./origin";
import { expect, test } from "@playwright/test";

test("la cuenta ficticia cambia de organización y rol sin cerrar sesión", async ({
  page,
}) => {
  test.skip(
    process.env.E2E_DEV_ACCOUNTS !== "1",
    "Requiere el seed local habilitado.",
  );
  await page.goto(origin + "/cuenta/login");
  await page.getByLabel("Cuenta de prueba local").selectOption("multirrol");
  await expect(page).toHaveURL(/panel$/);
  const role = page.getByLabel("Rol activo");
  await role.selectOption("organizer");
  const org = page.getByLabel("Organización activa");
  await org.selectOption({ label: "Organización de prueba 2" });
  await expect(page.getByRole("main")).toContainText(
    "Organización de prueba 2",
  );
  await role.selectOption("player");
  await expect(
    page.getByRole("heading", { name: "Panel de jugador" }),
  ).toBeVisible();
  await expect(org).toHaveCount(0);
  await expect(
    page.getByRole("navigation").getByText("Gestionar torneos"),
  ).toHaveCount(0);
  await page.reload();
  await expect(role).toHaveValue("player");
});
