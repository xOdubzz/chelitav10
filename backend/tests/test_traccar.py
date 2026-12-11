"""Pruebas de la integración con la API administrativa de Traccar."""

import app.services.traccar as traccar


class _Respuesta:
    def __init__(self, status_code: int, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = ""

    def json(self):
        return self._payload


class _ClienteFalso:
    def __init__(self, llamadas, dispositivos):
        self.llamadas = llamadas
        self.dispositivos = dispositivos

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def request(self, method, url, params=None, headers=None, json=None):
        metodo = method.lower()
        if metodo == "get":
            self.llamadas.append(("get", url, params))
            return _Respuesta(200, self.dispositivos)
        if metodo == "post":
            self.llamadas.append(("post", url, json))
            return _Respuesta(200, {})
        if metodo == "delete":
            self.llamadas.append(("delete", url, None))
            return _Respuesta(204, {})
        raise AssertionError(f"método inesperado: {method}")


def _preparar(monkeypatch, dispositivos):
    llamadas = []
    monkeypatch.setattr(traccar.settings, "traccar_admin_token", "token-de-prueba")
    monkeypatch.setattr(
        traccar.httpx, "Client", lambda *a, **kw: _ClienteFalso(llamadas, dispositivos)
    )
    return llamadas


def test_sincronizar_crea_dispositivo_y_usa_all_true(monkeypatch):
    llamadas = _preparar(monkeypatch, [])

    traccar.sincronizar_dispositivo("123456789012345", "Unidad 14")

    # `all=true` evita el desbordamiento de ID del token de servicio en Traccar 6.18.
    assert llamadas[0] == ("get", "/api/devices", {"all": "true"})
    assert llamadas[1] == (
        "post",
        "/api/devices",
        {"name": "Unidad 14", "uniqueId": "123456789012345"},
    )


def test_sincronizar_no_duplica_dispositivo_existente(monkeypatch):
    llamadas = _preparar(monkeypatch, [{"uniqueId": "123456789012345"}])

    traccar.sincronizar_dispositivo("123456789012345", "Unidad 14")

    assert len(llamadas) == 1
    assert llamadas[0][0] == "get"
