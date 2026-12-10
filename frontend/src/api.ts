import type { LoginResponse } from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// El JWT se conserva solo en memoria; la cookie httpOnly permite restaurar la sesión.
let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

function leerCookie(nombre: string): string | null {
  const prefijo = `${nombre}=`;
  const parte = document.cookie
    .split(";")
    .map((c) => c.trim())
    .find((c) => c.startsWith(prefijo));
  return parte ? decodeURIComponent(parte.slice(prefijo.length)) : null;
}

export async function apiFetch<T>(ruta: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  const metodo = (init.method ?? "GET").toUpperCase();
  if (metodo !== "GET" && metodo !== "HEAD") {
    const csrf = leerCookie("csrf_token");
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }

  const respuesta = await fetch(`${API_URL}${ruta}`, {
    ...init,
    headers,
    credentials: "include",
  });

  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => ({}));
    throw new Error(cuerpo.detail ?? `HTTP ${respuesta.status}`);
  }
  if (respuesta.status === 204) return undefined as T;
  return (await respuesta.json()) as T;
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  const datos = await apiFetch<LoginResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setAccessToken(datos.access_token);
  return datos;
}
