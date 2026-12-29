import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";

const root = new URL("../dist/", import.meta.url);
const files = await readdir(root, { recursive: true, withFileTypes: true });
const scripts = files.filter((entry) => entry.isFile() && entry.name.endsWith(".js"));
if (scripts.length === 0) throw new Error("Falta JavaScript en el build de producción.");
for (const entry of files.filter((file) => file.isFile())) {
  const path = join(entry.parentPath, entry.name);
  const contents = await readFile(path, "utf8");
  if (/DevAccounts|dev-accounts|Cuenta de prueba local|DEV_ACCOUNT_PASSWORD/.test(contents)) {
    throw new Error(`El artefacto de producción contiene herramientas locales en ${entry.name}`);
  }
}
