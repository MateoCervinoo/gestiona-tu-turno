import { PublishedSchedule } from "./PublishedSchedule";
import { LiveResults } from "./LiveResults";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../services/accounts";
import { states, type Label, type Tournament } from "../services/tournaments";

export function TournamentDetail({ item: t }: { item: Tournament }) {
  const money = new Intl.NumberFormat("es-AR", {
    style: "currency",
    currency: t.currency,
    currencyDisplay: "code",
  });
  const digits = money.resolvedOptions().maximumFractionDigits ?? 2;
  return (
    <article>
      <h2>{t.name}</h2>
      <p>
        {t.organization.name} · {states[t.state]}
      </p>
      <p>
        {t.dates.join(" · ")} ({t.timezone})
      </p>
      <h3>Competencias</h3>
      <ul>
        {t.competitions.map((c) => (
          <li key={c.id}>
            {c.division.label} · {c.category.label} · {c.capacity} parejas ·{" "}
            {c.effective_price === 0
              ? "Gratuita (ARS 0)"
              : money.format(c.effective_price / 10 ** digits)}{" "}
            por {t.unit === "pair" ? "pareja" : "persona"} · {c.format.label}
            {c.division.parameters.composition && (
              <> · Composición {c.division.parameters.composition}</>
            )}
            {c.division.parameters.minimum_age != null && (
              <> · Desde {c.division.parameters.minimum_age} años</>
            )}
            {c.division.parameters.maximum_age != null && (
              <> · Hasta {c.division.parameters.maximum_age} años</>
            )}
          {t.state === "REGISTRATION_OPEN" && <a href={`/inscripciones?torneo=${t.id}&competencia=${c.id}`}> Inscribirse</a>}
          </li>
        ))}
      </ul>
      <h3>Sedes y horarios</h3>
      <ul>
        {t.windows.map((w) => (
          <li key={w.court + w.start}>
            {w.map_url ? <a href={w.map_url}>{w.club_name}</a> : w.club_name},{" "}
            {w.court_name} ·{" "}
            {new Date(w.start).toLocaleString("es-AR", {
              timeZone: t.timezone,
            })}{" "}
            –{" "}
            {new Date(w.end).toLocaleString("es-AR", { timeZone: t.timezone })}
          </li>
        ))}
      </ul>
      <h3>Política de cancelación</h3>
      <p>{t.policy}</p>
    </article>
  );
}
type Filters = Record<"club" | "category" | "division", Label[]>;
export function Explorer() {
  const { id } = useParams();
  const [query, setQuery] = useState(""),
    [page, setPage] = useState(1),
    [calendar, setCalendar] = useState(false);
  const [items, setItems] = useState<Tournament[]>([]),
    [count, setCount] = useState(0),
    [status, setStatus] = useState("Cargando…");
  const [options, setOptions] = useState<Filters>({
    club: [],
    category: [],
    division: [],
  });
  useEffect(() => {
    const ctrl = new AbortController();
    setStatus("Cargando…");
    const request = id
      ? apiRequest<Tournament>("tournaments/" + id, {
          signal: ctrl.signal,
        }).then((t) => ({ count: 1, results: [t], filters: null }))
      : apiRequest<{ count: number; results: Tournament[]; filters: Filters }>(
          `tournaments?page=${page}&${query}`,
          { signal: ctrl.signal },
        );
    request
      .then((data) => {
        if (ctrl.signal.aborted) return;
        setItems(data.results);
        setCount(data.count);
        setStatus("");
        if (data.filters) setOptions(data.filters);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) setStatus(String(e.message));
      });
    return () => ctrl.abort();
  }, [id, page, query]);
  return (
    <main>
      <Link to="/">Inicio</Link>
      <h1>{id ? "Detalle del torneo" : "Explorar torneos"}</h1>
      {!id && (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const params = new URLSearchParams();
              new FormData(e.currentTarget).forEach((v, k) => {
                if (v) params.set(k, String(v));
              });
              setPage(1);
              setQuery(params.toString());
            }}
          >
            <label>
              Fecha
              <input type="date" name="date" />
            </label>
            {(["club", "division", "category"] as const).map((k, i) => (
              <label key={k}>
                {["Sede", "División", "Categoría"][i]}
                <select name={k}>
                  <option value="">Todas</option>
                  {options[k].map(({ id: n, label: s }) => (
                    <option key={n} value={n}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <button>Buscar</button>
          </form>
          <button onClick={() => setCalendar(!calendar)}>
            {calendar ? "Ver lista" : "Ver calendario"}
          </button>
        </>
      )}
      {status ? (
        <p role="status">{status}</p>
      ) : id && items[0] ? (
        <><TournamentDetail item={items[0]} /><PublishedSchedule tournament={items[0].id} /><LiveResults key={items[0].id} tournament={items[0].id} /></>
      ) : (
        <>
          {items.length === 0 && (
            <p>No hay torneos publicados para esta búsqueda.</p>
          )}
          {calendar
            ? [...new Set(items.flatMap((t) => t.dates))].sort().map((d) => (
                <div key={d}>
                  <h2>{d}</h2>
                  {items
                    .filter((t) => t.dates.includes(d))
                    .map((t) => (
                      <p key={t.id}>
                        <Link to={"/torneos/" + t.id}>{t.name}</Link>
                      </p>
                    ))}
                </div>
              ))
            : items.map((t) => (
                <article key={t.id}>
                  <h2>
                    <Link to={"/torneos/" + t.id}>{t.name}</Link>
                  </h2>
                  {t.organization.name} · {states[t.state]} ·{" "}
                  {t.dates.join(", ")}
                </article>
              ))}
          {page > 1 && (
            <button onClick={() => setPage(page - 1)}>Anterior</button>
          )}
          {count > page * 20 && (
            <button onClick={() => setPage(page + 1)}>Siguiente</button>
          )}
        </>
      )}
    </main>
  );
}
