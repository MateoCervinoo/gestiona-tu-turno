export interface Health {
  status: "ok";
}

export async function getHealth(signal: AbortSignal): Promise<Health> {
  const response = await fetch("/api/v1/health/", {
    signal,
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  if (!response.ok || (await response.json())?.status !== "ok")
    throw new Error("Servicio no disponible");
  return { status: "ok" };
}
