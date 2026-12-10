from conftest import crear_catalogo


def token_de(cliente, email: str) -> str:
    respuesta = cliente.post(
        "/auth/login", json={"email": email, "password": "password123"}
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["access_token"]


def test_login_emite_token_y_cookies(cliente, sesion):
    crear_catalogo(sesion)
    respuesta = cliente.post(
        "/auth/login",
        json={"email": "admin@test.example", "password": "password123"},
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["expires_in"] > 0
    assert "access_token" in respuesta.cookies
    assert "csrf_token" in respuesta.cookies

    yo = cliente.get("/auth/me")
    assert yo.status_code == 200
    assert yo.json()["rol"] == "superadmin"


def test_login_contrasena_incorrecta(cliente, sesion):
    crear_catalogo(sesion)
    respuesta = cliente.post(
        "/auth/login", json={"email": "admin@test.example", "password": "mala"}
    )
    assert respuesta.status_code == 401


def test_checador_no_puede_crear_rutas(cliente, sesion):
    crear_catalogo(sesion)
    token = token_de(cliente, "chec@test.example")
    respuesta = cliente.post(
        "/rutas", json={"nombre": "Ruta C"}, headers={"Authorization": f"Bearer {token}"}
    )
    assert respuesta.status_code == 403


def test_superadmin_crea_catalogo_y_valida_imei(cliente, sesion):
    crear_catalogo(sesion)
    token = token_de(cliente, "admin@test.example")
    headers = {"Authorization": f"Bearer {token}"}

    ruta = cliente.post("/rutas", json={"nombre": "Ruta C"}, headers=headers)
    assert ruta.status_code == 201

    invalida = cliente.post(
        "/unidades",
        json={"numero": "Unidad 99", "imei": "12345", "ruta_id": ruta.json()["id"]},
        headers=headers,
    )
    assert invalida.status_code == 422

    creada = cliente.post(
        "/unidades",
        json={
            "numero": "Unidad 99",
            "imei": "111222333444555",
            "ruta_id": ruta.json()["id"],
        },
        headers=headers,
    )
    assert creada.status_code == 201
    assert creada.json()["activa"] is True
