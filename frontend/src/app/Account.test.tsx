// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { Account } from "./Account";

it("al cerrar sesión descarta el correo y los accesos privados", async () => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        email: "demo@example.invalid",
        csrf: "test",
        admin: true,
      }),
    )
    .mockResolvedValueOnce(Response.json({ email: null, csrf: "next" }));
  vi.stubGlobal("fetch", fetcher);
  const host = document.createElement("div");
  const root = createRoot(host);
  try {
    await act(async () =>
      root.render(
        <MemoryRouter>
          <Account mode="login" />
        </MemoryRouter>,
      ),
    );
    expect(host.textContent).toContain("Administración");
    await act(async () => {
      host
        .querySelector("form")!
        .dispatchEvent(
          new Event("submit", { bubbles: true, cancelable: true }),
        );
    });
    expect(fetcher.mock.calls[1][1]).toMatchObject({
      method: "DELETE",
      headers: { "X-CSRFToken": "test" },
    });
    expect(host.textContent).not.toContain("demo@example.invalid");
    expect(host.textContent).not.toContain("Administración");
  } finally {
    await act(() => root.unmount());
    vi.unstubAllGlobals();
  }
});
