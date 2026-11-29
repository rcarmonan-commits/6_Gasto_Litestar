"""Documentación Swagger / OpenAPI.

Litestar genera el esquema leyendo los controladores y los DTO, así que la
documentación no se desincroniza del código. Swagger UI queda en /docs.
"""

from litestar.openapi import OpenAPIConfig
from litestar.openapi.plugins import SwaggerRenderPlugin
from litestar.openapi.spec import Components, SecurityScheme, Tag

DESCRIPCION = """
API REST del **Ejercicio N.º 6 — Entidad Gasto**, con arquitectura hexagonal.

## Cómo enviar el JWT
1. Llama a `POST /api/v1/auth/login` con tu usuario (o correo) y contraseña.
2. Copia el valor de `accessToken` de la respuesta.
3. Pulsa **Authorize** (arriba a la derecha), pega el token y confirma.
   Swagger enviará la cabecera `Authorization: Bearer <token>` en cada petición.

Fuera de Swagger, envía la cabecera tú mismo:
`Authorization: Bearer eyJhbGciOiJIUzI1NiIs...`

## Roles
| Rol | Puede |
|---|---|
| `ADMIN` | Gestionar cuentas, ver y modificar todos los gastos, eliminar, ver reportes y eventos |
| `MEMBER` | Registrar, ver y modificar **solo sus propios** gastos; editar su perfil |
| `REVIEWER` | Ver todos los gastos y los reportes, sin modificar nada |

## Regla del caso
`valorTotalSinIVA + ivaTotal = valorTotalConIVA`. Si no cuadra, la API responde **422**.
Envía `tarifaIva` (GENERAL 19 %, REDUCIDA 5 %, EXENTA 0 %) y el sistema liquida el IVA.

## Códigos
`200` correcto · `201` creado · `204` eliminado · `400` formato inválido · `401` sin token o token
inválido · `403` rol insuficiente · `404` no existe · `409` conflicto · `422` regla de negocio ·
`429` demasiados intentos de login
"""

BEARER_SCHEME = "BearerAuth"
SECURITY = [{BEARER_SCHEME: []}]


def build_openapi_config(title: str, version: str) -> OpenAPIConfig:
    return OpenAPIConfig(
        title=title,
        version=version,
        description=DESCRIPCION,
        path="/docs",
        render_plugins=[SwaggerRenderPlugin(path="/")],
        use_handler_docstrings=True,
        components=Components(
            security_schemes={
                BEARER_SCHEME: SecurityScheme(
                    type="http",
                    scheme="bearer",
                    bearer_format="JWT",
                    description="Token obtenido en POST /api/v1/auth/login",
                )
            }
        ),
        tags=[
            Tag(name="Autenticación", description="Inicio de sesión, registro y perfil propio"),
            Tag(name="Usuarios", description="Gestión de cuentas (solo ADMIN)"),
            Tag(name="Gastos", description="CRUD de la entidad del Ejercicio 6"),
            Tag(name="Reportes", description="Siete proyecciones con filtros propios y CSV"),
            Tag(name="Catálogos", description="Valores válidos de los campos cerrados"),
            Tag(name="Auditoría", description="Eventos de dominio recientes"),
            Tag(name="Salud", description="Estado del servicio"),
        ],
    )
