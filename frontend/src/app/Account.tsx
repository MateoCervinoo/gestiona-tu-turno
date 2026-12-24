import { lazy, Suspense, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  accountRequest,
  reloadSession,
  type Session,
} from "../services/accounts";

const DevAccounts = import.meta.env.DEV
  ? lazy(() => import("./DevAccounts"))
  : null;

type Mode = "login" | "activate" | "recover" | "recovery";

export function Account({ mode }: { mode: Mode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [token] = useState(() => window.location.hash.slice(1));
  useEffect(() => {
    const controller = new AbortController();
    if (window.location.hash)
      window.history.replaceState(null, "", window.location.pathname);
    accountRequest<Session>("session", { signal: controller.signal })
      .then(setSession)
      .catch(() => {
        if (!controller.signal.aborted)
          setMessage("No se pudo consultar la sesión.");
      });
    return () => controller.abort();
  }, []);
  const needsToken = mode === "activate" || mode === "recover";
  const signedIn = mode === "login" && !!session?.email;
  const title = signedIn
    ? "Mi cuenta"
    : {
        login: "Ingresar",
        activate: "Activar cuenta",
        recover: "Elegir nueva contraseña",
        recovery: "Recuperar cuenta",
      }[mode];

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || busy) return;
    const body = Object.fromEntries(
      new FormData(event.currentTarget),
    ) as Record<string, string>;
    setBusy(true);
    setMessage("");
    try {
      if (mode === "login") {
        const next = await accountRequest<Session>("session", {
          method: signedIn ? "DELETE" : "POST",
          csrf: session.csrf,
          body: signedIn ? undefined : body,
        });
        setSession(next);
        if (next.choices || session.choices) {
          reloadSession(signedIn ? "/cuenta/login" : "/panel");
          return;
        }
        if (typeof BroadcastChannel !== "undefined") {
          const channel = new BroadcastChannel("account-session");
          channel.postMessage("changed");
          channel.close();
        }
      } else {
        await accountRequest(mode === "recover" ? "reset" : mode, {
          method: "POST",
          csrf: session.csrf,
          body: needsToken ? { ...body, token } : body,
        });
        setMessage(
          needsToken
            ? "Contraseña guardada. Podés ingresar."
            : "Si corresponde, recibirás un enlace por correo.",
        );
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Error de conexión.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <header>
        <Link to="/">Inicio</Link>
      </header>
      <section>
        <h1>{title}</h1>
        {signedIn && (
          <>
            <p>{session?.email}</p>
            {session?.choices ? (
              <a href="/panel">Mi panel</a>
            ) : (
              <nav>
                <Link to="/perfil">Mi perfil</Link>
                {" · "}
                <Link to="/organizaciones">Organizaciones</Link>
                {session?.admin && (
                  <>
                    {" · "}
                    <Link to="/administracion">Administración</Link>
                  </>
                )}
              </nav>
            )}
          </>
        )}
        {mode === "login" && session && DevAccounts && (
          <Suspense>
            <DevAccounts csrf={session.csrf} />
          </Suspense>
        )}
        <form key={String(signedIn)} onSubmit={submit}>
          {!signedIn && !needsToken && (
            <label>
              Correo{" "}
              <input required name="email" type="email" autoComplete="email" />
            </label>
          )}
          {!signedIn && mode !== "recovery" && (
            <label>
              Contraseña{" "}
              <input
                required
                name="password"
                type="password"
                autoComplete={needsToken ? "new-password" : "current-password"}
              />
            </label>
          )}
          <button disabled={!session || busy}>
            {signedIn ? "Cerrar sesión" : title}
          </button>
        </form>
        <p role="status">{message}</p>
        <nav>
          {!signedIn && (
            <>
              <Link to="/registro">Crear cuenta</Link>
              {" · "}
            </>
          )}
          {mode === "login" && !signedIn ? (
            <Link to="/cuenta/recovery">Recuperar contraseña</Link>
          ) : (
            <Link to="/cuenta/login">Ingresar</Link>
          )}
        </nav>
      </section>
    </main>
  );
}
