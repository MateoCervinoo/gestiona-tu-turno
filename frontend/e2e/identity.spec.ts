import { origin } from "./origin";
import { expect, test } from "@playwright/test";

test("registro valida mayoría de edad en servidor y protege el panel", async ({
  page,
}) => {
  await page.goto(origin + "/registro");
  await page.getByLabel("Nombre", { exact: true }).fill("Prueba");
  await page.getByLabel("Apellido").fill("Local");
  await page.getByLabel("Correo").fill("browser@example.invalid");
  await page.getByLabel("Teléfono").fill("000");
  await page.getByLabel("Fecha de nacimiento").fill("2020-01-01");
  await page.getByLabel("Género").selectOption({ label: "Femenino" });
  await page.getByRole("button", { name: "Solicitar activación" }).click();
  await expect(page.getByRole("status")).toContainText("18 años");
  await page.goto(origin + "/administracion");
  await expect(page.getByRole("status")).toHaveText("Sin permisos.");
});
