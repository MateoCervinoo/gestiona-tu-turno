import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";
import { post, type Named, type Tournament } from "../services/tournaments";

type Slot = {
  match: number;
  court: number;
  start: string;
  end?: string;
  locked: boolean;
  unmarked?: number;
};
type Rule = {
  competition: number;
  phase: string;
  duration: number;
  rest: number;
  buffer: number;
  preparation: number;
  windows: { start: string; end: string }[];
};
type Config = {
  rules: Rule[];
  step: number;
  travel: { origin: number; destination: number; minutes: number }[];
  blocks: { court: number; start: string; end: string }[];
};
type Match = {
  id: number;
  draws__matches__id: number;
  draws__matches__number: number;
  draws__matches__group: number | null;
  draws__matches__round: number | null;
  draws__matches__state: string;
};
type Plan = {
  impact: {
    match: number;
    fields: string[];
    players: number[];
    dependents: number[];
    before: Partial<Slot>;
    after: Partial<Slot>;
  }[];
  preferences: Record<
    string,
    { player: number; time: string; venue: boolean | null }[]
  >;
  extra_windows: Tournament["windows"];
  resource_choices: { id: number; name: string; club__name: string }[];
  state: string;
  requires_review: boolean;
  version: number;
  basis?: string;
  assignments: Slot[];
  settings: Config | null;
  matches: Match[];
  history: { version: number; created_at: string; reason: string }[];
};
type Result = {
  metrics?: {
    seconds?: number;
    missed_preferences?: number;
    unmarked?: number;
    limited?: boolean;
    empty_domains?: number[];
    complete_status?: string;
  };
  version: number;
  basis: string;
  status: string;
  assignments: Slot[];
  pending: number[];
};
const stages: Record<string, string> = {
  group: "Grupos",
  knockout: "Eliminación",
};
const labels = {
  duration: "Duración estimada",
  rest: "Descanso mínimo",
  buffer: "Margen por demora",
  preparation: "Preparación de cancha",
};

