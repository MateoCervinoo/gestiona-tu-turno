import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";
import {
  post,
  states,
  type Entry,
  type General,
  type Named,
  type Options,
  type Tournament,
  type WindowDTO,
} from "../services/tournaments";
import { TournamentDetail } from "./Explorer";

const stages = [
  "Datos generales",
  "Sedes y ventanas",
  "Divisiones y categorías",
  "Precios y cupos",
  "Revisión y publicación",
];
const base = "org/tournaments";
export function Wizard() {
  const [options, setOptions] = useState<Options>(),
    [list, setList] = useState<Named[]>([]);
  const [current, setCurrent] = useState<Tournament>(),
    [step, setStep] = useState(0),
    [message, setMessage] = useState("");
  const [windows, setWindows] = useState<WindowDTO[]>([]),
    [entries, setEntries] = useState<Entry[]>([]);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  async function load(id: number) {
    const t = await apiRequest<Tournament>(base + "/" + id);
    setCurrent(t);
    setWindows(t.windows);
    setEntries(
      t.competitions.map((c) => ({
        division: c.division.id,
        category: c.category.id,
        format: c.format.id,
        capacity: c.capacity,
        price_override: c.price_override,
      })),
    );
  }
  useEffect(() => {
    const c = new AbortController();
    Promise.all([
      apiRequest<Options>(base + "/options", { signal: c.signal }),
      apiRequest<Named[]>(base, { signal: c.signal }),
    ])
      .then(([o, l]) => {
        if (!c.signal.aborted) {
          setOptions(o);
          setList(l);
        }
      })
      .catch((e) => {
        if (!c.signal.aborted) setMessage(e.message);
      });
    return () => c.abort();
  }, []);
  async function action(work: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await work();
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const command = (name: string, body: Record<string, unknown>) =>
    post(base + "/" + current!.id + "/" + name, {
      expected_version: current!.version,
      reason,
      ...body,
    });
  const divisions = options?.rules.filter((r) => r.kind === "division") ?? [],
    formats = options?.rules.filter((r) => r.kind === "format") ?? [];
  const courts =
    options?.clubs.flatMap((c) =>
      c.courts
        .filter((k) => k.active)
        .map((k) => ({ id: k.id, name: c.name + " · " + k.name })),
    ) ?? [];
  return (
    <main>
      <a href="/">Inicio</a>
      <h1>Gestionar torneos</h1>
      {message && <p role="alert">{message}</p>}
      {!options ? (
        <p>{message ? "Acceso no disponible" : "Cargando…"}</p>
      ) : (
        <fieldset disabled={busy}>
          {options.admin && (
            <label>
              Motivo de intervención administrativa
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                required
              />
            </label>
          )}
          <label>
            Torneo
            <select
              value={current?.id ?? ""}
              onChange={(e) => {
                const id = Number(e.target.value);
                void action(async () => {
                  if (id) await load(id);
                  else {
                    setCurrent(undefined);
                    setEntries([]);
                    setWindows([]);
                  }
                  setStep(0);
                });
              }}
            >
              <option value="">Nuevo torneo</option>
              {list.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </label>
          {current && (
            <button onClick={() => void action(() => load(current.id))}>
              Recargar versión guardada
            </button>
          )}
          <h2>
            {step + 1}. {stages[step]}
          </h2>
          {step === 0 && (
            <form
              key={current ? current.id + "-" + current.version : "new"}
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                const str = (k: string) => String(f.get(k) ?? "").trim();
                const general: General = {
                  name: str("name"),
                  dates: str("dates").split(/[,\s]+/),
                  timezone: str("timezone"),
                  currency: "ARS",
                  invitation_hours: Number(str("invitation_hours")),
                  payment_hours: Number(str("payment_hours")),
                  price_minor: Number(str("price_minor")),
                  unit: str("unit") as General["unit"],
                  policy: str("policy"),
                  closes_at: str("closes_at") || null,
                };
                void action(async () => {
                  let id = current?.id;
                  if (id) await command("configure", { general });
                  else {
                    id = (
                      await post<{ id: number }>(base, {
                        ...general,
                        reason,
                        organization: Number(str("organization")),
                      })
                    ).id;
                    setList(await apiRequest<Named[]>(base));
                  }
                  await load(id);
                  setStep(1);
                });
              }}
            >
              <label>
                Organización
                <select
                  name="organization"
                  disabled={!!current}
                  defaultValue={current?.organization.id}
                >
                  {options.organizations.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name}
                    </option>
                  ))}
                </select>
              </label>
              {(
                [
                  ["name", "Nombre"],
                  ["dates", "Fechas (AAAA-MM-DD, separadas por coma)"],
                  ["timezone", "Zona horaria IANA"],
                  ["invitation_hours", "Vigencia de invitación (horas)"],
                  ["payment_hours", "Plazo de pago (horas)"],
                  [
                    "price_minor",
                    "Precio base en centavos ARS (0 para torneo gratuito)",
                  ],
                  ["policy", "Política de cancelación"],
                  ["closes_at", "Cierre automático opcional (ISO con zona)"],
                ] as const
              ).map(([k, label]) => (
                <label key={k}>
                  {label}
                  <input
                    name={k}
                    required={k !== "closes_at"}
                    defaultValue={String(
                      current?.[k] ??
                        (k === "timezone"
                          ? "America/Argentina/Cordoba"
                          : k === "invitation_hours"
                            ? 48
                            : k === "payment_hours"
                              ? 24
                              : ""),
                    )}
                  />
                </label>
              ))}
              <label>
                Unidad
                <select name="unit" defaultValue={current?.unit}>
                  <option value="pair">Por pareja</option>
                  <option value="player">Por persona</option>
                </select>
              </label>
              <button>Guardar y continuar</button>
            </form>
          )}
          {step === 1 && (
            <>
              {options.clubs.map((club) => (
                <details key={club.id}>
                  <summary>
                    Horarios de {club.name} ({club.timezone})
                  </summary>
                  {club.openings.length === 0 ? (
                    <p>Sin horarios cargados.</p>
                  ) : (
                    <ul>
                      {club.openings.map((w, i) => (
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
                          · {w.start ? w.start + "–" + w.end : "Cerrado"}
                        </li>
                      ))}
                    </ul>
                  )}
                </details>
              ))}
              <ul>
                {windows.map((w, i) => (
                  <li key={i}>
                    {courts.find((c) => c.id === w.court)?.name} · {w.start} –{" "}
                    {w.end}{" "}
                    <button
                      onClick={() =>
                        setWindows(windows.filter((_, n) => n !== i))
                      }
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
                  setWindows([
                    ...windows,
                    {
                      court: Number(f.get("court")),
                      start: new Date(String(f.get("start"))).toISOString(),
                      end: new Date(String(f.get("end"))).toISOString(),
                    },
                  ]);
                }}
              >
                <label>
                  Cancha
                  <select required name="court">
                    {courts.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </label>
                {["start", "end"].map((k, i) => (
                  <label key={k}>
                    {i ? "Fin" : "Inicio"} (
                    {Intl.DateTimeFormat().resolvedOptions().timeZone})
                    <input type="datetime-local" name={k} required />
                  </label>
                ))}
                <button>Agregar ventana</button>
              </form>
              <button onClick={() => setStep(2)}>Continuar</button>
            </>
          )}
          {step === 2 && (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  const division = Number(f.get("division"));
                  const added = f
                    .getAll("categories")
                    .map(Number)
                    .filter(
                      (c) =>
                        !entries.some(
                          (r) => r.division === division && r.category === c,
                        ),
                    )
                    .map((category) => ({
                      division,
                      category,
                      format: Number(f.get("format")),
                      capacity: Number(f.get("capacity")),
                      price_override: null,
                    }));
                  setEntries([...entries, ...added]);
                }}
              >
                <label>
                  División
                  <select required name="division">
                    {divisions.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Categorías
                  <select multiple required name="categories">
                    {options.categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Formato
                  <select required name="format">
                    {formats.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Cupo por competencia
                  <input type="number" name="capacity" required min="1" />
                </label>
                <button>Agregar competencias</button>
              </form>
              <p>{entries.length} competencias seleccionadas</p>
              <button onClick={() => setStep(3)}>Continuar</button>
            </>
          )}
          {step === 3 && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void action(async () => {
                  await command("configure", {
                    windows,
                    competitions: entries,
                  });
                  await load(current!.id);
                  setStep(4);
                });
              }}
            >
              {entries.map((r, i) => (
                <fieldset key={r.division + "-" + r.category}>
                  <legend>
                    {divisions.find((d) => d.id === r.division)?.label} ·{" "}
                    {options.categories.find((c) => c.id === r.category)?.label}
                  </legend>
                  <label>
                    Formato de esta competencia
                    <select
                      value={r.format}
                      onChange={(e) =>
                        setEntries(
                          entries.map((v, n) =>
                            n === i
                              ? { ...v, format: Number(e.target.value) }
                              : v,
                          ),
                        )
                      }
                    >
                      {formats.map((f) => (
                        <option key={f.id} value={f.id}>
                          {f.label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Cupo
                    <input
                      type="number"
                      min="1"
                      required
                      value={r.capacity}
                      onChange={(e) =>
                        setEntries(
                          entries.map((v, n) =>
                            n === i
                              ? { ...v, capacity: Number(e.target.value) }
                              : v,
                          ),
                        )
                      }
                    />
                  </label>
                  <label>
                    Precio propio en centavos ARS (vacío para heredar, 0 para
                    gratuita)
                    <input
                      type="number"
                      min="0"
                      value={r.price_override ?? ""}
                      onChange={(e) =>
                        setEntries(
                          entries.map((v, n) =>
                            n === i
                              ? {
                                  ...v,
                                  price_override:
                                    e.target.value === ""
                                      ? null
                                      : Number(e.target.value),
                                }
                              : v,
                          ),
                        )
                      }
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() =>
                      setEntries(entries.filter((_, n) => n !== i))
                    }
                  >
                    Quitar competencia
                  </button>
                </fieldset>
              ))}
              <button>Guardar configuración</button>
            </form>
          )}
          {current && step === 4 && (
            <>
              <TournamentDetail item={current} />
              <p>Estado actual · {states[current.state]}</p>
              {(["publish", "open", "close"] as const).map((cmd, i) => (
                <button
                  key={cmd}
                  onClick={() =>
                    void action(async () => {
                      await command(
                        cmd,
                        cmd === "publish" ? { key: crypto.randomUUID() } : {},
                      );
                      await load(current.id);
                      setMessage("Cambio guardado.");
                    })
                  }
                >
                  {
                    [
                      "Publicar revisión",
                      "Abrir inscripción",
                      "Cerrar inscripción",
                    ][i]
                  }
                </button>
              ))}
            </>
          )}
          {step > 0 && (
            <button onClick={() => setStep(step - 1)}>Anterior</button>
          )}
          {current && step === 0 && (
            <button onClick={() => setStep(4)}>Ver estado y publicación</button>
          )}
        </fieldset>
      )}
    </main>
  );
}
