import { useState, type FormEvent } from "react";
import { apiRequest } from "../services/accounts";
import { post } from "../services/tournaments";

type Pair = { id: number; members: string[]; member_ids: number[] };
export function SportActions({
  base,
  pairs,
  refresh,
}: {
  base: string;
  pairs: Pair[];
  refresh: () => Promise<void>;
}) {
  const [message, setMessage] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [candidates, setCandidates] = useState<
    { id: number; first_name: string; last_name: string }[]
  >([]);
  const [query, setQuery] = useState("");
  async function send(event: FormEvent<HTMLFormElement>, action: string) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (action === "finish") {
        const r = await post<{ champion: number; runner_up: number }>(
          base + "/finish",
          {},
        );
        setMessage(
          "Campeón: pareja " +
            r.champion +
            ". Subcampeón: pareja " +
            r.runner_up +
            ".",
        );
      }
      if (action === "decision") {
        await post(base + "/groups/" + values.get("group") + "/decision", {
          entries: String(values.get("entries")).split(",").map(Number),
          reason: values.get("reason"),
        });
        setMessage("Desempate registrado.");
      }
      if (action === "replace") {
        await post(base + "/replacements", {
          ...Object.fromEntries(values),
          injury: values.has("injury"),
          refer_fiscal: values.has("refer_fiscal"),
          key: crypto.randomUUID(),
        });
        setMessage("Sustitución pendiente de las aceptaciones.");
      }
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      <details>
        <summary>Cambio de compañero</summary>
        <label>
          Buscar sustituto por nombre
          <input value={query} onChange={(e) => setQuery(e.target.value)} />
        </label>
        <button
          onClick={async () => {
            try {
              setCandidates(
                await apiRequest(
                  "registrations/partners?q=" + encodeURIComponent(query),
                ),
              );
            } catch (e) {
              setError((e as Error).message);
            }
          }}
        >
          Buscar jugador
        </button>
        <form onSubmit={(e) => void send(e, "replace")}>
          <fieldset disabled={busy}>
            <label>
              Jugador a reemplazar
              <select name="member" required>
                {pairs.flatMap((p) =>
                  p.members.map((name, i) => (
                    <option key={p.member_ids[i]} value={p.member_ids[i]}>
                      {name} · pareja {p.id}
                    </option>
                  )),
                )}
              </select>
            </label>
            <label>
              Sustituto
              <select name="incoming" required>
                {candidates.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.first_name} {c.last_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <input name="injury" type="checkbox" />
              Cambio por lesión
            </label>
            <label>
              <input name="refer_fiscal" type="checkbox" />
              Derivar a fiscal
            </label>
            <label>
              Motivo
              <input name="reason" required maxLength={500} />
            </label>
            <button>Proponer cambio</button>
          </fieldset>
        </form>
      </details>
      <details>
        <summary>Desempate manual</summary>
        <form onSubmit={(e) => void send(e, "decision")}>
          <fieldset disabled={busy}>
            <label>
              Número de grupo
              <input name="group" type="number" min="1" required />
            </label>
            <label>
              Parejas empatadas en orden final, separadas por comas
              <input name="entries" required pattern="[0-9]+(, *[0-9]+)+" />
            </label>
            <label>
              Fundamento
              <input name="reason" required maxLength={500} />
            </label>
            <button>Registrar resolución</button>
          </fieldset>
        </form>
      </details>
      <details>
        <summary>Finalizar competencia</summary>
        <form onSubmit={(e) => void send(e, "finish")}>
          <button disabled={busy}>Confirmar posiciones finales</button>
        </form>
      </details>
    </section>
  );
}
