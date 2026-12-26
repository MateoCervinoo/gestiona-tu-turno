import { useEffect, useState, type FormEvent } from "react";
import { accountRequest, apiRequest, type Session } from "../services/accounts";

type Bank = { holder: string; alias: string; account_number: string };
type Movement = {
  id: number;
  amount: string;
  reference: string;
  status: string;
  reason: string;
  late: boolean;
  can_download: boolean;
  created_at: string;
  reviewed_at: string | null;
  reviewer_id: number | null;
  payer_id: number;
  submitted_by_id: number | null;
  submission_reason: string;
};
type Row = {
  id: number;
  tournament: number;
  economic_state: string;
  name: string;
  competition: number;
  state: string;
  deadline: string | null;
  timezone: string;
  can_report: boolean;
  members: { player__user_id: number; player__first_name: string }[];
  bank: Bank | null;
  policy: string;
  balances: {
    total: string;
    reported: string;
    validated: string;
    refunded: string;
    pending: string;
    excess: string;
  };
  transfers: Movement[];
  refunds: {
    id: number;
    amount: string;
    reason: string;
    actor_id: number;
    created_at: string;
    transfer_id: number;
  }[];
};
const labels: Record<string, string> = {
  OVERPAID: "Con excedente",
  FREE: "Sin costo",
  PAID: "Pago completo",
  PARTIAL: "Pago parcial",
  UNPAID: "Pendiente de pago",
  PENDING: "Pendiente de revisión",
  APPROVED: "Validado",
  REJECTED: "Rechazado",
  RESERVED: "Cupo reservado",
  CONFIRMED: "Inscripción confirmada",
  WAITLISTED: "Lista de espera",
  CANCELLED: "Cancelada",
  SUBMITTED: "Preinscripción presentada",
  WAITING_PARTNER: "Esperando al compañero",
};
type Report = {
  entries: Row[];
  totals: Record<
    string,
    { reported: string; validated: string; refunded: string; excess: string }
  >;
};
export function Payments() {
  const [rows, setRows] = useState<Row[]>([]);
  const [totals, setTotals] = useState<Report["totals"]>({});
  const [session, setSession] = useState<Session>();
  const [bank, setBank] = useState<Bank | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [filters, setFilters] = useState(["", "", ""]);
  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    async function load() {
      const user = await accountRequest<Session>("session", options);
      setSession(user);
      const report = await apiRequest<Report>("payments", options);
      setRows(report.entries);
      setTotals(report.totals);
      if (user.active?.role === "organizer")
        setBank(await apiRequest<Bank | null>("payments/bank", options));
    }
    load().catch((e) => {
      if (!controller.signal.aborted) setMessage(String(e));
    });
    return () => controller.abort();
  }, []);
  async function save(
    event: FormEvent<HTMLFormElement>,
    path: string,
    action: string,
  ) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setMessage("");
    try {
      if (action === "upload" || action === "refund") {
        form.dataset.key ??= crypto.randomUUID();
        data.set("key", form.dataset.key);
      }
      if (["approve", "reject", "refund"].includes(action))
        data.set("action", action);
      await apiRequest(path, {
        method: action === "bank" ? "PUT" : "POST",
        body: action === "upload" ? data : Object.fromEntries(data),
        csrf: session?.csrf,
      });
      const report = await apiRequest<Report>("payments");
      setRows(report.entries);
      setTotals(report.totals);
      delete form.dataset.key;
      if (action === "upload" || action === "refund") form.reset();
      setMessage("Operación registrada.");
    } catch (e) {
      setMessage(String(e));
    } finally {
      setBusy(false);
    }
  }
  const role = session?.active?.role;
  const selected = rows.filter(
    (r) =>
      (!filters[0] || String(r.tournament) === filters[0]) &&
      (!filters[1] || String(r.competition) === filters[1]) &&
      (!filters[2] ||
        r.state === filters[2] ||
        r.economic_state === filters[2] ||
        r.transfers.some((t) => t.status === filters[2])),
  );
  return (
    <main>
      <h1>Pagos de inscripciones</h1>
      <p role="status">{message}</p>
      {role === "organizer" && (
        <details>
          <summary>Cuenta bancaria de la organización</summary>
          <form
            key={JSON.stringify(bank)}
            onSubmit={(e) => save(e, "payments/bank", "bank")}
          >
            <label>
              Titular
              <input name="holder" required defaultValue={bank?.holder} />
            </label>
            <label>
              Alias
              <input name="alias" defaultValue={bank?.alias} />
            </label>
            <label>
              CBU o CVU
              <input
                name="account_number"
                pattern="[0-9]{22}"
                defaultValue={bank?.account_number}
              />
            </label>
            <button disabled={busy}>Guardar cuenta</button>
          </form>
        </details>
      )}
      {["organizer", "admin"].includes(role ?? "") && (
        <section>
          <h2>Filtros</h2>
          {["Torneo", "Competencia", "Estado"].map((name, i) => (
            <label key={name}>
              {name}
              <select
                value={filters[i]}
                onChange={(e) =>
                  setFilters(
                    filters.map((v, j) => (i === j ? e.target.value : v)),
                  )
                }
              >
                <option value="">Todos</option>
                {Array.from(
                  new Set(
                    rows.flatMap((r) =>
                      i === 0
                        ? [String(r.tournament)]
                        : i === 1
                          ? [String(r.competition)]
                          : [
                              r.state,
                              r.economic_state,
                              ...r.transfers.map((t) => t.status),
                            ],
                    ),
                  ),
                ).map((v) => (
                  <option key={v} value={v}>
                    {i === 0
                      ? rows.find((r) => String(r.tournament) === v)?.name
                      : (labels[v] ?? v)}
                  </option>
                ))}
              </select>
            </label>
          ))}
        </section>
      )}
      {Object.entries(totals)
        .filter(([id]) => !filters[0] || filters[0] === id)
        .map(([id, t]) => (
          <section key={id}>
            <h2>
              Resumen · {rows.find((r) => String(r.tournament) === id)?.name}
            </h2>
            <p>
              Presentado ARS {t.reported} · Validado neto ARS {t.validated} ·
              Devuelto ARS {t.refunded} · Excedente ARS {t.excess}
            </p>
          </section>
        ))}
      {(role === "organizer" || role === "admin") && (
        <details>
          <summary>Vencimientos de reservas</summary>
          <ol>
            {selected
              .filter((r) => r.state === "RESERVED" && r.deadline)
              .sort((a, b) => Date.parse(a.deadline!) - Date.parse(b.deadline!))
              .map((r) => (
                <li key={r.id}>
                  {r.name} · Inscripción {r.id} ·{" "}
                  {Date.parse(r.deadline!) <= Date.now() ? "Vencida" : "Vence"}{" "}
                  {new Date(r.deadline!).toLocaleString("es-AR", {
                    timeZone: r.timezone,
                  })}{" "}
                  ({r.timezone})
                </li>
              ))}
          </ol>
        </details>
      )}
      {!selected.length && <p>Sin inscripciones para mostrar.</p>}
      {selected.map((r) => (
        <section key={r.id}>
          <h2>
            {r.name} · Inscripción {r.id}
          </h2>
          <p>
            Competencia {r.competition} · {labels[r.state] ?? r.state} ·{" "}
            {labels[r.economic_state]}
          </p>
          <dl>
            {Object.entries({
              Total: r.balances.total,
              Presentado: r.balances.reported,
              Validado: r.balances.validated,
              Pendiente: r.balances.pending,
              Excedente: r.balances.excess,
              Devuelto: r.balances.refunded,
            }).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>ARS {v}</dd>
              </div>
            ))}
          </dl>
          {r.deadline && (
            <p>
              Plazo de pago ({r.timezone}) hasta{" "}
              {new Date(r.deadline).toLocaleString("es-AR", {
                timeZone: r.timezone,
              })}
            </p>
          )}
          <p>{r.policy}</p>
          {r.bank && (
            <div>
              <p>{Object.values(r.bank).filter(Boolean).join(" · ")}</p>
              <button
                onClick={() =>
                  navigator.clipboard
                    .writeText(r.bank!.account_number || r.bank!.alias)
                    .then(() => setMessage("Dato bancario copiado."))
                    .catch(() =>
                      setMessage("Seleccioná el dato para copiarlo."),
                    )
                }
              >
                Copiar cuenta
              </button>
            </div>
          )}
          {r.state === "RESERVED" &&
            r.balances.pending === "0.00" &&
            (r.balances.excess === "0.00" || role !== "player") && (
              <form
                onSubmit={(e) => save(e, `payments/${r.id}/confirm`, "confirm")}
              >
                {r.balances.excess !== "0.00" && (
                  <label>
                    Motivo de confirmación con excedente
                    <input name="reason" required />
                  </label>
                )}
                <button disabled={busy}>Confirmar inscripción</button>
              </form>
            )}
          {r.can_report && (
            <form
              onSubmit={(e) => save(e, `payments/${r.id}/transfers`, "upload")}
            >
              {role !== "player" && (
                <>
                  <label>
                    Integrante que pagó
                    <select name="payer_id" required>
                      {r.members.map((m) => (
                        <option
                          key={m.player__user_id}
                          value={m.player__user_id}
                        >
                          {m.player__first_name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Motivo de carga asistida
                    <input name="submission_reason" required />
                  </label>
                </>
              )}
              <label>
                Importe en ARS
                <input
                  name="amount"
                  type="number"
                  step=".01"
                  min=".01"
                  required
                />
              </label>
              <label>
                Referencia bancaria
                <input name="reference" required />
              </label>
              <label>
                Comprobante PDF, PNG o JPEG (hasta 5 MiB)
                <input
                  name="proof"
                  type="file"
                  accept="application/pdf,image/png,image/jpeg"
                  required
                />
              </label>
              <button disabled={busy}>Presentar transferencia</button>
            </form>
          )}
          {r.transfers.map((t) => (
            <article key={t.id}>
              <h3>Transferencia {t.reference}</h3>
              <p>
                ARS {t.amount} · {labels[t.status]}{" "}
                {t.late && "· Fuera de término"}
              </p>
              <p>{t.reason}</p>
              {role !== "player" && (
                <details>
                  <summary>Historial de operación</summary>
                  <p>
                    Presentada por cuenta {t.submitted_by_id ?? t.payer_id} el{" "}
                    {new Date(t.created_at).toLocaleString("es-AR", {
                      timeZone: r.timezone,
                    })}{" "}
                    · Pagador {t.payer_id} {t.submission_reason}
                  </p>
                  {t.reviewed_at && (
                    <p>
                      Revisión por cuenta {t.reviewer_id} el{" "}
                      {new Date(t.reviewed_at).toLocaleString("es-AR", {
                        timeZone: r.timezone,
                      })}
                    </p>
                  )}
                </details>
              )}
              {t.can_download && (
                <a href={`/api/v1/payments/${r.id}/transfers/${t.id}/proof`}>
                  Descargar comprobante
                </a>
              )}
              {role !== "player" &&
                (t.status === "PENDING"
                  ? ["approve", "reject"]
                  : t.status === "APPROVED"
                    ? ["refund"]
                    : []
                ).map((action) => (
                  <form
                    key={action}
                    onSubmit={(e) =>
                      save(
                        e,
                        `payments/${r.id}/transfers/${t.id}/review`,
                        action,
                      )
                    }
                  >
                    {action === "refund" && (
                      <label>
                        Importe a devolver
                        <input
                          type="number"
                          name="amount"
                          min=".01"
                          step=".01"
                          required
                        />
                      </label>
                    )}
                    <label>
                      Motivo
                      <input name="reason" required={action !== "approve"} />
                    </label>
                    <button disabled={busy}>
                      {
                        {
                          approve: "Validar",
                          reject: "Rechazar",
                          refund: "Registrar devolución",
                        }[action]
                      }
                    </button>
                  </form>
                ))}
            </article>
          ))}
          {r.refunds.map((f) => (
            <p key={f.id}>
              Devolución de ARS {f.amount} · {f.reason} ·{" "}
              {new Date(f.created_at).toLocaleString("es-AR", {
                timeZone: r.timezone,
              })}{" "}
              {role !== "player" &&
                `· Cuenta ${f.actor_id} · Transferencia ${f.transfer_id}`}
            </p>
          ))}
          {role === "organizer" && (
            <a
              href={
                "https://wa.me/?text=" +
                encodeURIComponent(
                  `Consultá el estado de tu inscripción en ${r.name} desde tu panel de pagos.`,
                )
              }
              target="_blank"
              rel="noreferrer"
            >
              Preparar mensaje de WhatsApp
            </a>
          )}
        </section>
      ))}
    </main>
  );
}
