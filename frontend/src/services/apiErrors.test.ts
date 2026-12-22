import { afterEach, expect, it, vi } from "vitest";
import { apiRequest } from "./accounts";

afterEach(() => vi.unstubAllGlobals());
it.each([
  [
    { openings: [{}, { end: ["Debe ser posterior a la apertura."] }] },
    "Horario 2 · Fin: Debe ser posterior a la apertura.",
  ],
  [
    { competitions: [{ format: ["Elegí un formato activo."] }] },
    "Competencia 1 · Formato: Elegí un formato activo.",
  ],
  [
    { non_field_errors: ["Agregá una competencia."] },
    "Agregá una competencia.",
  ],
  [{ reason: ["Indicá el motivo."] }, "Motivo: Indicá el motivo."],
])(
  "conserva la ubicación y el detalle de validación",
  async (fields, detail) => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json(
          { message: "Revisá los datos.", field_errors: fields },
          { status: 400 },
        ),
      ),
    );
    await expect(apiRequest("admin/clubs")).rejects.toThrow(
      "Revisá los datos.\n" + detail,
    );
  },
);
it("explica una falla de conexión o una respuesta HTML del proxy", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(new Response("<html/>", { status: 502 })),
  );
  await expect(apiRequest("tournaments")).rejects.toThrow(
    "Comprobá tu conexión",
  );
  await expect(apiRequest("tournaments")).rejects.toThrow("Intentá más tarde");
});
