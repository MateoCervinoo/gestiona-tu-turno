import { SportHistory } from "./PlayerCompetition";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../services/accounts";

interface SportProfile {
  first_name: string;
  last_name: string;
  photo: string;
  category_label: string | null;
}
export function PublicProfile() {
  const { id } = useParams();
  const [profile, setProfile] = useState<SportProfile>();
  const [status, setStatus] = useState("Consultando…");
  useEffect(() => {
    const controller = new AbortController();
    setProfile(undefined);
    setStatus("Consultando…");
    apiRequest<SportProfile>(`players/${id}`, { signal: controller.signal })
      .then((p) => {
        setProfile(p);
        setStatus("");
      })
      .catch((error) => {
        if (!controller.signal.aborted) setStatus(error.message);
      });
    return () => controller.abort();
  }, [id]);
  return (
    <main>
      <header>
        <Link to="/cuenta/login">Mi cuenta</Link>
      </header>
      <section>
        <h1>
          {profile
            ? `${profile.first_name} ${profile.last_name}`
            : "Perfil deportivo"}
        </h1>
        {profile && (
          <>
            <p>{profile.category_label ?? "Sin categoría declarada"}</p>
            {id && <SportHistory key={id} player={Number(id)} />}
            {profile.photo && (
              <a href={profile.photo} rel="noreferrer">
                Ver foto
              </a>
            )}
          </>
        )}
        <p role="status">{status}</p>
      </section>
    </main>
  );
}

export function PublicInstitution() {
  const { id } = useParams();
  const [data, setData] = useState<{
    name: string;
    description: string;
    logo_url: string;
  }>();
  const [status, setStatus] = useState("Consultando…");
  useEffect(() => {
    const controller = new AbortController();
    setData(undefined);
    apiRequest<NonNullable<typeof data>>(`institutions/${id}`, {
      signal: controller.signal,
    })
      .then((org) => {
        setData(org);
        setStatus("");
      })
      .catch((err) => {
        if (!controller.signal.aborted) setStatus(err.message);
      });
    return () => controller.abort();
  }, [id]);
  return (
    <main>
      <header>
        <Link to="/">Inicio</Link>
      </header>
      <section>
        <h1>{data?.name ?? "Ficha institucional"}</h1>
        {data && (
          <>
            <p>{data.description}</p>
            {data.logo_url && (
              <a rel="noreferrer" href={data.logo_url}>
                Ver logo institucional
              </a>
            )}
          </>
        )}
        <p role="status">{status}</p>
      </section>
    </main>
  );
}
