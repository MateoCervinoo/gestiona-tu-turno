import { useEffect, useState, type FormEvent } from "react";
import {
  accountRequest,
  apiRequest,
  type RoleContext,
} from "../services/accounts";

interface RecordItem {
  id: number;
  kind: string;
  text: string;
  reason: string;
  tag: string;
  category__label: string | null;
  previous_id: number | null;
  created_at: string;
}
interface Records {
  declared: number | null;
  records: RecordItem[];
}
export function SportingRecords({
  path,
  csrf,
  role,
}: {
  path: string;
  csrf: string;
  role: RoleContext["role"];
}) {
  const [data, setData] = useState<Records>();
  const [categories, setCategories] = useState<
    { id: number; label: string; kind: string }[]
  >([]);
  const [message, setMessage] = useState("");
  const [kind, setKind] = useState("note");
  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    Promise.all([
      apiRequest<Records>(path, options),
      accountRequest<typeof categories>("options", options),
    ])
      .then(([result, values]) => {
        setData(result);
        setCategories(values.filter((v) => v.kind === "category"));
      })
      .catch((e) => {
        if (!controller.signal.aborted) setMessage(e.message);
      });
    return () => controller.abort();
  }, [path]);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    if (!body.previous) delete body.previous;
    try {
      await apiRequest(path, { method: "POST", csrf, body: { ...body, kind } });
      setData(await apiRequest<Records>(path));
      setMessage("Registro privado guardado.");
      form.reset();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Error al guardar.");
    }
  }
  return (
    <section>
      <h3>Ficha deportiva privada</h3>
      <p role="status">{message}</p>
      {data && (
        <>
          <p>
            Categoría declarada ·{" "}
            {categories.find((c) => c.id === data.declared)?.label ||
              "Sin declarar"}
          </p>
          <ul>
            {data.records.map((r) => (
              <li key={r.id}>
                #{r.id} · {r.category__label || r.tag || "Observación"} ·{" "}
                {r.text} · {r.reason}
                {r.previous_id && <> · Revisa #{r.previous_id}</>}
              </li>
            ))}
          </ul>
          <form onSubmit={save}>
            <label>
              Tipo de registro
              <select value={kind} onChange={(e) => setKind(e.target.value)}>
                <option value="note">Observación privada</option>
                {role !== "organizer" && (
                  <option value="category">Categoría validada</option>
                )}
              </select>
            </label>
            {kind === "category" ? (
              <label>
                Categoría
                <select name="category" required>
                  {categories.map((c) => (
                    <option value={c.id} key={c.id}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <>
                <label>
                  Etiqueta
                  <input name="tag" maxLength={80} />
                </label>
                <label>
                  Corregir observación
                  <select name="previous">
                    <option value="">Nueva observación</option>
                    {data.records
                      .filter(
                        (r) =>
                          r.kind === "note" &&
                          !data.records.some(
                            (other) => other.previous_id === r.id,
                          ),
                      )
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          #{r.id} · {r.text}
                        </option>
                      ))}
                  </select>
                </label>
              </>
            )}
            <label>
              Detalle
              <textarea name="text" required />
            </label>
            <label>
              Motivo
              <textarea name="reason" required />
            </label>
            <button>Guardar registro privado</button>
          </form>
        </>
      )}
    </section>
  );
}
