import { responseMessage } from "./apiErrors";

export interface Session {
  email: string | null;
  csrf: string;
  admin?: boolean;
  active?: RoleContext | null;
  choices?: RoleContext[];
}

export async function apiRequest<T>(
  endpoint: string,
  options: {
    method?: string;
    body?: Record<string, unknown> | FormData;
    csrf?: string;
    signal?: AbortSignal;
  } = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1/${endpoint}`, {
      method: options.method ?? "GET",
      credentials: "same-origin",
      cache: "no-store",
      signal: options.signal,
      headers: {
        ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
        "X-CSRFToken": options.csrf ?? "",
      },
      body: options.body instanceof FormData ? options.body : options.body && JSON.stringify(options.body),
    });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new Error(
      "No se pudo conectar con el servicio. Comprobá tu conexión y volvé a intentar.",
    );
  }
  if (response.status === 204) return undefined as T;
  let data: unknown;
  try {
    data = await response.json();
  } catch (error) {
    if (options.signal?.aborted) throw error;
    if (response.ok)
      throw new Error(
        "El servicio envió una respuesta ilegible. Recargá la página.",
      );
  }
  if (!response.ok) throw new Error(responseMessage(response.status, data));
  return data as T;
}

export function accountRequest<T>(
  endpoint: string,
  options?: Parameters<typeof apiRequest>[1],
) {
  return apiRequest<T>(`accounts/${endpoint}`, options);
}

export interface RoleContext {
  role: "admin" | "organizer" | "fiscal" | "player";
  organization: number | null;
  name: string;
}

export const sessionChannel = typeof window !== "undefined" && "BroadcastChannel" in window
  ? new window.BroadcastChannel("account-session")
  : null;

export function reloadSession(path: string) {
  sessionChannel?.postMessage("changed");
  window.location.replace(path);
}
