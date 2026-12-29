import { brandName } from "./brand";
import { useEffect, useState } from "react";
import { getHealth } from "../services/health";

export function Home() {
  const [state, setState] = useState("Consultando conexión…");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then(() => {
        if (!controller.signal.aborted) setState("Servicio disponible");
      })
      .catch(() => {
        if (!controller.signal.aborted) setState("Servicio no disponible");
      });
    return () => controller.abort();
  }, [attempt]);
  return (
    <main>
      <header>{brandName}</header>
      <nav><a href="/torneos">Explorar torneos</a> · <a href="/cuenta/login">Ingresar</a></nav>
      <section>
        <h1>Estado del servicio</h1>
        <p role="status">{state}</p>
        <button
          onClick={() => {
            setState("Consultando conexión…");
            retry(attempt + 1);
          }}
        >
          Volver a consultar
        </button>
      </section>
    </main>
  );
}
