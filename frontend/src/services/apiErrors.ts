const labels: Record<string, string> = {
  openings: "Horario",
  windows: "Franja",
  competitions: "Competencia",
  name: "Nombre",
  label: "Nombre",
  map_url: "Enlace al mapa",
  timezone: "Zona horaria",
  date: "Fecha",
  dates: "Fecha del torneo",
  weekday: "Día semanal",
  start: "Inicio",
  end: "Fin",
  kind: "Tipo",
  position: "Orden",
  division: "División",
  category: "Categoría",
  format: "Formato",
  court: "Cancha",
  organization: "Organización",
  reason: "Motivo",
  parameters: "Regla",
  composition: "Composición",
  minimum_age: "Edad mínima",
  maximum_age: "Edad máxima",
  sets_to_win: "Sets para ganar",
  games_per_set: "Games por set",
  tiebreak_points: "Puntos de tie-break",
  deciding_supertiebreak_points: "Puntos de super tie-break",
  capacity: "Cupo",
  price_minor: "Precio base",
  price_override: "Precio propio",
  unit: "Unidad de precio",
  currency: "Moneda",
  policy: "Política de cancelación",
  closes_at: "Cierre de inscripción",
  invitation_hours: "Vigencia de la invitación",
  payment_hours: "Plazo de pago",
  key: "Publicación",
};

function fieldMessages(value: unknown, path = ""): string[] {
  if (typeof value === "string") return [path ? `${path}: ${value}` : value];
  if (Array.isArray(value)) {
    return value.flatMap((item, index) =>
      fieldMessages(
        item,
        typeof item === "object" ? `${path} ${index + 1}`.trim() : path,
      ),
    );
  }
  if (!value || typeof value !== "object") return [];
  return Object.entries(value).flatMap(([key, detail]) => {
    if (key === "non_field_errors" || key === "detail")
      return fieldMessages(detail, path);
    const label = /^\d+$/.test(key)
      ? String(Number(key) + 1)
      : (labels[key] ?? key.replaceAll("_", " "));
    return fieldMessages(detail, [path, label].filter(Boolean).join(" · "));
  });
}

export function responseMessage(status: number, body: unknown): string {
  const data =
    body && typeof body === "object" ? (body as Record<string, unknown>) : {};
  const fallback: Record<number, string> = {
    400: "Revisá los datos ingresados.",
    403: "Sin permisos o sesión vencida. Verificá tu cuenta.",
    404: "El recurso solicitado no está disponible.",
    409: "La operación entró en conflicto. Recargá los datos antes de continuar.",
    429: "Hay demasiadas solicitudes. Esperá un momento antes de continuar.",
  };
  const message =
    typeof data.message === "string"
      ? data.message
      : (fallback[status] ??
        "El servicio no pudo completar la solicitud. Intentá más tarde.");
  return [message, ...fieldMessages(data.field_errors)].join("\n");
}
