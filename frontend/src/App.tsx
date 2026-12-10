import { useEffect, useState } from "react";
import { apiFetch, setAccessToken } from "./api";
import Login from "./components/Login";
import MapaEnVivo from "./components/MapaEnVivo";
import type { Usuario } from "./types";

export default function App() {
  const [usuario, setUsuario] = useState<Usuario | null | undefined>(undefined);

  useEffect(() => {
    apiFetch<Usuario>("/auth/me")
      .then(setUsuario)
      .catch(() => setUsuario(null));
  }, []);

  if (usuario === undefined) {
    return <div className="estado-central">Cargando sesión…</div>;
  }

  if (usuario === null) {
    return <Login onSuccess={setUsuario} />;
  }

  const cerrarSesion = async () => {
    await apiFetch<void>("/auth/logout", { method: "POST" }).catch(() => undefined);
    setAccessToken(null);
    setUsuario(null);
  };

  return <MapaEnVivo usuario={usuario} onLogout={cerrarSesion} />;
}
