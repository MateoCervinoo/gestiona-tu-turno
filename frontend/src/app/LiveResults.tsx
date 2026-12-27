import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";

type Match = {
  number: number;
  group: number | null;
  round: number | null;
  state: string;
  winner: number | null;
  left: number | null;
  right: number | null;
  sets: number[][];
  unfinished: number[] | null;
  award: string | null;
  left_source: number | null;
  right_source: number | null;
  names: string[][] | null;
};
type Row = {
  entry: number;
  position: number | null;
  played: number;
  won: number;
  lost: number;
  set_diff: number;
  game_diff: number;
  qualified: boolean | null;
};
type Result = {
  state: string;
  competitions: {
    id: number;
    champion: number | null;
    runner_up: number | null;
    matches: Match[];
    groups: { number: number; table: Row[] }[];
  }[];
};
const labels: Record<string, string> = {
  WAITING_PARTICIPANTS: "Esperando parejas",
  READY: "Preparado",
  IN_PROGRESS: "En curso",
  FINISHED: "Finalizado",
  SUSPENDED: "Suspendido",
  RETIRED: "Abandono por lesión",
  WALKOVER: "Incomparecencia",
  CANCELLED: "Cancelado",
};

export function LiveResults({
  tournament,
  competition,
}: {
  tournament: number;
  competition?: number;
}) {
  const [data, setData] = useState<Result>();
  const [stateFilter, filter] = useState("");
  const [round, selectRound] = useState(0);
  const [updated, setUpdated] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let controller: AbortController | undefined;
    let terminal = false;
    async function refresh() {
      clearTimeout(timer);
      controller?.abort();
      if (document.hidden || terminal) return;
      const active = new AbortController();
      controller = active;
      try {
        const value = await apiRequest<Result>(
          `tournaments/${tournament}/results`,
          { signal: active.signal },
        );
        if (active.signal.aborted) return;
        setData(value);
        setUpdated(new Date().toLocaleTimeString("es-AR"));
        setError("");
        terminal =
          ["FINISHED", "CANCELLED"].includes(value.state) ||
          Boolean(
            competition &&
            value.competitions.find((c) => c.id === competition)?.champion,
          );
      } catch (e) {
        if (!active.signal.aborted) setError((e as Error).message);
      }
      if (!active.signal.aborted && !terminal)
        timer = setTimeout(refresh, 8000);
    }
    void refresh();
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("competitive-result", refresh);
    return () => {
      clearTimeout(timer);
      controller?.abort();
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("competitive-result", refresh);
    };
  }, [tournament, competition]);
  return (
    <section className="competitive-results">
      {Boolean(data?.competitions.length) && (
        <p>Última actualización · {updated}</p>
      )}
      {error && <p role="status">{error}</p>}
      {data?.competitions
        .filter((c) => !competition || c.id === competition)
        .map((c) => (
          <article key={c.id}>
            <h2>Resultados · Competencia {c.id}</h2>
            {c.champion && (
              <p>
                Campeón · Pareja {c.champion}. Subcampeón · Pareja {c.runner_up}
                .
              </p>
            )}
            {c.groups.map((g) => (
              <section key={g.number}>
                <h3>Grupo {g.number}</h3>
                <div className="sport-scroll">
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Pos.",
                          "Pareja",
                          "PJ",
                          "PG",
                          "PP",
                          "Dif. sets",
                          "Dif. games",
                          "Clasificación",
                        ].map((label) => (
                          <th key={label}>{label}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {g.table.map((row) => (
                        <tr key={row.entry}>
                          {[
                            row.position ?? "—",
                            row.entry,
                            row.played,
                            row.won,
                            row.lost,
                            row.set_diff,
                            row.game_diff,
                            row.qualified == null
                              ? "Pendiente"
                              : row.qualified
                                ? "Clasificada"
                                : "Eliminada",
                          ].map((value, i) => (
                            <td key={i}>{value}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            ))}
            {c.matches.some((m) => m.round) && (
              <section>
                <h3>Cuadro eliminatorio</h3>
                <div
                  className="sport-bracket"
                  tabIndex={0}
                  aria-label="Rondas del cuadro"
                >
                  {Array.from(
                    new Set(
                      c.matches.flatMap((m) => (m.round ? [m.round] : [])),
                    ),
                  ).map((r) => {
                    const remaining =
                      Math.max(...c.matches.map((m) => m.round ?? 0)) - r;
                    return (
                      <section key={r}>
                        <h4>
                          {[
                            "Final",
                            "Semifinales",
                            "Cuartos de final",
                            "Octavos de final",
                          ][remaining] ?? "Ronda " + r}
                        </h4>
                        {c.matches
                          .filter((m) => m.round === r)
                          .map((m) => (
                            <details key={m.number}>
                              <summary>Partido {m.number}</summary>
                              <p>
                                {m.left
                                  ? "Pareja " + m.left
                                  : "Ganador de " + m.left_source}{" "}
                                vs.{" "}
                                {m.right
                                  ? "Pareja " + m.right
                                  : "Ganador de " + m.right_source}
                              </p>
                              <p>
                                {labels[m.state]} ·{" "}
                                {m.sets.map((s) => s.join("–")).join(", ")}
                              </p>
                            </details>
                          ))}
                      </section>
                    );
                  })}
                </div>
              </section>
            )}
            <h3>Partidos</h3>
            <label>
              Filtrar por estado
              <select
                value={stateFilter}
                onChange={(e) => filter(e.target.value)}
              >
                <option value="">Todos</option>
                {Object.entries(labels).map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </label>
            {c.matches.some((m) => m.round) && (
              <label>
                Ronda
                <select
                  value={round}
                  onChange={(e) => selectRound(+e.target.value)}
                >
                  <option value={0}>Todas</option>
                  {Array.from(
                    new Set(
                      c.matches.flatMap((m) => (m.round ? [m.round] : [])),
                    ),
                  ).map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <ul>
              {c.matches
                .filter(
                  (m) =>
                    (!stateFilter || m.state === stateFilter) &&
                    (!round || m.round === round),
                )
                .map((m) => (
                  <li key={m.number}>
                    {m.group ? "Grupo " + m.group : "Ronda " + m.round} ·{" "}
                    {m.names?.[0]?.join(" / ") ||
                      m.left ||
                      (m.left_source
                        ? "Ganador del partido " + m.left_source
                        : "Por definir")}{" "}
                    vs.{" "}
                    {m.names?.[1]?.join(" / ") ||
                      m.right ||
                      (m.right_source
                        ? "Ganador del partido " + m.right_source
                        : "Por definir")}{" "}
                    · {labels[m.state]}{" "}
                    {m.sets.map((s) => s.join("–")).join(", ")}
                    {m.unfinished &&
                      " · Set interrumpido " + m.unfinished.join("–")}
                    {m.award &&
                      (m.award === "sets_only"
                        ? " · Dos sets sin games"
                        : " · 6–0, 6–0")}
                    {m.winner && " · Ganó la pareja " + m.winner}
                  </li>
                ))}
            </ul>
          </article>
        ))}
    </section>
  );
}
