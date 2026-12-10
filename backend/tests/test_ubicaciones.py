from conftest import crear_catalogo


def test_checador_solo_ve_unidades_de_su_ruta(cliente, sesion):
    catalogo = crear_catalogo(sesion, with_locations=True)
    login = cliente.post(
        "/auth/login", json={"email": "chec@test.example", "password": "password123"}
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Intenta explícitamente colarse en la ruta B: debe ser ignorado.
    respuesta = cliente.get(
        "/unidades/ubicaciones-actuales", params={"ruta_id": catalogo["ruta_b"].id}, headers=headers
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert len(datos) == 1
    assert datos[0]["numero"] == "Unidad 14"
    assert datos[0]["ruta_id"] == catalogo["ruta_a"].id
    assert datos[0]["velocidad_kmh"] == 35.5
    assert datos[0]["ignicion"] is True
    assert datos[0]["segundos_desde_reporte"] >= 0


def test_superadmin_ve_todas_y_puede_filtrar(cliente, sesion):
    catalogo = crear_catalogo(sesion, with_locations=True)
    login = cliente.post(
        "/auth/login", json={"email": "admin@test.example", "password": "password123"}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    todas = cliente.get("/unidades/ubicaciones-actuales", headers=headers)
    assert todas.status_code == 200
    assert len(todas.json()) == 2

    filtradas = cliente.get(
        "/unidades/ubicaciones-actuales",
        params={"ruta_id": catalogo["ruta_b"].id},
        headers=headers,
    )
    assert [u["numero"] for u in filtradas.json()] == ["Unidad 20"]


def test_sin_token_devuelve_401(cliente, sesion):
    crear_catalogo(sesion, with_locations=True)
    assert cliente.get("/unidades/ubicaciones-actuales").status_code == 401
