import { useState, type FormEvent } from "react";
import { post } from "../services/tournaments";

export function GroupReservations({
  base,
  groups,
  qualifying,
  refresh,
}: {
  base: string;
  groups: { number: number; entries: number[] }[];
  qualifying: number;
  refresh: () => Promise<void>;
}) {
  const [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const origins = groups.flatMap((g) =>
    Array.from({ length: Math.min(qualifying, g.entries.length) }, (_, i) => [
      g.number,
      i + 1,
    ]),
  );
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    try {
      await post(base + "/group-slots", {
        positions: form
          .getAll("origin")
          .map((v) => (v === "bye" ? null : String(v).split("/").map(Number))),
      });
      setMessage("Cruces reservados.");
      await refresh();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details>
      <summary>Reservar cruces por posición de grupo</summary>
      <form onSubmit={submit}>
        {Array.from(
          { length: 2 ** Math.ceil(Math.log2(origins.length)) },
          (_, i) => (
            <label key={i}>
              Cruce {Math.floor(i / 2) + 1} · lado {(i % 2) + 1}
              <select required name="origin" defaultValue="">
                <option disabled value="">
                  Seleccioná un origen
                </option>
                <option value="bye">Pase libre</option>
                {origins.map(([g, p]) => (
                  <option key={g + "/" + p} value={g + "/" + p}>
                    Grupo {g} · puesto {p}
                  </option>
                ))}
              </select>
            </label>
          ),
        )}
        <button disabled={busy}>Confirmar orden de los cruces</button>
      </form>
      <p role="status">{message}</p>
    </details>
  );
}
