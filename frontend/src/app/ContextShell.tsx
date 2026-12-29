import { brandName } from "./brand";
import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  accountRequest,
  reloadSession,
  type RoleContext,
  type Session,
} from "../services/accounts";

const labels = {
  admin: "Administrador",
  organizer: "Organizador",
  fiscal: "Fiscal",
  player: "Jugador",
};
const destinations = {
  admin: [
    ["Correcciones deportivas", "/administracion/correcciones"],
    ["Pagos", "/pagos"],
    ["Revisión de inscripciones", "/inscripciones"],
    ["Administración", "/administracion"],
    ["Catálogos y sedes", "/administracion/deporte"],
    ["Gestionar torneos", "/organizaciones/torneos"],
  ],
  organizer: [
    ["Programación de partidos", "/programacion"],
    ["Preparación competitiva", "/competencias/preparar"],
    ["Pagos", "/pagos"],
    ["Inscripciones", "/inscripciones"],
    ["Mi organización", "/organizaciones"],
    ["Gestionar torneos", "/organizaciones/torneos"],
  ],
  fiscal: [["Sustituciones", "/sustituciones"], ["Organizaciones asignadas", "/organizaciones"], ["Fiscalización", "/inscripciones"]],
  player: [["Mis competencias", "/mis-competencias"], ["Pagos", "/pagos"], ["Mi perfil", "/perfil"], ["Inscripciones", "/inscripciones"]],
};
export function ContextShell({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => {
    const controller = new AbortController();
    accountRequest<Session>("session", { signal: controller.signal })
      .then(setSession)
      .catch(() => { if (!controller.signal.aborted) setSession(null); });
    return () => controller.abort();
  }, []);
  if (session === undefined) return <main aria-busy="true">Consultando sesión…</main>;
  if (!session?.email || !session.choices) return <>{children}</>;
  const choices = session.choices;
  const active = session.active;
  const links = active ? destinations[active.role] : [];
  async function change(choice?: RoleContext) {
    if (!choice || !session) return;
    setBusy(true);
    try {
      await accountRequest("session", {
        method: "PATCH",
        body: { role: choice.role, organization: choice.organization },
        csrf: session.csrf,
      });
      reloadSession("/panel");
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Error al cambiar de contexto.",
      );
      setBusy(false);
    }
  }
  const dashboard = (
    <main>
      <h1>
        {active ? `Panel de ${labels[active.role].toLowerCase()}` : "Mi panel"}
      </h1>
      {active?.name && <p>{active.name}</p>}
      {links.map(([label, path]) => (
        <p key={path}>
          <a href={path}>{label}</a>
        </p>
      ))}
    </main>
  );
  return (
    <>
      <header className="context-bar">
        <a href="/panel">{brandName}</a>
        <label>
          Rol activo
          <select
            disabled={busy}
            value={active?.role ?? ""}
            onChange={(e) =>
              void change(choices.find((c) => c.role === e.target.value))
            }
          >
            {!active && <option value="">Seleccioná un rol</option>}
            {[...new Set(choices.map((c) => c.role))].map((role) => (
              <option key={role} value={role}>
                {labels[role]}
              </option>
            ))}
          </select>
        </label>
        {active?.role === "organizer" && active.organization && (
          <label>
            Organización activa
            <select
              disabled={busy}
              value={active.organization}
              onChange={(e) =>
                void change(
                  choices.find(
                    (c) => c.organization === Number(e.target.value),
                  ),
                )
              }
            >
              {choices
                .filter((c) => c.role === "organizer")
                .map((c) => (
                  <option key={c.organization} value={c.organization!}>
                    {c.name}
                  </option>
                ))}
            </select>
          </label>
        )}
        {error && <p role="alert">{error}</p>}
      </header>
      <div className="context-layout">
        <nav aria-label="Menú lateral">
          <NavLink to="/panel">Mi panel</NavLink>
          {links.map(([label, path]) => (
            <NavLink key={path} to={path}>
              {label}
            </NavLink>
          ))}
          <NavLink to="/torneos">Explorar torneos</NavLink>
          <NavLink to="/cuenta/login">Mi cuenta</NavLink>
        </nav>
        {!busy && (pathname === "/panel" ? dashboard : children)}
      </div>
    </>
  );
}
