"""Pruebas de las operaciones de actualización y borrado (CRUD completo)."""

from sqlalchemy import func, select

from app.models import Ubicacion, Unidad, Usuario
from conftest import crear_catalogo


def headers_admin(cliente) -> dict[str, str]:
    respuesta = cliente.post(
        "/auth/login",
        json={"email": "admin@test.example", "password": "password123"},
    )
    assert respuesta.status_code == 200, respuesta.text
    token = respuesta.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_crud_de_rutas(cliente, sesion):
    crear_catalogo(sesion)
    headers = headers_admin(cliente)

    creada = cliente.post("/rutas", json={"nombre": "Ruta C"}, headers=headers)
    assert creada.status_code == 201
    ruta_id = creada.json()["id"]

    actualizada = cliente.patch(
        f"/rutas/{ruta_id}", json={"nombre": "Ruta C Renombrada"}, headers=headers
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["nombre"] == "Ruta C Renombrada"

    duplicada = cliente.patch(
        f"/rutas/{ruta_id}", json={"nombre": "Ruta A"}, headers=headers
    )
    assert duplicada.status_code == 409

    obtenida = cliente.get(f"/rutas/{ruta_id}", headers=headers)
    assert obtenida.status_code == 200

    borrada = cliente.delete(f"/rutas/{ruta_id}", headers=headers)
    assert borrada.status_code == 204
    assert cliente.get(f"/rutas/{ruta_id}", headers=headers).status_code == 404

    # Una ruta con unidades o usuarios asignados no se puede borrar.
    ruta_a = cliente.get("/rutas", headers=headers).json()[0]
    bloqueada = cliente.delete(f"/rutas/{ruta_a['id']}", headers=headers)
    assert bloqueada.status_code == 409


def test_crud_de_usuarios(cliente, sesion):
    catalogo = crear_catalogo(sesion)
    headers = headers_admin(cliente)

    # Validaciones de rol/ruta.
    sin_ruta = cliente.post(
        "/usuarios",
        json={
            "nombre": "Checador",
            "email": "nuevo@test.example",
            "password": "password123",
            "rol": "checador",
        },
        headers=headers,
    )
    assert sin_ruta.status_code == 422
    admin_con_ruta = cliente.post(
        "/usuarios",
        json={
            "nombre": "Admin 2",
            "email": "admin2@test.example",
            "password": "password123",
            "rol": "superadmin",
            "ruta_id": catalogo["ruta_a"].id,
        },
        headers=headers,
    )
    assert admin_con_ruta.status_code == 422

    creado = cliente.post(
        "/usuarios",
        json={
            "nombre": "Checador Nuevo",
            "email": "nuevo@test.example",
            "password": "password123",
            "rol": "checador",
            "ruta_id": catalogo["ruta_a"].id,
        },
        headers=headers,
    )
    assert creado.status_code == 201
    usuario_id = creado.json()["id"]

    actualizado = cliente.patch(
        f"/usuarios/{usuario_id}",
        json={
            "nombre": "Checador Actualizado",
            "ruta_id": catalogo["ruta_b"].id,
            "password": "nueva-password",
        },
        headers=headers,
    )
    assert actualizado.status_code == 200
    assert actualizado.json()["ruta_id"] == catalogo["ruta_b"].id

    # La nueva contraseña es efectiva.
    assert (
        cliente.post(
            "/auth/login",
            json={"email": "nuevo@test.example", "password": "nueva-password"},
        ).status_code
        == 200
    )

    # Pasar a superadmin limpia la ruta.
    ascendido = cliente.patch(
        f"/usuarios/{usuario_id}", json={"rol": "superadmin"}, headers=headers
    )
    assert ascendido.status_code == 200
    assert ascendido.json()["rol"] == "superadmin"
    assert ascendido.json()["ruta_id"] is None

    # Volver a checador exige ruta.
    descendido = cliente.patch(
        f"/usuarios/{usuario_id}", json={"rol": "checador"}, headers=headers
    )
    assert descendido.status_code == 422
    descendido = cliente.patch(
        f"/usuarios/{usuario_id}",
        json={"rol": "checador", "ruta_id": catalogo["ruta_a"].id},
        headers=headers,
    )
    assert descendido.status_code == 200

    # No se permite borrar el usuario autenticado.
    admin = sesion.scalar(select(Usuario).where(Usuario.email == "admin@test.example"))
    assert (
        cliente.delete(f"/usuarios/{admin.id}", headers=headers).status_code == 400
    )

    assert cliente.delete(f"/usuarios/{usuario_id}", headers=headers).status_code == 204
    assert cliente.get(f"/usuarios/{usuario_id}", headers=headers).status_code == 404


def test_crud_de_unidades_y_borrado_de_historial(cliente, sesion):
    catalogo = crear_catalogo(sesion, with_locations=True)
    headers = headers_admin(cliente)

    unidad = catalogo["unidad_a"]
    assert sesion.scalar(
        select(func.count()).select_from(Ubicacion).where(Ubicacion.unidad_id == unidad.id)
    ) == 1

    movida = cliente.patch(
        f"/unidades/{unidad.id}",
        json={"numero": "Unidad 15", "ruta_id": catalogo["ruta_b"].id},
        headers=headers,
    )
    assert movida.status_code == 200
    assert movida.json()["numero"] == "Unidad 15"
    assert movida.json()["ruta_id"] == catalogo["ruta_b"].id

    ruta_inexistente = cliente.patch(
        f"/unidades/{unidad.id}", json={"ruta_id": 99999}, headers=headers
    )
    assert ruta_inexistente.status_code == 422

    assert cliente.delete(f"/unidades/{unidad.id}", headers=headers).status_code == 204
    assert sesion.get(Unidad, unidad.id) is None
    assert sesion.scalar(
        select(func.count()).select_from(Ubicacion).where(Ubicacion.unidad_id == unidad.id)
    ) == 0
    assert cliente.get(f"/unidades/{unidad.id}", headers=headers).status_code == 404
