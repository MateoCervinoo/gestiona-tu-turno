import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { IdentityForm } from "./app/IdentityForm";
import { Workspace } from "./app/Workspace";
import { PublicInstitution, PublicProfile } from "./app/PublicProfile";
import { Account } from "./app/Account";
import { Home } from "./app/Home";
import "./style.css";
if (typeof BroadcastChannel !== "undefined") {
  new BroadcastChannel("account-session").onmessage = () =>
    window.location.reload();
}
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <Routes>
      {(["login", "activate", "recover", "recovery"] as const).map((mode) => (
        <Route
          key={mode}
          path={`/cuenta/${mode}`}
          element={<Account key={mode} mode={mode} />}
        />
      ))}
      <Route
        path="/registro"
        element={<IdentityForm key="register" register />}
      />
      <Route
        path="/perfil"
        element={<IdentityForm key="profile" register={false} />}
      />
      <Route path="/instituciones/:id" element={<PublicInstitution />} />
      <Route path="/jugadores/:id" element={<PublicProfile />} />
      <Route
        path="/organizaciones"
        element={<Workspace key="org" admin={false} />}
      />
      <Route path="/administracion" element={<Workspace key="admin" admin />} />
      <Route path="/" element={<Home />} />
      <Route
        path="*"
        element={
          <main>
            <h1>Página inexistente</h1>
            <a href="/">Volver al inicio</a>
          </main>
        }
      />
    </Routes>
  </BrowserRouter>,
);
