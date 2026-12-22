// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, it, vi } from "vitest";
import { Home } from "./Home";

it.each([true, false])(
  "presenta carga y resultado con conexión %s",
  async (ok) => {
    Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
    const host = document.createElement("div");
    const root = createRoot(host);
    let finish!: (response: Response) => void;
    vi.stubGlobal(
      "fetch",
      () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    );
    try {
      await act(() => root.render(<Home />));
      expect(host.textContent).toContain("Consultando");
      await act(async () =>
        finish(Response.json({ status: "ok" }, { status: ok ? 200 : 503 })),
      );
      expect(host.textContent).toContain(
        ok ? "Servicio disponible" : "Servicio no disponible",
      );
    } finally {
      await act(() => root.unmount());
      vi.unstubAllGlobals();
    }
  },
);
