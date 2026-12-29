import { Schedule } from "./app/Schedule";
import { CorrectionCases } from "./app/CorrectionCases";
import { PlayerCompetition, ReplacementList } from "./app/PlayerCompetition";
import { GroupPreview } from "./app/GroupPreview";
import { Payments } from "./app/Payments";
import { Registrations } from "./app/Registrations";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { IdentityForm } from "./app/IdentityForm";
import { Workspace } from "./app/Workspace";
import { PublicInstitution, PublicProfile } from "./app/PublicProfile";
import { Account } from "./app/Account";
import { Home } from "./app/Home";
import { Explorer } from "./app/Explorer";
import { Wizard } from "./app/Wizard";
import { SportAdmin } from "./app/SportAdmin";
import { ContextShell } from "./app/ContextShell";
import "./style.css";
import { sessionChannel } from "./services/accounts";
if (sessionChannel) {
  sessionChannel.onmessage = () =>
    window.location.reload();
}
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <ContextShell>
      <Routes>
        <Route
          path="/panel"
          element={
            <main>
              <a href="/cuenta/login">Ingresar</a>
            </main>
          }
        />
        <Route path="/programacion" element={<Schedule />} />
        <Route path="/competencias/preparar" element={<GroupPreview />} />
        <Route path="/mis-competencias" element={<PlayerCompetition />} />
        <Route path="/sustituciones" element={<ReplacementList />} />
        <Route path="/administracion/correcciones" element={<CorrectionCases />} />
        <Route path="/pagos" element={<Payments />} />
        <Route path="/inscripciones" element={<Registrations />} />
        <Route path="/torneos" element={<Explorer />} />
        <Route path="/torneos/:id" element={<Explorer />} />
        <Route path="/organizaciones/torneos" element={<Wizard />} />
        <Route path="/administracion/deporte" element={<SportAdmin />} />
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
        <Route
          path="/administracion"
          element={<Workspace key="admin" admin />}
        />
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
    </ContextShell>
  </BrowserRouter>,
);
