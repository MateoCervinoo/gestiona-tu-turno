// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, it, vi } from "vitest";
import { Availability } from "./Availability";

it.each([false, true])(
  "respeta el corte de edición y permite solicitar cambios (bloqueo %s)",
  async (locked) => {
    Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
    const host = document.createElement("div");
    const root = createRoot(host);
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json({
          locked,
          windows: [],
          blocks: [],
          clubs: [],
          requests: [],
          timezone: "UTC",
        }),
      ),
    );
    try {
      await act(async () =>
        root.render(
          <Availability
            path="registrations/1/participants/2/availability"
            csrf="fixture"
            organizer={false}
          />,
        ),
      );
      const buttons = Array.from(host.querySelectorAll("button"));
      expect(
        buttons.find((b) => b.textContent === "Guardar disponibilidad")
          ?.disabled,
      ).toBe(locked);
      expect(
        buttons.find((b) => b.textContent === "Solicitar cambio al organizador")
          ?.disabled,
      ).toBe(false);
    } finally {
      await act(async () => root.unmount());
      vi.unstubAllGlobals();
    }
  },
);
