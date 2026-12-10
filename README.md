# Módulo base de rastreo GPS en tiempo real

Ingesta de telemetría de rastreadores **Teltonika FMC920** vía **Traccar**, almacenamiento en
**PostgreSQL + PostGIS** y API **FastAPI** con autenticación JWT y RBAC multi-inquilino
(rutas). Incluye una interfaz web con mapa en vivo.

> Alcance Fase 1: seguridad, catálogos (rutas/usuarios/unidades), recepción de posiciones y
> visualización en mapa. No incluye control de tiempos, geocercas, multas ni cobranza.

## Arranque rápido

```bash
cp .env.example .env
# Edita .env: cambia TODOS los secretos y la contraseña del superadmin.
docker compose up -d --build
```

Servicios:

| Servicio | URL / puerto | Uso |
|---|---|---|
| Frontend | http://localhost:5173 | Login y mapa en vivo |
| API (Swagger) | http://localhost:8000/docs | Documentación interactiva |
| API health | http://localhost:8000/health | Healthcheck |
| Traccar | http://localhost:8082 | Administración de dispositivos (primer usuario = administrador) |
| Teltonika TCP | `localhost:5027` | Puerto del FMC920 (Codec 8 / Codec 8 Extended) |
| PostgreSQL | `localhost:5432` | BD `chelitapp`, `traccar` y `chelitapp_test` |

Al arrancar, el contenedor `backend` ejecuta `alembic upgrade head` y el job `seed` crea (o
actualiza de forma idempotente) el superadmin definido en `.env`.

## Configuración del FMC920

1. En Traccar (http://localhost:8082), alta de dispositivo:
   - **Unique ID**: el IMEI de 15 dígitos del FMC920.
   - **Protocol**: Teltonika.
2. El backend crea automáticamente ese dispositivo al dar de alta la Unidad (token de servicio
   `TRACCAR_ADMIN_TOKEN`). Si Traccar no estaba disponible, reintentar con:
   `POST /unidades/{id}/sync-traccar`.
3. Configurar el equipo con APN/SIM, modo TCP, IP pública del servidor y puerto `5027`.
4. Traccar reenvía cada posición a `POST /webhooks/traccar` con el header
   `X-Traccar-Secret`. El payload es `{"position": {...}, "device": {...}}`.
   El secreto **no debe contener `:`** (Traccar parsea el header por ese carácter).

Traccar se configura por variables de entorno (`CONFIG_USE_ENVIRONMENT_VARIABLES=true`):
`FORWARD_TYPE=json`, `FORWARD_URL`, `FORWARD_HEADER`, `FORWARD_RETRY_ENABLE=true`,
`TELTONIKA_PORT=5027`, `DATABASE_DRIVER=org.postgresql.Driver` y
`WEB_SERVICE_ACCOUNT_TOKEN`. Traccar reenvía `position.speed` en **nudos**; el backend lo
convierte a **km/h** antes de guardarlo.

> **Primer usuario de Traccar:** la versión 6.18 ya no crea `admin/admin`. Mientras la tabla
> `tc_users` esté vacía, el primer `POST /api/users` se marca como administrador. Ejemplo:
>
> ```bash
> curl -X POST -H 'Content-Type: application/json' \
>   -d '{"name":"Administrador","email":"traccar@example.com","password":"<CONTRASEÑA>"}' \
>   http://localhost:8082/api/users
> ```
>
> El token de servicio de Traccar 6.18 desborda las consultas con filtro de permisos; por eso
> la sincronización consulta `GET /api/devices?all=true`.

## Endpoints principales

| Método | Ruta | Acceso |
|---|---|---|
| POST | `/auth/login` | público (devuelve Bearer JWT y fija cookies httpOnly + CSRF) |
| POST | `/auth/logout` | JWT |
| GET | `/auth/me` | JWT |
| POST / GET | `/rutas` | superadmin |
| GET / PATCH / DELETE | `/rutas/{id}` | superadmin |
| POST / GET | `/usuarios` | superadmin |
| GET / PATCH / DELETE | `/usuarios/{id}` | superadmin |
| POST / GET | `/unidades` | superadmin |
| GET / PATCH / DELETE | `/unidades/{id}` | superadmin (mueve de ruta, activa/inactiva, borra historial) |
| POST | `/unidades/{id}/sync-traccar` | superadmin |
| POST | `/webhooks/traccar` | header `X-Traccar-Secret` |
| GET | `/unidades/ubicaciones-actuales?ruta_id=` | JWT (ruta forzada por rol) |

Ejemplo de consulta segura de flotilla:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"<TU_PASSWORD>"}' | jq -r .access_token)

curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/unidades/ubicaciones-actuales
```

Ejemplo de posición enviada por Traccar:

```json
{
  "device": {"id": 1, "name": "Unidad 14", "uniqueId": "123456789012345"},
  "position": {
    "id": 98765,
    "latitude": 19.4326,
    "longitude": -99.1332,
    "speed": 35.5,
    "course": 120.0,
    "attributes": {"ignition": true},
    "fixTime": "2026-11-29T12:00:00.000Z"
  }
}
```

En el ejemplo, `speed` está en nudos (unidad interna de Traccar); la API lo expone en km/h.

## Seguridad

- JWT HS256 con `sub`, `rol` y `ruta_id`; el usuario se recarga desde BD en cada petición.
- `checador` **siempre** ve solo su `ruta_id`, aunque envíe otro `ruta_id` en la query.
- Webhook protegido con secreto compartido comparado en tiempo constante. Reintentos con el
  mismo `position.id` no generan filas duplicadas.
- Contraseñas hasheadas con bcrypt. Cookies `httpOnly` + `SameSite=Strict` y doble submit
  (`X-CSRF-Token`) para mutaciones autenticadas por cookie.
- **Producción**: poner `COOKIE_SECURE=true`, servir todo por HTTPS con reverse proxy y no
  exponer puertos de Traccar/PostgreSQL públicamente. Cambiar todos los secretos de `.env`,
  la contraseña del superadmin y la del administrador de Traccar.

## Pruebas

```bash
docker compose exec backend pytest -q
# O en local, con PostgreSQL accesible en localhost y la BD chelitapp_test creada:
cd backend && DB_HOST=localhost pytest -q
```

Las pruebas crean y destruyen las tablas en `chelitapp_test`, por lo que **no** deben apuntar
a la base de datos de producción.

## Estructura

```
docker-compose.yml          db (PostGIS), traccar, backend, seed, frontend
postgres/init/              creación de BDs y extensión postgis
backend/app/{core,db,models,schemas,api,services}   API FastAPI modular
backend/alembic/            migración inicial
backend/app/seeds.py        superadmin inicial idempotente
frontend/src/               login + mapa Leaflet con polling cada 7 s
```
