import { useEffect, useState } from "react";
import { apiRequest } from "../services/accounts";

interface Block {
  index: number;
  status: string;
}
interface Preferences {
  locked: boolean;
  windows: {
    club: number;
    club_name: string;
    court_name: string;
    start: string;
    end: string;
  }[];
  requests: { id: number; blocks: Block[]; clubs: number[] }[];
  timezone: string;
  blocks: Block[];
  clubs: number[];
}
export function Availability({
  path,
  csrf,
  organizer,
}: {
  path: string;
  csrf: string;
  organizer: boolean;
}) {
  const [value, setValue] = useState<Preferences>();
  const [message, setMessage] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Preferences>(path, { signal: controller.signal })
      .then(setValue)
      .catch((e) => {
        if (!controller.signal.aborted) setMessage(e.message);
      });
    return () => controller.abort();
  }, [path]);
  if (!value) return <p role="status">{message || "Cargando bloques…"}</p>;
  const clubs = new Map(value.windows.map((w) => [w.club, w.club_name]));
  return (
    <fieldset>
      <legend>Disponibilidad y sedes preferidas</legend>
      {value.windows.map((w, i) => (
        <label key={i}>
          {w.club_name} · {w.court_name} ·{" "}
          {new Date(w.start).toLocaleString("es-AR", {
            timeZone: value.timezone,
          })}{" "}
          –{" "}
          {new Date(w.end).toLocaleTimeString("es-AR", {
            timeZone: value.timezone,
          })}
          <select
            value={value.blocks.find((b) => b.index === i)?.status || ""}
            onChange={(e) => {
              const blocks = value.blocks.filter((b) => b.index !== i);
              if (e.target.value)
                blocks.push({ index: i, status: e.target.value });
              setValue({ ...value, blocks });
            }}
          >
            <option value="">Sin indicar</option>
            <option value="available">Disponible</option>
            <option value="preferred">Preferido</option>
            <option value="impossible">Imposible</option>
          </select>
        </label>
      ))}
      {[...clubs].map(([id, name]) => (
        <label key={id}>
          <input
            type="checkbox"
            checked={value.clubs.includes(id)}
            onChange={(e) =>
              setValue({
                ...value,
                clubs: e.target.checked
                  ? [...value.clubs, id]
                  : value.clubs.filter((c) => c !== id),
              })
            }
          />
          {name}
        </label>
      ))}
      <button
        disabled={value.locked && !organizer}
        onClick={() =>
          apiRequest(path, {
            method: "POST",
            csrf,
            body: { blocks: value.blocks, clubs: value.clubs },
          })
            .then(() => setMessage("Disponibilidad guardada."))
            .catch((e) => setMessage(e.message))
        }
      >
        Guardar disponibilidad
      </button>
      {!organizer && (
        <button
          onClick={() =>
            apiRequest(path, {
              method: "POST",
              csrf,
              body: {
                blocks: value.blocks,
                clubs: value.clubs,
                request_change: true,
              },
            })
              .then(() => setMessage("Solicitud enviada al organizador."))
              .catch((e) => setMessage(e.message))
          }
        >
          Solicitar cambio al organizador
        </button>
      )}
      {organizer &&
        value.requests.map((r) => (
          <div key={r.id}>
            <p>
              Solicitud #{r.id} ·{" "}
              {r.blocks
                .map(
                  (b) =>
                    (value.windows[b.index]?.court_name || "") + " " + b.status,
                )
                .join(", ")}{" "}
              · {r.clubs.map((c) => clubs.get(c)).join(", ")}
            </p>
            {["approve", "reject"].map((d) => (
              <button
                key={d}
                onClick={() =>
                  apiRequest(path, {
                    method: "POST",
                    csrf,
                    body: { request_id: r.id, decision: d },
                  })
                    .then(() => apiRequest<Preferences>(path))
                    .then(setValue)
                    .catch((e) => setMessage(e.message))
                }
              >
                {d === "approve" ? "Aceptar cambio" : "Rechazar cambio"}
              </button>
            ))}
          </div>
        ))}
      <p role="status">{message}</p>
    </fieldset>
  );
}
