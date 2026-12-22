import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";
import {
  post,
  type Club,
  type Opening,
  type Rule,
} from "../services/tournaments";

export function SportAdmin() {
  const [clubs, setClubs] = useState<Club[]>([]),
    [rules, setRules] = useState<Rule[]>([]);
  const [status, setStatus] = useState("Cargando…"),
    [ready, setReady] = useState(false),
    [busy, setBusy] = useState(false);
  const [clubId, setClub] = useState(0),
    [ruleId, setRule] = useState(0),
    [kind, setKind] = useState("division");
  const club = clubs.find((c) => c.id === clubId),
    rule = rules.find((r) => r.rule === ruleId);
  const [hours, setHours] = useState<Opening[]>([]);
  async function refresh() {
    const [c, r] = await Promise.all([
      apiRequest<Club[]>("admin/clubs"),
      apiRequest<Rule[]>("admin/sport-rules"),
    ]);
    setClubs(c);
    setRules(r);
  }
  useEffect(() => {
    refresh()
      .then(() => {
        setReady(true);
        setStatus("");
      })
      .catch((e) => setStatus(e.message));
  }, []);
  const [failure, setFailure] = useState<{
    url: string;
    message: string;
  } | null>(null);
  const clubUrl = club ? "admin/clubs/" + club.id : "admin/clubs";
  const ruleUrl = rule ? "admin/sport-rules/" + rule.rule : "admin/sport-rules";
  function problem(url: string) {
    return failure?.url === url ? <p role="alert">{failure.message}</p> : null;
  }
  async function save(url: string, body: Record<string, unknown>) {
    setFailure(null);
    setStatus("");
    setBusy(true);
    try {
      await post(url, body);
      try {
        await refresh();
        setStatus("Cambios guardados.");
      } catch {
        setStatus(
          "Los cambios se guardaron. Recargá la página para actualizar la lista.",
        );
      }
    } catch (e) {
      setFailure({ url, message: (e as Error).message });
    } finally {
      setBusy(false);
    }
  }
  return (
    <main>
      <a href="/administracion">Administración</a>
      <h1>Catálogos deportivos y sedes</h1>
      <p role="status">{status}</p>
      {ready && (
        <fieldset disabled={busy}>
          <h2>Divisiones y formatos</h2>
          <label>
            Regla
            <select
              value={ruleId}
              onChange={(e) => {
                const id = Number(e.target.value);
                setFailure(null);
                setRule(id);
                setKind(rules.find((r) => r.rule === id)?.kind ?? "division");
              }}
            >
              <option value="0">Nueva regla</option>
              {rules.map((r) => (
                <option key={r.rule} value={r.rule}>
                  {r.label}
                  {r.active ? "" : " (inactiva)"}
                </option>
              ))}
            </select>
          </label>
          <form
            key={`regla-${rule?.id ?? "nueva"}`}
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const n = (k: string) => (f.get(k) ? Number(f.get(k)) : null);
              const parameters =
                kind === "division"
                  ? {
                      composition: f.get("composition"),
                      minimum_age: n("minimum_age"),
                      maximum_age: n("maximum_age"),
                    }
                  : {
                      sets_to_win: n("sets_to_win"),
                      games_per_set: n("games_per_set"),
                      tiebreak_points: n("tiebreak_points"),
                      deciding_supertiebreak_points: n(
                        "deciding_supertiebreak_points",
                      ),
                    };
              void save(ruleUrl, {
                kind,
                label: f.get("label"),
                parameters,
                active: f.has("active"),
                expected_version: rule?.id,
              });
            }}
          >
            <label>
              Tipo
              <select
                disabled={!!rule}
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option value="division">División</option>
                <option value="format">Formato</option>
              </select>
            </label>
            <label>
              Nombre
              <input name="label" required defaultValue={rule?.label} />
            </label>
            {kind === "division" && (
              <label>
                Composición
                <select
                  name="composition"
                  defaultValue={String(rule?.parameters.composition ?? "libre")}
                >
                  {["libre", "femenino", "mixta"].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
            )}
            {(kind === "division"
              ? [
                  ["minimum_age", "Edad mínima"],
                  ["maximum_age", "Edad máxima"],
                ]
              : [
                  ["sets_to_win", "Sets para ganar"],
                  ["games_per_set", "Games por set"],
                  ["tiebreak_points", "Puntos de tie-break"],
                  [
                    "deciding_supertiebreak_points",
                    "Puntos de super tie-break decisivo",
                  ],
                ]
            ).map(([k, label]) => (
              <label key={k}>
                {label}
                <input
                  type="number"
                  name={k}
                  defaultValue={rule?.parameters[k] ?? ""}
                  required={["sets_to_win", "games_per_set"].includes(k)}
                />
              </label>
            ))}
            <label>
              Activa
              <input
                type="checkbox"
                name="active"
                defaultChecked={rule?.active ?? true}
              />
            </label>
            {problem(ruleUrl)}
            <button>Guardar versión</button>
          </form>
          <h2>Clubes y canchas</h2>
          <label>
            Club
            <select
              value={clubId}
              onChange={(e) => {
                const id = Number(e.target.value);
                setFailure(null);
                setClub(id);
                setHours(clubs.find((c) => c.id === id)?.openings ?? []);
              }}
            >
              <option value="0">Nuevo club</option>
              {clubs.map((c) => (
                <option value={c.id} key={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <h3>Horarios habituales y excepciones</h3>
          <ul>
            {hours.map((w, i) => (
              <li key={i}>
                {w.date ??
                  [
                    "Lunes",
                    "Martes",
                    "Miércoles",
                    "Jueves",
                    "Viernes",
                    "Sábado",
                    "Domingo",
                  ][w.weekday ?? 0]}{" "}
                · {w.start ? w.start + "–" + w.end : "Cerrado"}{" "}
                <button
                  onClick={() => setHours(hours.filter((_, n) => n !== i))}
                >
                  Quitar
                </button>
              </li>
            ))}
          </ul>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const date = String(f.get("date") || "");
              setHours([
                ...hours,
                {
                  weekday: date ? null : Number(f.get("weekday")),
                  date: date || null,
                  start: String(f.get("start") || "") || null,
                  end: String(f.get("end") || "") || null,
                },
              ]);
            }}
          >
            <label>
              Día semanal
              <select name="weekday">
                {[
                  "Lunes",
                  "Martes",
                  "Miércoles",
                  "Jueves",
                  "Viernes",
                  "Sábado",
                  "Domingo",
                ].map((d, i) => (
                  <option key={d} value={i}>
                    {d}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Fecha excepcional (reemplaza el día semanal)
              <input name="date" type="date" />
            </label>
            <label>
              Apertura
              <input type="time" name="start" />
            </label>
            <label>
              Cierre
              <input type="time" name="end" />
            </label>
            <button>Agregar horario al formulario</button>
          </form>
          <form
            key={`club-${clubId || "nuevo"}`}
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              void save(clubUrl, {
                name: f.get("name"),
                map_url: f.get("map_url"),
                active: f.has("active"),
                openings: hours,
              });
            }}
          >
            <label>
              Nombre del club
              <input name="name" defaultValue={club?.name} required />
            </label>
            <label>
              Enlace al mapa
              <input
                name="map_url"
                type="url"
                defaultValue={club?.map_url}
                required
              />
            </label>
            <label>
              Activo
              <input
                type="checkbox"
                name="active"
                defaultChecked={club?.active ?? true}
              />
            </label>
            {problem(clubUrl)}
            <button>Guardar club y horarios</button>
          </form>
          {club && (
            <>
              <h3>Canchas</h3>
              {[...club.courts, { id: 0, name: "", active: true }].map((c) => (
                <form
                  key={club.id + "-" + c.id}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const f = new FormData(e.currentTarget);
                    void save(
                      `admin/clubs/${club.id}/courts` +
                        (c.id ? "/" + c.id : ""),
                      { name: f.get("name"), active: f.has("active") },
                    );
                  }}
                >
                  <label>
                    {c.id ? "Cancha" : "Nueva cancha"}
                    <input name="name" required defaultValue={c.name} />
                  </label>
                  <label>
                    Activa
                    <input
                      name="active"
                      type="checkbox"
                      defaultChecked={c.active}
                    />
                  </label>
                  {problem(clubUrl + "/courts" + (c.id ? "/" + c.id : ""))}
                  <button>Guardar cancha</button>
                </form>
              ))}
            </>
          )}
        </fieldset>
      )}
    </main>
  );
}
