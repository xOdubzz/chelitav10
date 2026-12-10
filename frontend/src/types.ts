export interface Usuario {
  id: number;
  nombre: string;
  email: string;
  rol: "superadmin" | "checador";
  ruta_id: number | null;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  csrf_token: string;
}

export interface UbicacionActual {
  unidad_id: number;
  numero: string;
  ruta_id: number;
  latitud: number;
  longitud: number;
  velocidad_kmh: number;
  rumbo: number;
  ignicion: boolean;
  fecha_reporte: string;
  segundos_desde_reporte: number;
}
