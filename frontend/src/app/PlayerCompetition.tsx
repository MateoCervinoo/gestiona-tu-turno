import { PublishedSchedule } from "./PublishedSchedule";
import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";
import { post } from "../services/tournaments";
import { LiveResults } from "./LiveResults";

type HistoryItem = {
  tournament: string;
  category: string;
  started_at: string;
  won: boolean;
  partner: string[];
  opponents: string[];
  sets: number[][];
  group: number | null;
  round: number | null;
  state: string;
  substitution: boolean;
  title: string | null;
};
export function SportHistory({ player }: { player: number }) {
  const [rows, setRows] = useState<HistoryItem[]>([]),
    [error, setError] = useState("");
  useEffect(() => {
    const c = new AbortController();
    apiRequest<HistoryItem[]>(`players/${player}/history`, { signal: c.signal })
      .then(setRows)
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, [player]);
  return (
    <section>
      <h2>Historial deportivo</h2>
      {error && <p role="alert">{error}</p>}
      <ul>
        {rows.map((h, i) => (
          <li key={i}>
            {new Date(h.started_at).toLocaleDateString("es-AR")} ·{" "}
            {h.tournament} · {h.category} ·{" "}
            {h.group ? "Grupo " + h.group : "Ronda " + h.round} ·{" "}
            {h.won ? "Victoria" : "Derrota"} · {h.partner.join(", ")} vs.{" "}
            {h.opponents.join(" / ")} ·{" "}
            {h.sets.map((s) => s.join("–")).join(", ")}{" "}
            {h.substitution && "· Sustitución"} {h.title}
          </li>
        ))}
      </ul>
    </section>
  );
}
type Proposal = {
  id: number;
  tournament: string;
  incoming: string;
  outgoing: string;
  partner: string;
};
export function ReplacementList() {
  const [rows, setRows] = useState<Proposal[]>([]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    const c = new AbortController();
    apiRequest<Proposal[]>("replacements", { signal: c.signal })
      .then(setRows)
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, []);
  async function accept(id: number) {
    setBusy(true);
    try {
      await post("replacements/" + id + "/accept", {});
      setRows(await apiRequest<Proposal[]>("replacements"));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section>
      <h2>Sustituciones pendientes</h2>
      {error && <p role="alert">{error}</p>}
      {rows.map((r) => (
        <p key={r.id}>
          {r.tournament} · {r.incoming} reemplaza a {r.outgoing} junto a{" "}
          {r.partner}.{" "}
          <button disabled={busy} onClick={() => void accept(r.id)}>
            Aceptar cambio
          </button>
        </p>
      ))}
    </section>
  );
}
type Mine = {
  player: number;
  competitions: {
    id: number;
    tournament: number;
    name: string;
    category: string;
    entries: number[];
  }[];
};
export function PlayerCompetition() {
  const [data, setData] = useState<Mine>(),
    [selected, select] = useState(0),
    [error, setError] = useState("");
  useEffect(() => {
    const c = new AbortController();
    apiRequest<Mine>("players/me/competitions", { signal: c.signal })
      .then((d) => {
        setData(d);
        select(d.competitions[0]?.id ?? 0);
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, []);
  const competition = data?.competitions.find((c) => c.id === selected);
  return (
    <main>
      <h1>Mis competencias</h1>
      <PublishedSchedule />
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <label>
            Competencia
            <select value={selected} onChange={(e) => select(+e.target.value)}>
              {data.competitions.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} · {c.category}
                </option>
              ))}
            </select>
          </label>
          {competition && (
            <>
              <p>Mi pareja · {competition.entries.join(", ")}</p>
              <LiveResults
                key={selected}
                tournament={competition.tournament}
                competition={selected}
              />
            </>
          )}
          <ReplacementList />
          <SportHistory player={data.player} />
        </>
      )}
    </main>
  );
}
