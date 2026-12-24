import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { accountRequest, apiRequest, type Session } from "../services/accounts";
import type { Option } from "./IdentityForm";

interface Organization {
  can_edit: boolean;
  id: number;
  name: string;
  description: string;
  contact_email: string;
  phone: string;
  logo_url: string;
}
interface Grant {
  id: number;
  user_id: number;
  kind: string;
  organization_id: number | null;
  tournament_id: number | null;
}
interface Person {
  id: number;
  email: string;
  player__id: number | null;
}
const kinds: Record<string, string> = {
  admin: "Administrador",
  organizer: "Organizador",
  fiscal: "Fiscal",
  membership: "Membresía",
  assignment: "Asignación fiscal",
};
type Values = Record<string, string>;

function Action({
  title,
  children,
  run,
}: {
  title: string;
  children: ReactNode;
  run: (values: Values) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    try {
      await run(
        Object.fromEntries(new FormData(event.currentTarget)) as Values,
      );
      setStatus("Solicitud completada.");
    } catch (err) {
      setStatus(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit}>
      {children}
      <button disabled={busy}>{title}</button>
      <span role="status">{status}</span>
    </form>
  );
}

function OrganizationFields({ org }: { org?: Organization }) {
  return (
    <>
      <label>
        Nombre <input required name="name" defaultValue={org?.name} />
      </label>
      <label>
        Correo institucional{" "}
        <input
          type="email"
          required
          name="contact_email"
          defaultValue={org?.contact_email}
        />
      </label>
      <label>
        Descripción{" "}
        <textarea name="description" defaultValue={org?.description} />
      </label>
      <label>
        Teléfono institucional <input name="phone" defaultValue={org?.phone} />
      </label>
      <label>
        Enlace del logo{" "}
        <input name="logo_url" type="url" defaultValue={org?.logo_url} />
      </label>
    </>
  );
}

export function Workspace({ admin }: { admin: boolean }) {
  const [session, setSession] = useState<Session>();
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [grants, setGrants] = useState<Grant[]>([]);
  const [values, setValues] = useState<
    (Option & { position: number; active: boolean })[]
  >([]);
  const [person, setPerson] = useState<Person>();
  const [status, setStatus] = useState("Consultando…");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const opts = { signal: controller.signal };
    async function load() {
      const current = await accountRequest<Session>("session", opts);
      if (!current.email || (admin && !current.admin))
        throw new Error("Sin permisos.");
      const orgs = await apiRequest<Organization[]>("organizations", opts);
      if (admin) {
        const [roles, catalog] = await Promise.all([
          apiRequest<Grant[]>("admin/grants", opts),
          apiRequest<typeof values>("admin/identity-values", opts),
        ]);
        setGrants(roles);
        setValues(catalog);
      }
      setOrganizations(orgs);
      setSession(current);
      setStatus("");
    }
    load().catch((err) => {
      if (!controller.signal.aborted) {
        setSession(undefined);
        setPerson(undefined);
        setStatus(err.message);
      }
    });
    return () => controller.abort();
  }, [admin, revision]);
  async function change(path: string, method: string, body?: Values) {
    await apiRequest(path, { method, body, csrf: session?.csrf });
    setRevision((v) => v + 1);
  }
  return (
    <main>
      {(admin || session?.active?.role === "organizer") && <nav><a href={admin ? "/administracion/deporte" : "/organizaciones/torneos"}>{admin ? "Catálogos deportivos y sedes" : "Gestionar torneos"}</a></nav>}
      <header>
        <Link to="/cuenta/login">Mi cuenta</Link>
      </header>
      <section>
        <h1>{admin ? "Administración" : "Organizaciones"}</h1>
        <p role="status">{status}</p>
        {session && (
          <>
            {admin && (
              <details>
                <summary>Crear organización</summary>
                <Action
                  title="Crear"
                  run={(v) => change("organizations", "POST", v)}
                >
                  <OrganizationFields />
                </Action>
              </details>
            )}
            {!organizations.length && <p>Sin organizaciones asignadas.</p>}
            {organizations.map((org) => (
              <details key={org.id}>
                <summary>{org.name}</summary>
                <Link to={`/instituciones/${org.id}`}>Ficha institucional</Link>
                {org.can_edit ? (
                  <Action
                    title="Guardar organización"
                    run={(v) => change(`organizations/${org.id}`, "PATCH", v)}
                  >
                    <OrganizationFields org={org} />
                  </Action>
                ) : (
                  <p>{org.contact_email}</p>
                )}
              </details>
            ))}
            {admin && (
              <>
                <h2>Usuarios y permisos</h2>
                <Action
                  title="Buscar usuario"
                  run={async (v) => {
                    setPerson(undefined);
                    const matches = await apiRequest<Person[]>("admin/users", {
                      method: "POST",
                      csrf: session.csrf,
                      body: v,
                    });
                    if (!matches.length) throw new Error("Sin coincidencias.");
                    setPerson(matches[0]);
                  }}
                >
                  <label>
                    Correo de la cuenta{" "}
                    <input type="email" name="email" required />
                  </label>
                </Action>
                {person && (
                  <div key={person.id}>
                    <h3>{person.email}</h3>
                    <Action
                      title="Conceder"
                      run={(v) => {
                        if (!v.organization) delete v.organization;
                        if (!v.tournament) delete v.tournament;
                        return change("admin/grants", "POST", {
                          ...v,
                          user: String(person.id),
                        });
                      }}
                    >
                      <label>
                        Permiso{" "}
                        <select name="kind">
                          {Object.entries(kinds).map(([k, label]) => (
                            <option key={k} value={k}>
                              {label}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Organización para membresía o asignación{" "}
                        <select name="organization">
                          <option value="">Sin alcance institucional</option>
                          {organizations.map((o) => (
                            <option key={o.id} value={o.id}>
                              {o.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Torneo para asignación fiscal (ID){" "}
                        <input type="number" min="1" name="tournament" />
                      </label>
                      <label>
                        Motivo <input name="reason" required />
                      </label>
                    </Action>
                    {grants
                      .filter((g) => g.user_id === person.id)
                      .map((g) => (
                        <div key={g.id}>
                          <p>
                            {kinds[g.kind]}{" "}
                            {g.tournament_id && `Torneo ${g.tournament_id}`}{" "}
                            {
                              organizations.find(
                                (o) => o.id === g.organization_id,
                              )?.name
                            }
                          </p>
                          <Action
                            title="Revocar"
                            run={(v) =>
                              change(`admin/grants/${g.id}/revoke`, "POST", v)
                            }
                          >
                            <label>
                              Motivo <input required name="reason" />
                            </label>
                          </Action>
                        </div>
                      ))}
                    {person.player__id && (
                      <details>
                        <summary>Corregir identidad</summary>
                        <Action
                          title="Registrar corrección"
                          run={(v) =>
                            change(
                              `admin/players/${person.player__id}/correct`,
                              "POST",
                              Object.fromEntries(
                                Object.entries(v).filter(([, value]) => value),
                              ),
                            )
                          }
                        >
                          <label>
                            Género{" "}
                            <select name="gender">
                              <option value="">Conservar</option>
                              {values
                                .filter((v) => v.active && v.kind === "gender")
                                .map((v) => (
                                  <option key={v.id} value={v.id}>
                                    {v.label}
                                  </option>
                                ))}
                            </select>
                          </label>
                          <label>
                            Nacimiento <input type="date" name="birth_date" />
                          </label>
                          <label>
                            Motivo <input required name="reason" />
                          </label>
                        </Action>
                      </details>
                    )}
                  </div>
                )}
                <h2>Géneros y categorías</h2>
                <Action
                  title="Agregar valor"
                  run={(v) => change("admin/identity-values", "POST", v)}
                >
                  <label>
                    Tipo{" "}
                    <select name="kind">
                      <option value="gender">Género</option>
                      <option value="category">Categoría</option>
                    </select>
                  </label>
                  <label>
                    Nombre <input required name="label" />
                  </label>
                  <label>
                    Orden{" "}
                    <input name="position" type="number" min="0" required />
                  </label>
                </Action>
                {values
                  .filter((v) => v.active)
                  .map((v) => (
                    <details key={v.id}>
                      <summary>{v.label}</summary>
                      <Action
                        title="Modificar"
                        run={(body) =>
                          change(`admin/identity-values/${v.id}`, "PATCH", body)
                        }
                      >
                        <label>
                          Nombre{" "}
                          <input required name="label" defaultValue={v.label} />
                        </label>
                        <label>
                          Orden{" "}
                          <input
                            required
                            name="position"
                            type="number"
                            min="0"
                            defaultValue={v.position}
                          />
                        </label>
                      </Action>
                      <Action
                        title="Eliminar de la selección"
                        run={() =>
                          change(`admin/identity-values/${v.id}`, "DELETE")
                        }
                      >
                        {null}
                      </Action>
                    </details>
                  ))}
              </>
            )}
          </>
        )}
      </section>
    </main>
  );
}
