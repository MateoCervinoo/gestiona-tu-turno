import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";
interface Game {
  sets: number[][];
  match: number;
  number: number;
  category: string;
  division: string;
  club_name: string;
  court_name: string;
  start: string;
  timezone: string;
  map_url: string;
  state: string;
  tournament: string;
  group: number | null;
  round: number | null;
  pairs?: string[][];
  version: number;
}
const stateNames: Record<string, string> = {
  READY: "Preparado",
  WAITING_PARTICIPANTS: "Participantes por definir",
  IN_PROGRESS: "En juego",
  SUSPENDED: "Suspendido",
  FINISHED: "Finalizado",
  CANCELLED: "Cancelado",
  RETIRED: "Abandono",
  WALKOVER: "Incomparecencia",
};
export function PublishedSchedule({ tournament }: { tournament?: number }) {
  const [rows, setRows] = useState<Game[]>([]),
    [message, setMessage] = useState("Consultando horarios…");
  const [day, setDay] = useState(""),
    [venue, setVenue] = useState(""),
    [comp, setComp] = useState("");
  useEffect(() => {
    const c = new AbortController();
    apiRequest<Game[]>(
      tournament ? `tournaments/${tournament}/schedule` : "players/me/schedule",
      { signal: c.signal },
    )
      .then((data) => {
        setRows(data);
        setMessage(data.length ? "" : "Todavía no hay horarios publicados.");
      })
      .catch((e) => {
        if (!c.signal.aborted) setMessage(e.message);
      });
    return () => c.abort();
  }, [tournament]);
  const date = (g: Game) =>
    new Date(g.start).toLocaleDateString("sv-SE", { timeZone: g.timezone });
  const competition = (g: Game) => g.division + " · " + g.category;
  const visible = rows.filter(
    (g) =>
      (!day || date(g) === day) &&
      (!venue || g.club_name === venue) &&
      (!comp || competition(g) === comp),
  );
  return (
    <section>
      <h2>{tournament ? "Cronograma publicado" : "Mi cronograma"}</h2>
      {!tournament && (
        <p>
          <a href="/inscripciones">Consultar mi disponibilidad y avisos</a>
        </p>
      )}
      <p role="status">{message}</p>
      {rows.length > 0 && (
        <>
          <label>
            Fecha del partido
            <input
              type="date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
            />
          </label>
          <label>
            Sede
            <select value={venue} onChange={(e) => setVenue(e.target.value)}>
              <option value="">Todas</option>
              {[...new Set(rows.map((g) => g.club_name))].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Competencia
            <select value={comp} onChange={(e) => setComp(e.target.value)}>
              <option value="">Todas</option>
              {[...new Set(rows.map(competition))].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <ul>
            {visible.map((g) => (
              <li key={g.match}>
                <strong>
                  {new Date(g.start).toLocaleString("es-AR", {
                    timeZone: g.timezone,
                  })}
                </strong>{" "}
                · {g.tournament} · {competition(g)} ·{" "}
                {g.group ? "Grupo " + g.group : "Ronda " + g.round} · Partido{" "}
                {g.number} · {stateNames[g.state] || g.state}
                {g.sets?.length
                  ? " · " + g.sets.map((s) => s.join("–")).join(", ")
                  : ""}
                <p>
                  <a href={g.map_url}>{g.club_name}</a> · {g.court_name}
                </p>
                {g.pairs && (
                  <p>
                    {g.pairs
                      .map((p) => p.join(" / ") || "Por definir")
                      .join(" contra ")}
                  </p>
                )}
                Versión {g.version}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
