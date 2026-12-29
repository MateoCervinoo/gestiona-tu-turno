import { useEffect, useState, type FormEvent } from "react";
import { accountRequest, apiRequest, type Session } from "../services/accounts";
import type { Tournament } from "../services/tournaments";

import { SportingRecords } from "./SportingRecords";
import { Availability } from "./Availability";

interface Entry {
  expires_at: string;
  submitted_at: string | null;
  reserved_until: string | null;
  timezone: string;
  conditions: {
    division: string;
    category: string;
    amount: number;
    unit: string;
    policy: string;
    revision: number;
  };
  revision_offer: {
    publication: number;
    accepted: boolean;
    terms: {
      policy: string;
      unit: string;
      dates: string[];
      timezone: string;
      windows: { club_name: string; start: string; end: string }[];
      competition: Tournament["competitions"][number];
    };
  } | null;
  case: string | null;
  proposal: boolean;
  options: { id: number; label: string }[];
  history: { action: string; reason: string; created_at: string }[];
  members: { id: number; name: string; own: boolean; consented: boolean }[];
  notices: string[];
  id: number;
  tournament: string;
  competition: number;
  state: string;
}
const labels: Record<string, string> = {
  WAITING_PARTNER: "Pendiente de consentimiento",
  SUBMITTED: "Preinscripción presentada",
  FISCAL_REQUESTED: "Derivada al fiscal",
  WAITLISTED: "En lista de espera",
  RESERVED: "Cupo reservado",
  CONFIRMED: "Inscripción confirmada",
  REJECTED: "Rechazada",
  CANCELLED: "Cancelada",
};

