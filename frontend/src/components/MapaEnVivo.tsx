import { useCallback, useEffect, useMemo, useState } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import { apiFetch } from "../api";
import type { UbicacionActual, Usuario } from "../types";

const INTERVALO_MS = 7000;

function escapar(texto: string): string {
  return texto.replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!,
  );
}

function iconoUnidad(rumbo: number, numero: string): L.DivIcon {
  return L.divIcon({
    className: "icono-combi",
    html: `<div class="combi-flecha" style="transform:rotate(${rumbo}deg)">▲</div>
           <div class="combi-etiqueta">${escapar(numero)}</div>`,
    iconSize: [40, 46],
    iconAnchor: [20, 23],
  });
}

function AjustarVista({ ubicaciones }: { ubicaciones: UbicacionActual[] }) {
  const mapa = useMap();
  // Solo reencuadra cuando cambia el conjunto de unidades, no en cada sondeo.
  const ids = ubicaciones.map((u) => u.unidad_id).sort((a, b) => a - b).join(",");
  useEffect(() => {
    if (ubicaciones.length === 0) return;
    const limites = L.latLngBounds(
      ubicaciones.map((u) => [u.latitud, u.longitud] as [number, number]),
    );
    mapa.fitBounds(limites.pad(0.25), { maxZoom: 14 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ids, mapa]);
  return null;
}

function antiguedad(segundos: number): string {
  if (segundos < 60) return `hace ${segundos} s`;
  if (segundos < 3600) return `hace ${Math.floor(segundos / 60)} min`;
  return `hace ${Math.floor(segundos / 3600)} h`;
}

interface Props {
  usuario: Usuario;
  onLogout: () => void;
}

export default function MapaEnVivo({ usuario, onLogout }: Props) {
  const [ubicaciones, setUbicaciones] = useState<UbicacionActual[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [actualizado, setActualizado] = useState<Date | null>(null);

  const cargar = useCallback(async () => {
    try {
      const datos = await apiFetch<UbicacionActual[]>("/unidades/ubicaciones-actuales");
      setUbicaciones(datos);
      setActualizado(new Date());
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al consultar la API");
    }
  }, []);

  useEffect(() => {
    void cargar();
    const temporizador = window.setInterval(() => void cargar(), INTERVALO_MS);
    return () => window.clearInterval(temporizador);
  }, [cargar]);

  const iconos = useMemo(
    () =>
      new Map(
        ubicaciones.map((u) => [u.unidad_id, iconoUnidad(u.rumbo, u.numero)] as const),
      ),
    [ubicaciones],
  );

  return (
    <div className="app-mapa">
      <header className="barra">
        <div>
          <h1>Rastreo en vivo</h1>
          <span className="subtitulo">
            {usuario.nombre} · {usuario.rol}
            {usuario.ruta_id ? ` · Ruta ${usuario.ruta_id}` : " · Todas las rutas"}
          </span>
        </div>
        <div className="barra-derecha">
          <span className="estado">
            {ubicaciones.length} unidades
            {actualizado ? ` · actualizado ${actualizado.toLocaleTimeString("es-MX")}` : ""}
          </span>
          <button type="button" onClick={onLogout}>
            Salir
          </button>
        </div>
      </header>

      {error && <div className="aviso-error">No se pudo actualizar: {error}</div>}
      {!error && ubicaciones.length === 0 && (
        <div className="aviso-vacio">Aún no hay posiciones reportadas para esta ruta.</div>
      )}

      <MapContainer
        center={[19.4326, -99.1332]}
        zoom={11}
        className="mapa"
        scrollWheelZoom
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <AjustarVista ubicaciones={ubicaciones} />
        {ubicaciones.map((u) => (
          <Marker
            key={u.unidad_id}
            position={[u.latitud, u.longitud]}
            icon={iconos.get(u.unidad_id)!}
          >
            <Popup>
              <strong>{u.numero}</strong>
              <br />
              Velocidad: {u.velocidad_kmh.toFixed(1)} km/h
              <br />
              Motor: {u.ignicion ? "Encendido" : "Apagado"}
              <br />
              Rumbo: {u.rumbo.toFixed(0)}°
              <br />
              Último reporte: {antiguedad(u.segundos_desde_reporte)}
              <br />
              <small>{new Date(u.fecha_reporte).toLocaleString("es-MX")}</small>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
