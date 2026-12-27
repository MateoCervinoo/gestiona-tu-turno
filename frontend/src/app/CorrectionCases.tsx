import { useEffect, useState, type FormEvent } from "react";
import { apiRequest } from "../services/accounts";
import { post } from "../services/tournaments";

type Case = {
  id: number;
  match_id: number;
  version: number;
  proposed: { sets: number[][] };
  reason: string;
  decision__reason: string | null;
};
export function CorrectionCases() {
  const [cases, setCases] = useState<Case[]>([]),
    [error, setError] = useState("");
  const endpoint = "admin/result-corrections";
  useEffect(() => {
    const c = new AbortController();
    apiRequest<Case[]>(endpoint, { signal: c.signal })
      .then(setCases)
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, []);
  async function resolve(e: FormEvent<HTMLFormElement>, id: number) {
    e.preventDefault();
    try {
      await post(endpoint + "/" + id + "/uphold", {
        reason: new FormData(e.currentTarget).get("reason"),
      });
      setCases(await apiRequest<Case[]>(endpoint));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <main>
      <h1>Correcciones deportivas</h1>
      {error && <p role="alert">{error}</p>}
      {cases.map((c) => (
        <section key={c.id}>
          <h2>Expediente {c.id}</h2>
          <p>
            Partido {c.match_id} · versión {c.version}
          </p>
          <p>{c.reason}</p>
          <p>
            Marcador solicitado ·{" "}
            {c.proposed.sets.map((s) => s.join("–")).join(", ")}
          </p>
          {c.decision__reason ? (
            <p>Resultado ratificado · {c.decision__reason}</p>
          ) : (
            <form onSubmit={(e) => void resolve(e, c.id)}>
              <label>
                Motivo de ratificación
                <input name="reason" required maxLength={500} />
              </label>
              <button>Ratificar el resultado vigente</button>
            </form>
          )}
        </section>
      ))}
    </main>
  );
}
