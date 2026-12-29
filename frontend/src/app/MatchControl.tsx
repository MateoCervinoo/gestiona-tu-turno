import { useState, type FormEvent } from "react";
import { post } from "../services/tournaments";

export type MatchRow = {
  round?: number | null;
  number: number;
  state: string;
  version: number;
  left_id: number | null;
  right_id: number | null;
};
type Court = { court_id: number; court__name: string };
const commands: Record<string, [string, string][]> = {
  READY: [
    ["start", "Iniciar"],
    ["walkover", "Registrar incomparecencia"],
    ["cancel", "Cancelar"],
  ],
  IN_PROGRESS: [
    ["sets", "Guardar sets completos"],
    ["finish", "Finalizar"],
    ["suspend", "Suspender"],
    ["retire", "Registrar abandono"],
  ],
  SUSPENDED: [
    ["resume", "Reanudar"],
    ["restart", "Reiniciar"],
    ["cancel", "Cancelar"],
  ],
  FINISHED: [["correct", "Corregir resultado"]],
};
export function MatchControl({
  row,
  base,
  courts,
  names,
  refresh,
}: {
  row: MatchRow;
  base: string;
  courts: Court[];
  names: Map<number, string>;
  refresh: () => Promise<void>;
}) {
  const options = commands[row.state] ?? [];
  const [action, choose] = useState(options[0]?.[0] ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const values = new FormData(event.currentTarget);
      const body: Record<string, unknown> = {
        action,
        expected_version: row.version,
        key: crypto.randomUUID(),
      };
      for (const [key, value] of values) if (value) body[key] = value;
      if (values.get("sets"))
        body.sets = String(values.get("sets"))
          .split(",")
          .map((s) => s.trim().split("-").map(Number));
      if (values.get("tiebreaks"))
        body.tiebreaks = Object.fromEntries(
          String(values.get("tiebreaks"))
            .split(",")
            .map((item) => {
              const [set, score] = item.trim().split(" ");
              return [set, score.split("-").map(Number)];
            }),
        );
      if (values.get("unfinished"))
        body.unfinished = String(values.get("unfinished"))
          .split("-")
          .map(Number);
      await post(base + "/matches/" + row.number, body);
      window.dispatchEvent(new Event("competitive-result"));
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details>
      <summary>
        Partido {row.number} · {names.get(row.left_id ?? 0) ?? "Por definir"}{" "}
        vs. {names.get(row.right_id ?? 0) ?? "Por definir"}
      </summary>
      {options.length > 0 && (
        <form onSubmit={submit}>
          <fieldset disabled={busy}>
            <legend>Registrar cambio</legend>
            <label>
              Acción
              <select value={action} onChange={(e) => choose(e.target.value)}>
                {options.map(([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            {action === "start" && (
              <label>
                Cancha
                <select name="court" required>
                  {courts.map((c) => (
                    <option key={c.court_id} value={c.court_id}>
                      {c.court__name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {["sets", "finish", "retire", "correct"].includes(action) && (
              <label>
                Sets completos en orden (ej. 6-4, 3-6, 10-8)
                <input name="sets" pattern="[0-9]+-[0-9]+(, *[0-9]+-[0-9]+)*" />
              </label>
            )}
            {["sets", "finish", "correct", "retire"].includes(action) && (
              <label>
                Puntos de tie-break opcionales (número de set y puntos, ej. 1
                8-6)
                <input
                  name="tiebreaks"
                  pattern="[1-3] [0-9]+-[0-9]+(, *[1-3] [0-9]+-[0-9]+)*"
                />
              </label>
            )}
            {["retire", "walkover"].includes(action) && (
              <label>
                Pareja lesionada o ausente
                <select name="side">
                  <option value="0">{names.get(row.left_id ?? 0)}</option>
                  <option value="1">{names.get(row.right_id ?? 0)}</option>
                </select>
              </label>
            )}
            {action === "retire" && (
              <label>
                Set interrumpido (ej. 1-2)
                <input name="unfinished" pattern="[0-9]+-[0-9]+" />
              </label>
            )}
            {action === "walkover" && (
              <label>
                Adjudicación
                <select name="award" required>
                  <option value="">Elegí una resolución</option>
                  <option value="sets_only">Dos sets sin games</option>
                  <option value="six_zero">Dos sets por 6–0</option>
                </select>
              </label>
            )}
            {[
              "retire",
              "walkover",
              "suspend",
              "restart",
              "cancel",
              "correct",
            ].includes(action) && (
              <label>
                Motivo
                <input name="reason" required maxLength={500} />
              </label>
            )}
            <button>Confirmar cambio</button>
          </fieldset>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