const actionLabels: Record<string, string> = {
  approve: "Aprobar",
  reject: "Rechazar",
  refer: "Solicitar fiscalización",
  cancel: "Confirmar baja",
  multiple: "Autorizar participación múltiple",
  age_exception: "Autorizar excepción de edad",
  take: "Tomar caso",
  provisional: "Dejar provisional",
  needs_info: "Pedir información",
  info: "Responder solicitud de información",
  appeal: "Solicitar revisión administrativa",
  revision_accepted: "Nueva publicación aceptada por ambos integrantes",
  reopen_review: "Reabrir en un nuevo caso fiscal",
  resolve_appeal: "Resolver revisión administrativa",
  whatsapp_acceptance: "Aceptación por WhatsApp",
};
function noticeText(event: string) {
  if (event.startsWith("schedule-")) return "Se publicó una actualización de tu cronograma.";
  const economic: Record<string, string> = {
    RECEIVED: "Comprobante recibido",
    PARTIAL: "Pago parcial validado",
    APPROVED: "Pago validado",
    REJECTED: "Comprobante rechazado",
    REFUND: "Devolución registrada",
    REVISION: "Nueva publicación para reconfirmar",
  };
  if (event === "PAYMENT_EXPIRED") return "Plazo de pago vencido";
  if (event === "CONFIRMED") return "Inscripción confirmada";
  const match = /^([A-Z]+)_\d+$/.exec(event);
  return (match && economic[match[1]]) || noticeLabels[event] || event;
}
const caseLabels: Record<string, string> = {
  REQUESTED: "Solicitada",
  IN_REVIEW: "En revisión",
  NEEDS_INFO: "Información solicitada",
  APPROVED: "Aprobada",
  REJECTED: "Rechazada",
  PROVISIONAL: "Provisional",
  ADMIN_REVIEW: "Revisión administrativa",
  RESOLVED: "Resuelta",
};
const noticeLabels: Record<string, string> = {
  INVITED: "Invitación recibida",
  EXPIRED: "Invitación vencida",
  APPROVE: "Aprobación deportiva",
  REJECT: "Preinscripción rechazada",
  RESERVED: "Cupo reservado",
  CANCEL: "Baja confirmada",
};
function actions(entry: Entry, role: string): string[] {
  if (role === "admin")
    return entry.case === "ADMIN_REVIEW"
      ? ["resolve_appeal", "reopen_review"]
      : [];
  if (role === "fiscal")
    return ["REQUESTED", "IN_REVIEW", "PROVISIONAL", "NEEDS_INFO"].includes(
      entry.case || "",
    )
      ? [
          ...(entry.case === "REQUESTED" ? ["take"] : []),
          "approve",
          "reject",
          "provisional",
          "needs_info",
        ]
      : [];
  if (role === "player" && ["APPROVED", "REJECTED"].includes(entry.case || ""))
    return ["appeal"];
  if (role !== "organizer") return [];
  const result: string[] = [];
  if (entry.state === "SUBMITTED") result.push("approve", "reject", "refer");
  if (["SUBMITTED", "FISCAL_REQUESTED"].includes(entry.state))
    result.push("age_exception", "multiple");
  if (entry.case === "NEEDS_INFO") result.push("info");
  if (entry.state === "RESERVED" && !entry.case) result.push("refer");
  if (["WAITLISTED", "RESERVED", "CONFIRMED"].includes(entry.state)) result.push("cancel");
  if (["APPROVED", "REJECTED", "RESOLVED"].includes(entry.case || ""))
    result.push("appeal");
  return result;
}
export function Registrations() {
  const [session, setSession] = useState<Session>();
  const [entries, setEntries] = useState<Entry[]>([]);
  const [tournament, setTournament] = useState<Tournament>();
  const [message, setMessage] = useState("");
  const [recordMember, setRecordMember] = useState<number>();
  const [editing, setEditing] = useState<number>();
  const [partnerMode, setPartnerMode] = useState("email");
  const [search, setSearch] = useState("");
  const [partners, setPartners] = useState<
    { id: number; first_name: string; last_name: string }[]
  >([]);
  const [busy, setBusy] = useState(false);
  const [token, setToken] = useState(() => window.location.hash.slice(1));
  const query = new URLSearchParams(window.location.search);
  const tournamentId = query.get("torneo");
  const invitedEntry = entries.find(
    (e) => e.id === Number(query.get("invitacion")),
  );
  const competitionId = Number(query.get("competencia"));
  const competition = tournament?.competitions.find(
    (c) => c.id === competitionId,
  );
  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    async function load() {
      const current = await accountRequest<Session>("session", options);
      setSession(current);
      if (!current.email) return;
      setEntries(await apiRequest<Entry[]>("registrations", options));
      if (tournamentId)
        setTournament(
          await apiRequest<Tournament>("tournaments/" + tournamentId, options),
        );
    }
    load().catch((e) => {
      if (!controller.signal.aborted) setMessage(e.message);
    });
    return () => controller.abort();
  }, [tournamentId]);
  async function command(path: string, body: Record<string, unknown>) {
    if (!session || busy) return;
    setBusy(true);
    try {
      await apiRequest(path, { method: "POST", csrf: session.csrf, body });
      setEntries(await apiRequest<Entry[]>("registrations"));
      setMessage("Cambio registrado.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Error al guardar.");
    } finally {
      setBusy(false);
    }
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || busy) return;
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    try {
      const result = await apiRequest<Entry>(
        token ? "registrations/consent" : "registrations",
        {
          method: "POST",
          csrf: session.csrf,
          body: token
            ? { token }
            : {
                ...fields,
                tournament: tournament?.id,
                competition: competitionId,
              },
        },
      );
      setMessage(labels[result.state] || result.state);
      if (token) {
        window.history.replaceState(null, "", window.location.pathname);
        setToken("");
      }
      setEntries(await apiRequest<Entry[]>("registrations"));
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "No se pudo guardar.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main>
      <h1>Inscripciones</h1>
      <p role="status">{message}</p>
      {session && !session.email && (
        <p>
          <a href="/cuenta/login">Ingresá</a> o{" "}
          <a href="/registro">registrate</a> y volvé a abrir la invitación.
        </p>
      )}
      {session?.email && (
        <>
          {token ? (
            <form onSubmit={submit}>
              {invitedEntry && (
                <>
                  <h2>{invitedEntry.tournament}</h2>
                  <p>
                    {invitedEntry.conditions.division} ·{" "}
                    {invitedEntry.conditions.category}
                  </p>
                  <p>
                    {(invitedEntry.conditions.amount / 100).toLocaleString(
                      "es-AR",
                      { style: "currency", currency: "ARS" },
                    )}{" "}
                    por{" "}
                    {invitedEntry.conditions.unit === "pair"
                      ? "pareja"
                      : "persona"}{" "}
                    · {invitedEntry.conditions.policy}
                  </p>
                </>
              )}
              <button disabled={busy || !invitedEntry}>
                Confirmar mi participación
              </button>
            </form>
          ) : (
            competition && (
              <form onSubmit={submit}>
                <h2>{tournament?.name}</h2>
                <p>
                  {competition.division.label} · {competition.category.label}
                </p>
                {session.active?.role === "organizer" && (
                  <label>
                    Correo del primer integrante
                    <input type="email" name="first_email" required />
                  </label>
                )}
                <label>
                  Elegir compañero
                  <select
                    value={partnerMode}
                    onChange={(e) => setPartnerMode(e.target.value)}
                  >
                    <option value="email">Por correo</option>
                    <option value="registered">
                      Buscar jugador registrado
                    </option>
                  </select>
                </label>
                {partnerMode === "registered" ? (
                  <>
                    <label>
                      Nombre o apellido
                      <input
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                      />
                    </label>
                    <button
                      type="button"
                      onClick={() =>
                        apiRequest<typeof partners>(
                          "registrations/partners?q=" +
                            encodeURIComponent(search),
                        )
                          .then(setPartners)
                          .catch((e) => setMessage(e.message))
                      }
                    >
                      Buscar
                    </button>
                    <label>
                      Jugador
                      <select required name="partner" defaultValue="">
                        <option value="">Elegí un jugador</option>
                        {partners.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.first_name} {p.last_name}
                          </option>
                        ))}
                      </select>
                    </label>
                  </>
                ) : (
                  <label>
                    Correo del compañero
                    <input type="email" name="partner_email" required />
                  </label>
                )}
                <button disabled={busy}>
                  {session.active?.role === "organizer"
                    ? "Invitar a ambos integrantes"
                    : "Confirmar mi participación e invitar"}
                </button>
              </form>
            )
          )}
          <a href="/torneos">Elegir una competencia</a>
          <ul>
            {entries.map((e) => (
              <li key={e.id} data-testid={`inscripcion-${e.id}`}>
                <h2>{e.tournament}</h2>
                <p>
                  {e.conditions.division} · {e.conditions.category} ·{" "}
                  {labels[e.state] || e.state}
                </p>
                <p>
                  {(e.conditions.amount / 100).toLocaleString("es-AR", {
                    style: "currency",
                    currency: "ARS",
                  })}{" "}
                  por {e.conditions.unit === "pair" ? "pareja" : "persona"} ·
                  Revisión {e.conditions.revision}
                </p>
                {e.state === "WAITING_PARTNER" && (
                  <p>
                    Invitación válida hasta{" "}
                    {new Date(e.expires_at).toLocaleString("es-AR", {
                      timeZone: e.timezone,
                    })}{" "}
                    ({e.timezone})
                  </p>
                )}
                {e.state === "WAITLISTED" && e.submitted_at && (
                  <p>
                    Orden de espera por presentación del{" "}
                    {new Date(e.submitted_at).toLocaleString("es-AR", {
                      timeZone: e.timezone,
                    })}{" "}
                    ({e.timezone})
                  </p>
                )}
                {e.state === "RESERVED" && e.reserved_until && (
                  <p>
                    Plazo de reserva hasta{" "}
                    {new Date(e.reserved_until).toLocaleString("es-AR", {
                      timeZone: e.timezone,
                    })}{" "}
                    ({e.timezone})
                  </p>
                )}
                <p>{e.conditions.policy}</p>
                {e.revision_offer && (
                  <section>
                    <h3>Nuevas condiciones para reconfirmar</h3>
                    <p>
                      {e.revision_offer.terms.competition.division.label} ·{" "}
                      {e.revision_offer.terms.competition.category.label} ·{" "}
                      {(
                        e.revision_offer.terms.competition.effective_price / 100
                      ).toLocaleString("es-AR", {
                        style: "currency",
                        currency: "ARS",
                      })}{" "}
                      por{" "}
                      {e.revision_offer.terms.unit === "pair"
                        ? "pareja"
                        : "persona"}
                    </p>
                    <p>
                      {e.revision_offer.terms.dates.join(" · ")} ·{" "}
                      {e.revision_offer.terms.policy}
                    </p>
                    <ul>
                      {e.revision_offer.terms.windows.map((w) => (
                        <li key={w.start + w.club_name}>
                          {w.club_name} ·{" "}
                          {new Date(w.start).toLocaleString("es-AR", {
                            timeZone: e.revision_offer!.terms.timezone,
                          })}{" "}
                          –{" "}
                          {new Date(w.end).toLocaleTimeString("es-AR", {
                            timeZone: e.revision_offer!.terms.timezone,
                          })}
                        </li>
                      ))}
                    </ul>
                    {e.revision_offer.accepted ? (
                      <p>Esperando la aceptación del compañero.</p>
                    ) : (
                      <button
                        disabled={busy}
                        onClick={() =>
                          void command(
                            `registrations/${e.id}/revisions/${e.revision_offer!.publication}/consent`,
                            {},
                          )
                        }
                      >
                        Aceptar la nueva publicación
                      </button>
                    )}
                  </section>
                )}
                {e.state === "WAITING_PARTNER" && (
                  <a
                    href={
                      "https://wa.me/?text=" +
                      encodeURIComponent(
                        "Tenés una invitación a " +
                          e.tournament +
                          ". Ingresá con tu cuenta en " +
                          window.location.origin +
                          "/inscripciones",
                      )
                    }
                  >
                    Compartir invitación por WhatsApp
                  </a>
                )}
                {e.state === "WAITING_PARTNER" &&
                  session.active?.role === "player" &&
                  e.members
                    .filter((p) => p.own && !p.consented)
                    .map((p) => (
                      <button
                        disabled={busy}
                        key={p.id}
                        onClick={() =>
                          void command(
                            `registrations/${e.id}/participants/${p.id}/consent`,
                            {},
                          )
                        }
                      >
                        Aceptar estas condiciones y participar
                      </button>
                    ))}
                {e.members
                  .filter((p) => p.own || session.active?.role === "organizer")
                  .map((p) => (
                    <div key={p.id}>
                      <button
                        onClick={() =>
                          setEditing(editing === p.id ? undefined : p.id)
                        }
                      >
                        Disponibilidad de {p.name}
                      </button>
                      {editing === p.id && (
                        <Availability
                          path={`registrations/${e.id}/participants/${p.id}/availability`}
                          csrf={session.csrf}
                          organizer={session.active?.role === "organizer"}
                        />
                      )}
                    </div>
                  ))}
                {session.active &&
                  session.active.role !== "player" &&
                  !["WAITING_PARTNER", "CANCELLED"].includes(e.state) &&
                  e.members.map((p) => (
                    <div key={p.id}>
                      <button
                        onClick={() =>
                          setRecordMember(
                            recordMember === p.id ? undefined : p.id,
                          )
                        }
                      >
                        Ficha privada de {p.name}
                      </button>
                      {recordMember === p.id && (
                        <SportingRecords
                          path={`registrations/${e.id}/participants/${p.id}/records`}
                          csrf={session.csrf}
                          role={session.active!.role}
                        />
                      )}
                    </div>
                  ))}
                {e.case && (
                  <p>Fiscalización · {caseLabels[e.case] || e.case}</p>
                )}
                {e.notices.length > 0 && (
                  <details>
                    <summary>Avisos</summary>
                    <ul>
                      {e.notices.map((n) => (
                        <li key={n}>
                          {noticeText(n)}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
                {e.history.length > 0 && (
                  <details>
                    <summary>Historial de revisión</summary>
                    <ul>
                      {e.history.map((h, i) => (
                        <li key={i}>
                          {actionLabels[h.action] || h.action} · {h.reason}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
                {session.active &&
                  actions(e, session.active.role).length > 0 && (
                    <form
                      onSubmit={(event) => {
                        event.preventDefault();
                        void command(
                          `registrations/${e.id}/review`,
                          Object.fromEntries(new FormData(event.currentTarget)),
                        );
                      }}
                    >
                      <label>
                        Decisión
                        <select name="action">
                          {actions(e, session.active.role).map((a) => (
                            <option value={a} key={a}>
                              {actionLabels[a]}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Motivo u observación privada
                        <textarea name="reason" />
                      </label>
                      <button disabled={busy}>Registrar decisión</button>
                    </form>
                  )}
                {(e.state === "REJECTED" ||
                  (e.state === "RESERVED" && e.case === "REJECTED")) &&
                  ["fiscal", "organizer"].includes(
                    session.active?.role || "",
                  ) &&
                  e.options.length > 0 && (
                    <form
                      onSubmit={(event) => {
                        event.preventDefault();
                        void command(
                          `registrations/${e.id}/proposals`,
                          Object.fromEntries(new FormData(event.currentTarget)),
                        );
                      }}
                    >
                      <label>
                        Competencia propuesta
                        <select name="competition">
                          {e.options.map((o) => (
                            <option key={o.id} value={o.id}>
                              {o.label}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Motivo del cambio
                        <textarea name="reason" required />
                      </label>
                      <button disabled={busy}>
                        Proponer cambio por 24 horas
                      </button>
                    </form>
                  )}
                {e.proposal &&
                  e.state === "WAITING_PARTNER" &&
                  session.active?.role === "organizer" &&
                  e.members
                    .filter((p) => !p.consented)
                    .map((p) => (
                      <button
                        disabled={busy}
                        key={p.id}
                        onClick={() =>
                          void command(
                            `registrations/${e.id}/participants/${p.id}/acceptance`,
                            {},
                          )
                        }
                      >
                        Registrar aceptación por WhatsApp de {p.name}
                      </button>
                    ))}
              </li>
            ))}
          </ul>
        </>
      )}
    </main>
  );
}
