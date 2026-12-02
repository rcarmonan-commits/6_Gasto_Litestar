"""La API completa sobre SQLite, con las mismas migraciones que producción."""

from datetime import timedelta

from app.common.helpers.clock import today_in_colombia
from tests.api.conftest import ADMIN_PASSWORD, login

AYER = (today_in_colombia() - timedelta(days=1)).isoformat()
MANANA = (today_in_colombia() + timedelta(days=1)).isoformat()


def _gasto(**cambios):
    cuerpo = {
        "fecha": AYER,
        "valorTotalSinIVA": 100000,
        "tarifaIva": "GENERAL",
        "lugar": "Ferretería Central",
    }
    cuerpo.update(cambios)
    return cuerpo


# --- Autenticación ----------------------------------------------------------------


def test_salud_y_swagger_son_publicos(client):
    assert client.get("/health").json()["baseDeDatos"] == "UP"
    assert client.get("/docs").status_code == 200
    esquema = client.get("/docs/openapi.json").json()
    assert "BearerAuth" in esquema["components"]["securitySchemes"]


def test_sin_token_responde_401(client):
    respuesta = client.get("/api/v1/gastos")
    assert respuesta.status_code == 401
    assert respuesta.headers["www-authenticate"] == "Bearer"
    assert "Authorization" in respuesta.json()["mensaje"]


