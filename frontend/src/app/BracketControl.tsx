import { useState, type FormEvent } from "react";
import { post } from "../services/tournaments";

type Diagram = {
  origins: Record<string, { group: number; position: number }>;
  seeded: number[];
  positions: (number | null)[];
  rounds: {
    identifier: number;
    left: { origin: string; identifier: number };
    right: { origin: string; identifier: number };
  }[][];
};
type Props = {
  base: string;
  version: number;
  formats: { id: number; label: string }[];
  pairs: { id: number; members: string[] }[];
  refresh: () => Promise<void>;
};
export function BracketControl({
  base,
  version,
  formats,
  pairs,
  refresh,
}: Props) {
  const [diagram, setDiagram] = useState<Diagram>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [positions, setPositions] = useState<(number | null)[]>([]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const publish =
      ((event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement)
        ?.value === "publish";
    setBusy(true);
    setError("");
    try {
      const result = await post<Diagram>(base + "/bracket", {
        ...Object.fromEntries(values),
        seed: Number(values.get("seed")),
        key: crypto.randomUUID(),
        expected_version: version,
        publish,
        seeded: values.getAll("seeded").map(Number),
        bye_entries: values.getAll("bye_entries").map(Number),
        ...(publish ? { positions } : {}),
      });
      setDiagram(result);
      setPositions(result.positions);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const names = new Map(pairs.map((p) => [p.id, p.members.join(" / ")]));
  return (
    <section>
      <h2>Cuadro eliminatorio</h2>
      <form onSubmit={submit}>
        <fieldset disabled={busy} onChange={() => setDiagram(undefined)}>
          <legend>Configurar sorteo</legend>
          <details>
            <summary>Cabezas de serie de la llave</summary>
            {pairs.map((p) => (
              <label key={p.id}>
                <input type="checkbox" name="seeded" value={p.id} />
                {names.get(p.id)}
              </label>
            ))}
          </details>
          <label>
            Mínimo de parejas
            <input name="minimum" type="number" min="1" required />
          </label>
          <label>
            Semilla del cuadro
            <input name="seed" type="number" min="0" required />
          </label>
          <label>
            Formato de la eliminatoria
            <select name="format_revision">
              {formats.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.label}
                </option>
              ))}
            </select>
          </label>
          <fieldset>
            <legend>Pases libres</legend>
            {pairs.map((p) => (
              <label key={p.id}>
                <input type="checkbox" name="bye_entries" value={p.id} />
                {names.get(p.id)}
              </label>
            ))}
          </fieldset>
          <button value="preview">Sortear cuadro</button>
        </fieldset>
        {diagram && (
          <fieldset disabled={busy}>
            <legend>Editar cruces de primera ronda</legend>
            {positions.map((value, i) => (
              <label key={i}>
                Cruce {Math.floor(i / 2) + 1}, lado {(i % 2) + 1}
                <select
                  value={value ?? ""}
                  onChange={(e) => {
                    const next = [...positions],
                      selected = e.target.value ? +e.target.value : null;
                    const other = positions.indexOf(selected);
                    if (other >= 0) next[other] = value;
                    next[i] = selected;
                    setPositions(next);
                  }}
                >
                  <option value="">Pase libre</option>
                  {diagram.positions
                    .filter((x) => x !== null)
                    .map((id) => (
                      <option key={id} value={id}>
                        {names.get(id) ?? id}
                        {diagram.origins?.[id]
                          ? " · " +
                            diagram.origins[id].position +
                            "º G" +
                            diagram.origins[id].group
                          : ""}
                        {diagram.seeded?.includes(id)
                          ? " · Cabeza de serie"
                          : ""}
                      </option>
                    ))}
                </select>
              </label>
            ))}
            <button value="publish">Publicar cuadro editado</button>
          </fieldset>
        )}
      </form>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
