import { apiRequest, type Session } from "./accounts";

export interface Named {
  id: number;
  name: string;
}
export interface Label {
  id: number;
  label: string;
}
export interface Rule extends Label {
  rule: number;
  active: boolean;
  kind: "division" | "format";
  parameters: Record<string, string | number | null>;
}
export interface Opening {
  weekday: number | null;
  date: string | null;
  start: string | null;
  end: string | null;
}
export interface Club extends Named {
  timezone: string;
  map_url: string;
  active: boolean;
  courts: (Named & { active: boolean })[];
  openings: Opening[];
}
export interface Options {
  admin: boolean;
  organizations: Named[];
  categories: Label[];
  clubs: Club[];
  rules: Rule[];
}
export interface WindowDTO {
  court: number;
  start: string;
  end: string;
}
export interface Entry {
  division: number;
  category: number;
  format: number;
  capacity: number;
  price_override: number | null;
}
export interface General {
  name: string;
  timezone: string;
  dates: string[];
  price_minor: number;
  invitation_hours: number;
  payment_hours: number;
  currency: string;
  unit: "pair" | "player";
  policy: string;
  closes_at: string | null;
}
export interface Tournament extends General {
  id: number;
  version: number;
  organization: Named;
  state: string;
  windows: (WindowDTO & {
    club: number;
    club_name: string;
    map_url: string;
    court_name: string;
  })[];
  competitions: (Omit<Entry, "division" | "format" | "category"> & {
    id: number;
    division: Rule;
    format: Rule;
    category: Label;
    effective_price: number;
  })[];
}
export const states: Record<string, string> = {
  DRAFT: "Borrador",
  PUBLISHED: "Publicado",
  REGISTRATION_OPEN: "Inscripción abierta",
  REGISTRATION_CLOSED: "Inscripción cerrada",
  IN_PROGRESS: "En curso",
  FINISHED: "Finalizado",
};
export async function post<T>(path: string, body: Record<string, unknown>) {
  const { csrf } = await apiRequest<Session>("accounts/session");
  return apiRequest<T>(path, { method: "POST", csrf, body });
}