function Planner({ id }: { id: number }) {
  const [t, setT] = useState<Tournament>();
  const [plan, setPlan] = useState<Plan>();
  const [config, setConfig] = useState<Config>({
    rules: [],
    travel: [],
    blocks: [],
    step: 1,
  });
  const [slots, setSlots] = useState<Slot[]>([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [reason, setReason] = useState("");
  const [competition, setCompetition] = useState(0);
  const [historySlots, setHistorySlots] = useState<Slot[]>([]);
  const [scope, setScope] = useState<number[]>([]);
  const [court, setCourt] = useState(0);
  const [club, setClub] = useState(0);
  const [date, setDate] = useState("");
  const [revision, setRevision] = useState(0);
  const path = `org/tournaments/${id}/schedule`;
  useEffect(() => {
    const c = new AbortController();
    Promise.all([
      apiRequest<Tournament>(`org/tournaments/${id}`, { signal: c.signal }),
      apiRequest<Plan>(path, { signal: c.signal }),
    ])
      .then(([item, p]) => {
        const windows = [...item.windows, ...(p.extra_windows || [])];
        const dates = [
          ...new Set([
            ...item.dates,
            ...windows.map((w) =>
              new Date(w.start).toLocaleDateString("sv-SE", {
                timeZone: item.timezone,
              }),
            ),
          ]),
        ].sort();
        setT({ ...item, windows, dates });
        setPlan(p);
        setSlots(p.assignments);
        if (p.settings) setConfig(p.settings);
      })
      .catch((e) => {
        if (!c.signal.aborted) setNotice(e.message);
      });
    return () => c.abort();
  }, [id, path, revision]);
  if (!t || !plan)
    return <p role="status">{notice || "Consultando recursos…"}</p>;
  const courts = [...new Map(t.windows.map((w) => [w.court, w])).values()];
  const clubs = [...new Map(t.windows.map((w) => [w.club, w])).values()];
  const spans = [
    ...new Map(
      t.windows.map((w) => [w.start + w.end, { start: w.start, end: w.end }]),
    ).values(),
  ];
  const local = (s: string) =>
    new Date(s).toLocaleString("es-AR", { timeZone: t.timezone });
  const title = (id: number) => {
    const c = t.competitions.find((v) => v.id === id);
    return c ? c.division.label + " · " + c.category.label : String(id);
  };
  async function submit(action: string) {
    if (!plan || busy) return;
    setBusy(true);
    try {
      const r = await post<Result>(path, {
        action,
        ...(action === "generate" && scope.length
          ? { competitions: scope }
          : {}),
        version: plan.version,
        basis: plan.basis,
        settings: config,
        assignments: slots,
        reason,
      });
      setNotice(
        `${({ PUBLISHED: "Publicado", VALIDATED: "Validado", DRAFT: "Borrador guardado", OPTIMAL: "Propuesta óptima para los candidatos evaluados", FEASIBLE: "Propuesta válida", UNKNOWN: "Búsqueda interrumpida", INFEASIBLE: "Sin solución con los bloqueos actuales" } as Record<string, string>)[r.status] || r.status}. Partidos pendientes: ${r.pending.length}.`,
      );
      if (r.metrics?.seconds !== undefined) {
        const m = r.metrics;
        setNotice(
          (text) =>
            text +
            ` Tiempo: ${m.seconds?.toFixed(2)} s. Bloques sin marcar: ${m.unmarked ?? 0}. Preferencias incumplidas: ${m.missed_preferences ?? 0}.` +
            (m.limited ? " Se alcanzó el límite de candidatos." : "") +
            (r.pending.length
              ? " Revisá las franjas y canchas habilitadas o completá la propuesta en el editor."
              : "") +
            (m.empty_domains?.length
              ? " Sin candidatos evaluados para los partidos " +
                m.empty_domains.join(", ") +
                "."
              : ""),
        );
      }
      if (r.version !== plan.version) {
        setPlan({
          ...plan,
          version: r.version,
          basis: r.basis,
          assignments: r.assignments,
        });
        setSlots(r.assignments);
        const updated = await apiRequest<Plan>(path);
        setPlan(updated);
        setSlots(updated.assignments);
        if (updated.settings) setConfig(updated.settings);
      }
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Falló la operación.");
    } finally {
      setBusy(false);
    }
  }
  const visible = plan.matches.filter(
    (m) => !competition || m.id === competition,
  );
  const columns = courts.filter(
    (w) => (!club || w.club === club) && (!court || w.court === court),
  );
  const inView = slots.filter(
    (s) =>
      columns.some((w) => w.court === s.court) &&
      visible.some((m) => m.draws__matches__id === s.match) &&
      (!date ||
        new Date(s.start).toLocaleDateString("sv-SE", {
          timeZone: t.timezone,
        }) === date),
  );
  const times = [...new Set(inView.map((s) => s.start))].sort(
    (a, b) => Date.parse(a) - Date.parse(b),
  );
  return (
    <>
      <p>
        Horarios de {t.timezone} ·{" "}
        {
          (
            {
              UNSCHEDULED: "Sin programación",
              DRAFT: "Borrador",
              PENDING: "Pendiente de resolución",
              VALIDATED: "Validado",
              PUBLISHED: "Publicado",
              RESCHEDULED: "Reprogramado",
            } as Record<string, string>
          )[plan.state]
        }
      </p>
      {plan.requires_review && (
        <p role="alert">
          Cambiaron los recursos, participantes o su disponibilidad. Revisá el
          borrador antes de publicar.
        </p>
      )}
      <details open>
        <summary>Recursos y parámetros</summary>
        <details>
          <summary>Ampliar recursos del cronograma</summary>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              setBusy(true);
              try {
                await post(path + "/extensions", {
                  court: Number(f.get("court")),
                  start: f.get("start"),
                  end: f.get("end"),
                  reason: f.get("reason"),
                  key: crypto.randomUUID(),
                });
                setRevision((v) => v + 1);
                setNotice(
                  "Franja oficial agregada. Revisá las franjas habilitadas para cada fase.",
                );
              } catch (err) {
                setNotice((err as Error).message);
              } finally {
                setBusy(false);
              }
            }}
          >
            <label>
              Cancha para la ampliación
              <select name="court">
                {plan.resource_choices?.map((w) => (
                  <option value={w.id} key={w.id}>
                    {w.club__name} · {w.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Inicio de la ampliación con zona horaria
              <input
                required
                name="start"
                placeholder="AAAA-MM-DDTHH:MM-03:00"
              />
            </label>
            <label>
              Fin de la ampliación con zona horaria
              <input required name="end" placeholder="AAAA-MM-DDTHH:MM-03:00" />
            </label>
            <label>
              Motivo de ampliación
              <input required maxLength={500} name="reason" />
            </label>
            <button disabled={busy}>Habilitar franja oficial y avisar</button>
          </form>
        </details>
        <ul>
          {t.windows.map((w) => (
            <li key={w.court + w.start}>
              {w.club_name} · {w.court_name} · {local(w.start)} – {local(w.end)}
            </li>
          ))}
        </ul>
        <p>
          Capacidad teórica de cancha:{" "}
          {Math.round(
            t.windows.reduce(
              (n, w) => n + Date.parse(w.end) - Date.parse(w.start),
              0,
            ) / 60000,
          )}{" "}
          minutos antes de bloqueos.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const c = Number(f.get("comp"));
            const phase = String(f.get("phase"));
            setConfig({
              ...config,
              rules: [
                ...config.rules.filter(
                  (r) => r.competition !== c || r.phase !== phase,
                ),
                {
                  competition: c,
                  phase,
                  duration: Number(f.get("duration")),
                  rest: Number(f.get("rest")),
                  buffer: Number(f.get("buffer")),
                  preparation: Number(f.get("preparation")),
                  windows: f.getAll("window").map((i) => spans[Number(i)]),
                },
              ],
            });
          }}
        >
          <label>
            Competencia
            <select name="comp">
              {t.competitions.map((c) => (
                <option key={c.id} value={c.id}>
                  {title(c.id)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Fase
            <select name="phase">
              {Object.entries(stages).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          {Object.entries(labels).map(([k, v]) => (
            <label key={k}>
              {v} (minutos)
              <input
                type="number"
                min={k === "duration" ? 1 : 0}
                name={k}
                required
              />
            </label>
          ))}
          <label>
            Franjas habilitadas
            <select name="window" required multiple>
              {spans.map((w, i) => (
                <option key={i} value={i}>
                  {local(w.start)} – {local(w.end)}
                </option>
              ))}
            </select>
          </label>
          <button>Aplicar parámetros</button>
        </form>
        <ul>
          {config.rules.map((r) => (
            <li key={r.competition + r.phase}>
              {title(r.competition)} · {stages[r.phase]} · duración {r.duration}
              , descanso {r.rest}, preparación {r.preparation}, margen{" "}
              {r.buffer} min
            </li>
          ))}
        </ul>
        <label>
          Intervalo entre candidatos (minutos)
          <input
            type="number"
            min="1"
            value={config.step}
            onChange={(e) =>
              setConfig({ ...config, step: Number(e.target.value) })
            }
          />
        </label>
        {clubs.length > 1 && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const origin = Number(f.get("origin")),
                destination = Number(f.get("destination"));
              setConfig({
                ...config,
                travel: [
                  ...config.travel.filter(
                    (v) => v.origin !== origin || v.destination !== destination,
                  ),
                  { origin, destination, minutes: Number(f.get("minutes")) },
                ],
              });
            }}
          >
            {["origin", "destination"].map((key, i) => (
              <label key={key}>
                {i ? "Sede de destino" : "Sede de origen"}
                <select name={key}>
                  {clubs.map((w) => (
                    <option value={w.club} key={w.club}>
                      {w.club_name}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <label>
              Traslado (minutos)
              <input required type="number" min="0" name="minutes" />
            </label>
            <button>Aplicar traslado</button>
          </form>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            setConfig({
              ...config,
              blocks: [
                ...config.blocks,
                {
                  court: Number(f.get("court")),
                  start: String(f.get("start")),
                  end: String(f.get("end")),
                },
              ],
            });
          }}
        >
          <label>
            Cancha a bloquear
            <select name="court">
              {courts.map((w) => (
                <option key={w.court} value={w.court}>
                  {w.club_name} · {w.court_name}
                </option>
              ))}
            </select>
          </label>
          {["start", "end"].map((k, i) => (
            <label key={k}>
              {i ? "Fin" : "Inicio"} con zona horaria
              <input name={k} placeholder="AAAA-MM-DDTHH:MM-03:00" required />
            </label>
          ))}
          <button>Agregar bloqueo</button>
        </form>
        {config.blocks.map((b, i) => (
          <p key={i}>
            {courts.find((w) => w.court === b.court)?.court_name} ·{" "}
            {local(b.start)} – {local(b.end)}{" "}
            <button
              onClick={() =>
                setConfig({
                  ...config,
                  blocks: config.blocks.filter((_, j) => i !== j),
                })
              }
            >
              Quitar bloqueo
            </button>
          </p>
        ))}
      </details>
      <label>
        Competencias a generar (sin selección se incluyen todas)
        <select
          multiple
          value={scope.map(String)}
          onChange={(e) =>
            setScope(
              Array.from(e.target.selectedOptions, (o) => Number(o.value)),
            )
          }
        >
          {t.competitions.map((c) => (
            <option key={c.id} value={c.id}>
              {title(c.id)}
            </option>
          ))}
        </select>
      </label>
      <h2>Planificación por cancha</h2>
      <label>
        Filtrar competencia
        <select
          value={competition}
          onChange={(e) => setCompetition(Number(e.target.value))}
        >
          <option value={0}>Todas</option>
          {t.competitions.map((c) => (
            <option value={c.id} key={c.id}>
              {title(c.id)}
            </option>
          ))}
        </select>
      </label>
      <label>
        Filtrar cancha
        <select
          value={court}
          onChange={(e) => setCourt(Number(e.target.value))}
        >
          <option value={0}>Todas</option>
          {courts.map((w) => (
            <option value={w.court} key={w.court}>
              {w.club_name} · {w.court_name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Fecha
        <select value={date} onChange={(e) => setDate(e.target.value)}>
          <option value="">Todas</option>
          {t.dates.map((d) => (
            <option key={d}>{d}</option>
          ))}
        </select>
      </label>
      <label>
        Filtrar sede
        <select
          value={club}
          onChange={(e) => {
            setClub(Number(e.target.value));
            setCourt(0);
          }}
        >
          <option value={0}>Todas</option>
          {clubs.map((w) => (
            <option value={w.club} key={w.club}>
              {w.club_name}
            </option>
          ))}
        </select>
      </label>
      <div className="schedule-grid">
        <table>
          <caption>Cronograma por cancha</caption>
          <thead>
            <tr>
              <th scope="col">Inicio</th>
              {columns.map((w) => (
                <th scope="col" key={w.court}>
                  {w.club_name} · {w.court_name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {times.map((time) => (
              <tr key={time}>
                <th scope="row">{local(time)}</th>
                {columns.map((w) => (
                  <td key={w.court}>
                    {inView
                      .filter((s) => s.start === time && s.court === w.court)
                      .map((s) => {
                        const m = visible.find(
                          (m) => m.draws__matches__id === s.match,
                        )!;
                        return (
                          <div key={s.match}>
                            <strong>{title(m.id)}</strong>
                            <br />
                            Partido {m.draws__matches__number} ·{" "}
                            {m.draws__matches__group
                              ? "Grupo " + m.draws__matches__group
                              : "Ronda " + m.draws__matches__round}
                            <br />
                            {s.end && "Hasta " + local(s.end) + " · "}
                            {s.locked ? "Bloqueado" : "Editable"}
                            {s.unmarked
                              ? " · Usa disponibilidad sin marcar"
                              : ""}
                          </div>
                        );
                      })}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Editor y partidos pendientes</h2>
      {visible.map((m) => {
        const mid = m.draws__matches__id;
        const s = slots.find((v) => v.match === mid);
        return (
          <details key={mid}>
            <summary>
              {title(m.id)} · Partido {m.draws__matches__number} ·{" "}
              {m.draws__matches__group
                ? "Grupo " + m.draws__matches__group
                : "Ronda " + m.draws__matches__round}{" "}
              · {s ? "Asignado" : "Pendiente"}
            </summary>
            {plan.preferences?.[mid]?.length > 0 && (
              <ul aria-label="Disponibilidad de participantes posibles">
                {plan.preferences[mid].map((p) => (
                  <li key={p.player}>
                    Jugador {p.player} ·{" "}
                    {
                      (
                        {
                          unmarked: "Horario sin marcar",
                          preferred: "Horario preferido",
                          available: "Horario disponible",
                          impossible: "Horario imposible",
                        } as Record<string, string>
                      )[p.time]
                    }
                    {p.venue === null
                      ? ""
                      : p.venue
                        ? " · Sede preferida"
                        : " · Sede preferida incumplida"}
                  </li>
                ))}
              </ul>
            )}
            <form
              key={s?.start}
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                setSlots([
                  ...slots.filter((v) => v.match !== mid),
                  {
                    match: mid,
                    court: Number(f.get("court")),
                    start: String(f.get("start")),
                    locked: f.has("locked"),
                  },
                ]);
              }}
            >
              <label>
                Cancha
                <select name="court" defaultValue={s?.court}>
                  {courts.map((w) => (
                    <option value={w.court} key={w.court}>
                      {w.club_name} · {w.court_name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Inicio con zona horaria
                <input
                  name="start"
                  required
                  defaultValue={s?.start}
                  placeholder="AAAA-MM-DDTHH:MM-03:00"
                />
              </label>
              <label>
                <input
                  name="locked"
                  type="checkbox"
                  defaultChecked={s?.locked}
                />
                Proteger al regenerar
              </label>
              <button>Aplicar al editor</button>
              {s && (
                <button
                  type="button"
                  onClick={() => setSlots(slots.filter((v) => v.match !== mid))}
                >
                  Quitar asignación
                </button>
              )}
            </form>
          </details>
        );
      })}
      <label>
        Motivo de reprogramación
        <input value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      <button disabled={busy} onClick={() => setRevision((v) => v + 1)}>
        Deshacer cambios locales
      </button>
      {[
        ["generate", "Generar propuesta"],
        ["save", "Guardar borrador"],
        ["validate", "Validar cronograma"],
        ["publish", "Publicar cronograma"],
      ].map(([k, v]) => (
        <button key={k} disabled={busy} onClick={() => void submit(k)}>
          {v}
        </button>
      ))}
      <p role="status">{notice}</p>
      {plan.impact?.length > 0 && (
        <details>
          <summary>
            Impacto del borrador sobre la publicación ({plan.impact.length}{" "}
            partidos)
          </summary>
          <ul>
            {plan.impact.map((change) => (
              <li key={change.match}>
                Partido {change.match} ·{" "}
                {change.before.start ? local(change.before.start) : "Pendiente"}{" "}
                → {change.after.start ? local(change.after.start) : "Pendiente"}{" "}
                · cancha {change.before.court ?? "—"} →{" "}
                {change.after.court ?? "—"}
                <br />
                Jugadores posibles: {change.players.join(", ")}
                {change.dependents.length > 0 &&
                  " · Partidos dependientes: " + change.dependents.join(", ")}
              </li>
            ))}
          </ul>
        </details>
      )}
      <h2>Publicaciones</h2>
      {plan.history.map((h) => (
        <p key={h.version}>
          <button
            onClick={async () => {
              try {
                setHistorySlots(
                  (
                    await apiRequest<{ assignments: Slot[] }>(
                      path + "?version=" + h.version,
                    )
                  ).assignments,
                );
              } catch (err) {
                setNotice((err as Error).message);
              }
            }}
          >
            Versión {h.version}
          </button>{" "}
          · {local(h.created_at)} · {h.reason}
        </p>
      ))}
      {historySlots.length > 0 && (
        <ul aria-label="Asignaciones históricas">
          {historySlots.map((s) => (
            <li key={s.match}>
              Partido {s.match} · {local(s.start)} ·{" "}
              {courts.find((w) => w.court === s.court)?.court_name || s.court}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export function Schedule() {
  const [list, setList] = useState<Named[]>([]),
    [id, setId] = useState(0),
    [error, setError] = useState("");
  useEffect(() => {
    const c = new AbortController();
    apiRequest<Named[]>("org/tournaments", { signal: c.signal })
      .then(setList)
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, []);
  return (
    <main className="planner">
      <h1>Programación de partidos</h1>
      <label>
        Torneo
        <select value={id} onChange={(e) => setId(Number(e.target.value))}>
          <option value={0}>Seleccioná un torneo</option>
          {list.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </label>
      {error && <p role="alert">{error}</p>}
      {id > 0 && <Planner key={id} id={id} />}
    </main>
  );
}