def test_token_basura_responde_401(client):
    assert client.get("/api/v1/gastos", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_login_no_devuelve_la_contrasena(client):
    cuerpo = client.post("/api/v1/auth/login", json={"usuario": "admin", "password": ADMIN_PASSWORD}).json()
    texto = str(cuerpo).lower()
    assert "password" not in texto and "hash" not in texto
    assert cuerpo["usuario"]["rol"] == "ADMIN"


def test_cinco_fallos_bloquean_con_429(client):
    for _ in range(5):
        assert (
            client.post("/api/v1/auth/login", json={"usuario": "admin", "password": "Mala2026x"}).status_code
            == 401
        )
    bloqueado = client.post("/api/v1/auth/login", json={"usuario": "admin", "password": ADMIN_PASSWORD})
    assert bloqueado.status_code == 429
    assert int(bloqueado.headers["retry-after"]) > 0


def test_registro_publico_y_perfil(client):
    nuevo = {"username": "ana.torres", "nombre": "Ana Torres", "email": "ana@x.com", "password": "Segura2026"}
    creado = client.post("/api/v1/auth/registro", json=nuevo)
    assert creado.status_code == 201
    assert creado.json()["rol"] == "MEMBER"
    assert client.post("/api/v1/auth/registro", json=nuevo).status_code == 409
    headers = login(client, "ana.torres", "Segura2026")
    perfil = client.put("/api/v1/auth/perfil", json={"nombre": "Ana M. Torres"}, headers=headers)
    assert perfil.json()["nombre"] == "Ana M. Torres"


def test_registro_no_acepta_campos_extra_como_el_rol(client):
    cuerpo = {
        "username": "pillo",
        "nombre": "Pillo",
        "email": "p@x.com",
        "password": "Segura2026",
        "rol": "ADMIN",
    }
    assert client.post("/api/v1/auth/registro", json=cuerpo).status_code == 400


# --- Usuarios ---------------------------------------------------------------------


def test_crud_de_usuarios_como_admin(client, admin_headers):
    nuevo = {
        "username": "pedro",
        "nombre": "Pedro Gómez",
        "email": "pedro@x.com",
        "password": "Revisor2026",
        "rol": "REVIEWER",
    }
    creado = client.post("/api/v1/usuarios", json=nuevo, headers=admin_headers)
    assert creado.status_code == 201
    user_id = creado.json()["id"]

    assert client.get(f"/api/v1/usuarios/{user_id}", headers=admin_headers).json()["rol"] == "REVIEWER"
    lista = client.get("/api/v1/usuarios?size=50", headers=admin_headers).json()
    assert lista["total"] >= 5

    editado = client.put(f"/api/v1/usuarios/{user_id}", json={"rol": "MEMBER"}, headers=admin_headers)
    assert editado.json()["rol"] == "MEMBER"

    assert client.delete(f"/api/v1/usuarios/{user_id}", headers=admin_headers).status_code == 204
    assert client.get(f"/api/v1/usuarios/{user_id}", headers=admin_headers).status_code == 404


def test_member_no_gestiona_usuarios(client, maria_headers):
    assert client.get("/api/v1/usuarios", headers=maria_headers).status_code == 403


def test_cuenta_con_gastos_no_se_elimina(client, admin_headers):
    usuarios = client.get("/api/v1/usuarios?size=50", headers=admin_headers).json()["items"]
    maria = next(u for u in usuarios if u["username"] == "maria.demo")
    respuesta = client.delete(f"/api/v1/usuarios/{maria['id']}", headers=admin_headers)
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "USER_HAS_GASTOS"


# --- Gastos -----------------------------------------------------------------------


def test_crud_de_gastos(client, maria_headers, admin_headers):
    creado = client.post("/api/v1/gastos", json=_gasto(), headers=maria_headers)
    assert creado.status_code == 201
    gasto = creado.json()
    assert (gasto["ivaTotal"], gasto["valorTotalConIVA"], gasto["nombreUsuario"]) == (
        19000.0,
        119000.0,
        "maria.demo",
    )

    leido = client.get(f"/api/v1/gastos/{gasto['id']}", headers=maria_headers).json()
    assert leido["lugar"] == "Ferretería Central"

    editado = client.put(
        f"/api/v1/gastos/{gasto['id']}",
        json=_gasto(valorTotalSinIVA=50000, ivaTotal=9500, valorTotalConIVA=59500, tarifaIva=None),
        headers=maria_headers,
    )
    assert editado.json()["valorTotalConIVA"] == 59500.0

    assert client.delete(f"/api/v1/gastos/{gasto['id']}", headers=maria_headers).status_code == 403
    assert client.delete(f"/api/v1/gastos/{gasto['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/api/v1/gastos/{gasto['id']}", headers=admin_headers).status_code == 404


def test_iva_descuadrado_responde_422(client, maria_headers):
    respuesta = client.post(
        "/api/v1/gastos",
        json=_gasto(tarifaIva=None, ivaTotal=19000, valorTotalConIVA=500000),
        headers=maria_headers,
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "IVA_INCONSISTENTE"


def test_fecha_futura_responde_422(client, maria_headers):
    assert client.post("/api/v1/gastos", json=_gasto(fecha=MANANA), headers=maria_headers).status_code == 422


def test_json_mal_formado_responde_400(client, maria_headers):
    respuesta = client.post(
        "/api/v1/gastos", json={"fecha": "no-es-fecha", "lugar": "x"}, headers=maria_headers
    )
    assert respuesta.status_code == 400
    assert respuesta.json()["detalles"]


def test_member_no_ve_gastos_ajenos(client, maria_headers, admin_headers):
    ajenos = client.get("/api/v1/gastos?nombreUsuario=carlos.demo", headers=admin_headers).json()["items"]
    respuesta = client.get(f"/api/v1/gastos/{ajenos[0]['id']}", headers=maria_headers)
    assert respuesta.status_code == 403
    propios = client.get("/api/v1/gastos?size=100", headers=maria_headers).json()["items"]
    assert {g["nombreUsuario"] for g in propios} == {"maria.demo"}


def test_revisor_lee_todo_pero_no_escribe(client, revisor_headers):
    assert client.get("/api/v1/gastos", headers=revisor_headers).json()["total"] >= 7
    assert client.post("/api/v1/gastos", json=_gasto(), headers=revisor_headers).status_code == 403


def test_filtros_del_listado(client, admin_headers):
    respuesta = client.get(
        "/api/v1/gastos?lugar=hotel&tarifaIva=GENERAL&montoMinimo=100000", headers=admin_headers
    ).json()
    assert respuesta["total"] == 1
    assert respuesta["items"][0]["lugar"] == "Hotel Caribe"


# --- Reportes, catálogos, eventos y seguridad --------------------------------------


def test_los_siete_reportes(client, revisor_headers):
    for nombre in ("iva", "lugares", "usuarios", "mensual", "top", "detalle", "roles"):
        respuesta = client.get(f"/api/v1/reportes/{nombre}", headers=revisor_headers)
        assert respuesta.status_code == 200, nombre
        assert respuesta.json()["nombre"] == nombre


def test_reporte_csv(client, admin_headers):
    respuesta = client.get("/api/v1/reportes/detalle?formato=csv", headers=admin_headers)
    assert respuesta.headers["content-type"].startswith("text/csv")
    assert "attachment" in respuesta.headers["content-disposition"]
    assert respuesta.text.startswith("﻿id;fecha")


def test_reportes_vedados_al_member(client, maria_headers):
    assert client.get("/api/v1/reportes/iva", headers=maria_headers).status_code == 403


def test_catalogos_publicos(client):
    tarifas = client.get("/api/v1/catalogos").json()["tarifasIva"]
    assert {t["codigo"]: t["porcentaje"] for t in tarifas} == {
        "GENERAL": 19.0,
        "REDUCIDA": 5.0,
        "EXENTA": 0.0,
    }


def test_eventos_registran_las_escrituras(client, admin_headers, maria_headers):
    client.post("/api/v1/gastos", json=_gasto(), headers=maria_headers)
    eventos = client.get("/api/v1/eventos", headers=admin_headers).json()
    assert eventos[0]["evento"] == "GastoCreated"
    assert client.get("/api/v1/eventos", headers=maria_headers).status_code == 403


def test_cabeceras_de_seguridad(client):
    cabeceras = client.get("/health").headers
    assert cabeceras["x-content-type-options"] == "nosniff"
    assert cabeceras["x-frame-options"] == "DENY"
    assert "default-src 'none'" in cabeceras["content-security-policy"]


def test_conversion_a_usd_informa_si_la_trm_no_esta(client, admin_headers):
    # En las pruebas el servicio externo está apagado: la API responde igual, sin romperse.
    respuesta = client.get("/api/v1/gastos/1/usd", headers=admin_headers).json()
    assert respuesta["trmDisponible"] is False


def test_eventos_de_seguridad_quedan_en_el_log(client, maria_headers, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="app.seguridad")
    client.post("/api/v1/auth/login", json={"usuario": "admin\nINFO falso", "password": "Mala2026x"})
    client.get("/api/v1/usuarios", headers=maria_headers)
    client.get("/api/v1/gastos")
    lineas = [r.getMessage() for r in caplog.records if r.name == "app.seguridad"]
    assert any(m.startswith("LOGIN_FALLIDO usuario=admin INFO falso") for m in lineas)
    assert any("ACCESO_RECHAZADO status=403" in m and "actor=maria.demo" in m for m in lineas)
    assert any("ACCESO_RECHAZADO status=401" in m for m in lineas)
    # Nada de lo registrado trae saltos de línea, contraseñas ni tokens.
    assert all("\n" not in m and "Mala2026x" not in m and "eyJ" not in m for m in lineas)
