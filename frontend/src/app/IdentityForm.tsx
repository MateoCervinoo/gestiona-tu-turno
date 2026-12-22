import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { accountRequest, type Session } from "../services/accounts";

export interface Option {
  id: number;
  kind: string;
  label: string;
}
interface Profile {
  id: number;
  first_name: string;
  last_name: string;
  photo: string;
  category: number | null;
  category_label: string | null;
}
export function IdentityForm({ register }: { register: boolean }) {
  const [data, setData] = useState<{
    options: Option[];
    session: Session;
    profile: Profile | null;
  }>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const opts = { signal: controller.signal };
    Promise.all([
      accountRequest<Option[]>("options", opts),
      accountRequest<Session>("session", opts),
      register ? null : accountRequest<Profile>("profile", opts),
    ])
      .then(([options, session, profile]) =>
        setData({ options, session, profile }),
      )
      .catch(() => {
        if (!controller.signal.aborted)
          setMessage("No se pudo abrir el formulario. Verificá tu sesión.");
      });
    return () => controller.abort();
  }, [register]);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!data || busy) return;
    setBusy(true);
    const body = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const payload = {
        ...body,
        ...(!register && !body.category ? { category: null } : {}),
      };
      if (
        data.profile?.category &&
        String(data.profile.category) === body.category
      )
        delete payload.category;
      const profile = await accountRequest<Profile>(
        register ? "register" : "profile",
        {
          method: register ? "POST" : "PATCH",
          csrf: data.session.csrf,
          body: payload,
        },
      );
      if (register) setDone(true);
      else setData({ ...data, profile });
      setMessage(
        register
          ? "Revisá tu correo para activar tu cuenta."
          : "Perfil actualizado.",
      );
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setBusy(false);
    }
  }
  const profile = data?.profile;
  return (
    <main>
      <header>
        <Link to="/cuenta/login">Mi cuenta</Link>
      </header>
      <section>
        <h1>{register ? "Crear cuenta" : "Mi perfil deportivo"}</h1>
        {!data && !message && <p>Consultando…</p>}
        {profile && (
          <Link to={`/jugadores/${profile.id}`}>Ver perfil deportivo</Link>
        )}
        {data && !done && (
          <form onSubmit={submit}>
            <label>
              Nombre{" "}
              <input
                name="first_name"
                required
                defaultValue={profile?.first_name}
              />
            </label>
            <label>
              Apellido{" "}
              <input
                name="last_name"
                required
                defaultValue={profile?.last_name}
              />
            </label>
            {register ? (
              <>
                <label>
                  Correo <input name="email" type="email" required />
                </label>
                <label>
                  Teléfono <input name="phone" type="tel" required />
                </label>
                <label>
                  Fecha de nacimiento{" "}
                  <input name="birth_date" type="date" required />
                </label>
                <label>
                  Género{" "}
                  <select required name="gender" defaultValue="">
                    <option value="">Seleccionar</option>
                    {data.options
                      .filter((v) => v.kind === "gender")
                      .map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.label}
                        </option>
                      ))}
                  </select>
                </label>
              </>
            ) : (
              <>
                {!profile?.photo && <p>Podés completar tu foto de perfil.</p>}
                <label>
                  Enlace de foto{" "}
                  <input
                    type="url"
                    name="photo"
                    defaultValue={profile?.photo}
                  />
                </label>
                {!profile?.category && <p>Podés declarar tu categoría.</p>}
                <label>
                  Categoría declarada{" "}
                  <select
                    name="category"
                    defaultValue={profile?.category ?? ""}
                  >
                    <option value="">Sin declarar</option>
                    {profile?.category &&
                      !data.options.some((v) => v.id === profile.category) && (
                        <option value={profile.category}>
                          {profile.category_label} (retirada)
                        </option>
                      )}
                    {data.options
                      .filter((v) => v.kind === "category")
                      .map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.label}
                        </option>
                      ))}
                  </select>
                </label>
              </>
            )}
            <button disabled={busy}>
              {register ? "Solicitar activación" : "Guardar perfil"}
            </button>
          </form>
        )}
        <p role="status">{message}</p>
      </section>
    </main>
  );
}
