export interface Session {
  email: string | null;
  csrf: string;
  admin?: boolean;
}

export async function apiRequest<T>(
  endpoint: string,
  options: {
    method?: string;
    body?: Record<string, unknown>;
    csrf?: string;
    signal?: AbortSignal;
  } = {},
): Promise<T> {
  const response = await fetch(`/api/v1/${endpoint}`, {
    method: options.method ?? "GET",
    credentials: "same-origin",
    cache: "no-store",
    signal: options.signal,
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": options.csrf ?? "",
    },
    body: options.body && JSON.stringify(options.body),
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json();
  if (!response.ok) {
    const details = Object.values(data.field_errors ?? {})
      .flat()
      .join(" ");
    throw new Error(
      [data.message || "No se pudo completar la solicitud.", details]
        .filter(Boolean)
        .join(" "),
    );
  }
  return data as T;
}

export function accountRequest<T>(
  endpoint: string,
  options?: Parameters<typeof apiRequest>[1],
) {
  return apiRequest<T>(`accounts/${endpoint}`, options);
}
