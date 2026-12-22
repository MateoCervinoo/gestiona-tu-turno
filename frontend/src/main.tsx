import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Home } from "./app/Home";
import "./style.css";
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <Routes>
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
