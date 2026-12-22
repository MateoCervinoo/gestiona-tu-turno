// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { Explorer } from "./Explorer";

it.each([200, 503])(
  "muestra vacío o error de búsqueda (%i)",
  async (status) => {
    Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
    const host = document.createElement("div"),
      root = createRoot(host);
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json(
          status === 200
            ? { count: 0, results: [] }
            : { message: "Temporalmente indisponible" },
          { status },
        ),
      ),
    );
    try {
      await act(async () =>
        root.render(
          <MemoryRouter>
            <Explorer />
          </MemoryRouter>,
        ),
      );
      expect(host.textContent).toContain(
        status === 200
          ? "No hay torneos publicados"
          : "Temporalmente indisponible",
      );
    } finally {
      await act(() => root.unmount());
      vi.unstubAllGlobals();
    }
  },
);
