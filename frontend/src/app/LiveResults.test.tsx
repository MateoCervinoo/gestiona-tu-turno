// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, it, vi } from "vitest";
import { LiveResults } from "./LiveResults";

it("pausa al ocultar, recupera al volver y detiene el polling al finalizar", async () => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
  vi.useFakeTimers();
  const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  const host = document.createElement("div"),
    root = createRoot(host);
  const payload = {
    state: "REGISTRATION_CLOSED",
    competitions: [{ id: 4, groups: [], matches: [] }],
  };
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(Response.json(payload))
    .mockRejectedValueOnce(new Error("desconectado"))
    .mockResolvedValueOnce(Response.json({ ...payload, state: "FINISHED" }));
  vi.stubGlobal("fetch", fetcher);
  try {
    await act(async () => root.render(<LiveResults tournament={1} />));
    expect(host.textContent).toContain("Competencia 4");
    hidden.mockReturnValue(true);
    await act(async () => {
      document.dispatchEvent(new Event("visibilitychange"));
      await vi.advanceTimersByTimeAsync(16000);
    });
    expect(fetcher).toHaveBeenCalledTimes(1);
    hidden.mockReturnValue(false);
    await act(async () => {
      document.dispatchEvent(new Event("visibilitychange"));
    });
    expect(host.textContent).toContain("Competencia 4");
    expect(host.textContent).toContain("conectar");
    await act(async () => {
      await vi.advanceTimersByTimeAsync(32000);
    });
    expect(fetcher).toHaveBeenCalledTimes(3);
  } finally {
    await act(() => root.unmount());
    hidden.mockRestore();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});
