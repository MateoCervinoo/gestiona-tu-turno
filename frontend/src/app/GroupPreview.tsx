import { GroupReservations } from "./GroupReservations";
import { useEffect, useState, type FormEvent } from "react";
import { accountRequest, apiRequest, type Session } from "../services/accounts";
import type { Named, Tournament } from "../services/tournaments";

import { BracketControl } from "./BracketControl";
import { MatchControl, type MatchRow } from "./MatchControl";
import { SportActions } from "./SportActions";
import { LiveResults } from "./LiveResults";
type Roster = {
  structure:
    | (Preview & {
        preferred: number;
        minimum: number;
        qualifying: number;
        format_revision: number;
        knockout_format: number;
        seeded: number[];
      })
    | null;
  matches: MatchRow[];
  courts: { court_id: number; court__name: string }[];
  formats: { id: number; label: string }[];
  version: number;
  published: boolean;
  pairs: { id: number; members: string[]; member_ids: number[] }[];
  inconsistent_entries: number[];
};
type Preview = {
  seed: number;
  groups: { number: number; entries: number[]; matches: number[][] }[];
};

function DrawForm({
  competition,
  tournament,
}: {
  competition: number;
  tournament: number;
}) {
  const endpoint = `org/competitions/${competition}/group-preview`;
  const [roster, setRoster] = useState<Roster>();
  const [preview, setPreview] = useState<Preview>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Roster>(endpoint, { signal: controller.signal })
      .then((r) => {
        setRoster(r);
        if (r.structure?.groups) setPreview(r.structure);
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message);
      });
    return () => controller.abort();
  }, [endpoint]);
  async function draw(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const action = (
      (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement
    )?.value;
    setBusy(true);
    setError("");
    setPreview(undefined);
    try {
      const session = await accountRequest<Session>("session");
      const body = {
        ...Object.fromEntries(values),
        seeded: values.getAll("seeded").map(Number),
      };
      if (action === "save" || action === "publish") {
        const saved = await apiRequest<{ version: number; published: boolean }>(
          endpoint.replace("group-preview", "groups"),
          {
            method: "POST",
            csrf: session.csrf,
            body: {
              ...body,
              groups: preview?.groups.map((g) => g.entries),
              key: crypto.randomUUID(),
              expected_version: roster?.version,
              publish: action === "publish",
            },
          },
        );
        setRoster(await apiRequest<Roster>(endpoint));
        setNotice(
          saved.published ? "Grupos publicados." : "Borrador guardado.",
        );
        return;
      }
      setNotice("");
      setPreview(
        await apiRequest<Preview>(endpoint, {
          method: "POST",
          csrf: session.csrf,
          body: {
            ...Object.fromEntries(values),
            seeded: values.getAll("seeded").map(Number),
          },
        }),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const names = new Map(
    roster?.pairs.map((pair) => [pair.id, pair.members.join(" / ")]),
  );
  return (
    <section>
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {roster?.published && roster.structure?.groups && !roster.matches.some(m=>m.round) && <GroupReservations base={endpoint.replace("/group-preview","")} groups={roster.structure.groups} qualifying={roster.structure.qualifying} refresh={async()=>setRoster(await apiRequest<Roster>(endpoint))}/>}
      {roster && (
        <form onSubmit={draw} onChange={() => setPreview(undefined)}>
          <h2>Parejas habilitadas ({roster.pairs.length})</h2>
          {roster.inconsistent_entries.length > 0 && (
            <p role="alert">
              Revisá las inscripciones {roster.inconsistent_entries.join(", ")}.
            </p>
          )}
          <fieldset disabled={busy || roster.published}>
            <legend>Cabezas de serie</legend>
            {roster.pairs.map((pair) => (
              <label key={pair.id}>
                <input
                  type="checkbox"
                  name="seeded"
                  defaultChecked={roster.structure?.seeded?.includes(pair.id)}
                  value={pair.id}
                />
                {names.get(pair.id)}
              </label>
            ))}
          </fieldset>
          <fieldset disabled={busy || roster.published}>
            <legend>Configuración de grupos</legend>
            <label>
              Mínimo de parejas
              <input
                name="minimum"
                defaultValue={roster.structure?.minimum}
                type="number"
                min="1"
                required
              />
            </label>
            <label>
              Tamaño preferido
              <select
                name="preferred"
                defaultValue={roster.structure?.preferred}
              >
                <option>3</option>
                <option>4</option>
              </select>
            </label>
            <label>
              Clasificados por grupo
              <input
                name="qualifying"
                defaultValue={roster.structure?.qualifying}
                type="number"
                min="1"
                required
              />
            </label>
            <label>
              Semilla del sorteo
              <input
                name="seed"
                defaultValue={roster.structure?.seed}
                type="number"
                min="0"
                max="2147483647"
                required
              />
            </label>
            <label>
              Formato de partido
              <select
                name="format_revision"
                defaultValue={roster.structure?.format_revision}
                required
              >
                {roster.formats.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Formato de la fase eliminatoria
              <select
                name="knockout_format"
                defaultValue={roster.structure?.knockout_format}
                required
              >
                {roster.formats.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.label}
                  </option>
                ))}
              </select>
            </label>
            <button value="preview">Generar vista previa</button>
            {preview && (
              <>
                <button value="save">Guardar borrador</button>
                <button value="publish">Publicar grupos</button>
              </>
            )}
          </fieldset>
        </form>
      )}
      {roster && (
        <BracketControl
          base={endpoint.replace("/group-preview", "")}
          version={roster.version}
          formats={roster.formats}
          pairs={roster.pairs}
          refresh={async () => {
            setRoster(await apiRequest<Roster>(endpoint));
          }}
        />
      )}
      {roster && (
        <SportActions
          base={endpoint.replace("/group-preview", "")}
          pairs={roster.pairs}
          refresh={async () => {
            setRoster(await apiRequest<Roster>(endpoint));
          }}
        />
      )}
      {roster?.published && (
        <LiveResults tournament={tournament} competition={competition} />
      )}
      {roster?.matches.map((row) => (
        <MatchControl
          key={row.number + "-" + row.version}
          row={row}
          base={endpoint.replace("/group-preview", "")}
          names={names}
          courts={roster.courts}
          refresh={async () => {
            setRoster(await apiRequest<Roster>(endpoint));
          }}
        />
      ))}
      {preview?.groups.map((group) => (
        <section key={group.number}>
          <h3>Grupo {group.number}</h3>
          {!roster?.published &&
            group.entries.map((entry, i) => (
              <label key={i}>
                Pareja {i + 1}
                <select
                  value={entry}
                  onChange={(e) => {
                    const next = Number(e.target.value);
                    setPreview(
                      (old) =>
                        old && {
                          ...old,
                          groups: old.groups.map((g) => {
                            const swap = (n: number) =>
                              n === entry ? next : n === next ? entry : n;
                            return {
                              ...g,
                              entries: g.entries.map(swap),
                              matches: g.matches.map((pair) => pair.map(swap)),
                            };
                          }),
                        },
                    );
                  }}
                >
                  {roster?.pairs.map((p) => (
                    <option key={p.id} value={p.id}>
                      {names.get(p.id)}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          <ul>
            {group.matches.map(([a, b]) => (
              <li key={a + "-" + b}>
                {names.get(a)} vs. {names.get(b)}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </section>
  );
}

function TournamentGroups({ id }: { id: number }) {
  const [detail, setDetail] = useState<Tournament>();
  const [competition, select] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Tournament>(`org/tournaments/${id}`, {
      signal: controller.signal,
    })
      .then(setDetail)
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message);
      });
    return () => controller.abort();
  }, [id]);
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <label>
        Competencia
        <select value={competition} onChange={(e) => select(+e.target.value)}>
          <option value={0}>Elegí una competencia</option>
          {detail?.competitions.map((c) => (
            <option key={c.id} value={c.id}>
              {c.division.label} · {c.category.label}
            </option>
          ))}
        </select>
      </label>
      {competition > 0 && (
        <DrawForm key={competition} competition={competition} tournament={id} />
      )}
    </>
  );
}

export function GroupPreview() {
  const [tournaments, setTournaments] = useState<Named[]>([]);
  const [id, select] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Named[]>("org/tournaments", { signal: controller.signal })
      .then(setTournaments)
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message);
      });
    return () => controller.abort();
  }, []);
  return (
    <main>
      <h1>Preparación competitiva</h1>
      {error && <p role="alert">{error}</p>}
      <label>
        Torneo
        <select value={id} onChange={(e) => select(+e.target.value)}>
          <option value={0}>Elegí un torneo</option>
          {tournaments.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </label>
      {id > 0 && <TournamentGroups key={id} id={id} />}
    </main>
  );
}
