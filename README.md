# API de Gastos (#6) — Backend web con Litestar y arquitectura hexagonal

Backend REST del **Ejercicio N.º 6 — Entidad `Gasto`**, construido con **Litestar (Python)**,
autenticación **JWT**, permisos por rol y persistencia en **MariaDB/MySQL**. Se ejecuta igual
con Docker, sin Docker y en la nube.

---

## Datos de la actividad

| Campo | Detalle |
|---|---|
| **Universidad** | Universidad de Cartagena |
| **Programa** | Ingeniería de Software |
| **Asignatura** | Desarrollo Web |
| **Actividad** | Experimentar el desarrollo de backend con el framework de tu preferencia |
| **Estudiante** | Rosary Elyn Carmona Navarro |
| **Ejercicio asignado** | **N.º 6 — Entidad `Gasto`** |
| **Atributos** | `fecha`, `valorTotalSinIVA`, `ivaTotal`, `valorTotalConIVA`, `nombreUsuario`, `lugar`, `descripcion` |
| **Framework** | Litestar 2.25 (Python 3.12+) |
| **Base de datos** | MariaDB 11.4 en Alwaysdata (producción) · SQLite (local sin Docker) |
| **Despliegue** | Render, runtime Docker |
| **Documentación** | Swagger UI en `/docs` · esquema OpenAPI en `/docs/openapi.json` |
| **Pruebas** | Colección Postman en [`postman/`](postman/Ejercicio6_Gasto_Litestar.postman_collection.json) |

> Las credenciales del administrador de prueba **no están en este repositorio**: se entregan
> solo en el PDF de la actividad. Las cuentas que aparecen más abajo son de los modos locales.

---

## Tabla de contenidos

1. [Arquitectura hexagonal](#1-arquitectura-hexagonal)
2. [Principios SOLID aplicados](#2-principios-solid-aplicados)
3. [El agregado Gasto y sus reglas](#3-el-agregado-gasto-y-sus-reglas)
4. [Autenticación y permisos](#4-autenticación-y-permisos)
5. [API REST v1](#5-api-rest-v1)
6. [Reportes analíticos](#6-reportes-analíticos)
7. [Seguridad aplicada](#7-seguridad-aplicada)
8. [Ejecución: Docker, sin Docker y nube](#8-ejecución-docker-sin-docker-y-nube)
9. [Pruebas](#9-pruebas)
10. [Despliegue e integración continua](#10-despliegue-e-integración-continua)
11. [Base de datos compartida](#11-base-de-datos-compartida)
12. [Variables de entorno](#12-variables-de-entorno)

---

## 1. Arquitectura hexagonal

La dependencia apunta **siempre hacia adentro**. El dominio no importa nada de Litestar, de
SQLAlchemy ni de HTTP: se puede probar sin servidor y sin base de datos.

```
EntryPoint (REST v1)  ->  Puerto de entrada (UseCase)  ->  Servicio  ->  Dominio
                                                              |
                                                              v
                                    Puerto de salida  <-  Adaptador (MySQL, JWT, TRM...)
```

Un controlador llama a un caso de uso; el caso de uso trabaja con el dominio y usa un puerto
de salida; el adaptador implementa ese puerto con la tecnología elegida. Los diagramas están
en [`docs/arquitectura.md`](docs/arquitectura.md).

```
app/
├── domain/                         Reglas del caso. Cero dependencias externas
│   ├── constants/                  IvaRate, UserRole, UserStatus, límites del negocio
│   ├── exceptions/                 Familias: valor inválido, no existe, conflicto, acceso, autenticación
│   ├── value_objects/              GastoAmount, GastoDate, GastoPlace, Username, EmailAddress, Actor...
│   ├── models/                     Gasto (agregado), User, criterios de búsqueda, página
│   ├── events/                     GastoCreated, UserCreated... (eventos de dominio)
│   └── ports/output/               Puertos de salida segregados (persistencia, hash, JWT, caché, cola, correo, TRM)
├── application/
│   ├── dto/command/                CreateGastoCommand, UpdateUserCommand...
│   ├── dto/queries/                GetAllGastosQuery, IvaReportQuery...
│   ├── dto/request/                LoginRequest, AuthenticateRequest
│   ├── dto/response/               GastoResponse, UserResponse, ReportResponse...
│   ├── mappers/                    Dominio <-> DTO de aplicación
│   ├── ports/input/                CreateGastoUseCase, LoginUseCase... (uno por operación)
│   └── services/                   CreateGastoService, LoginService... (implementan los UseCase)
├── adapters/output/
│   ├── persistence/sql/mysql/      config · entities · dto/request · dto/response · mapper · adapter
│   ├── persistence/memory/         Mismos puertos en memoria (pruebas)
│   ├── rest/datos_gov_trm/         Servicio externo de la TRM: config · dto · mapper · adapter
│   ├── security/                   BcryptPasswordHasherAdapter, JwtTokenProviderAdapter
│   ├── cache/  queue/  email/      Caché con TTL, cola de eventos, pasarela HTTPS de correo
├── entrypoints/rest/v1/
│   ├── controllers/                AuthController, UserController, GastoController, ReportController...
│   ├── dto/request  dto/response   Cuerpos JSON con los nombres exactos del ejercicio
│   ├── mappers/                    HTTP <-> aplicación; exportador CSV
│   ├── security/                   JwtAuthMiddleware, guards por rol, límite de intentos, cabeceras
│   ├── errors/                     Excepción del dominio -> código HTTP
│   └── swagger/                    Configuración OpenAPI
├── common/                         helpers (dinero, reloj, URL segura) y formatos de fecha
├── config/                         settings (variables de entorno), container (composition root), bootstrap
└── main.py                         create_app()
```

### Recorrido de una operación: `POST /api/v1/gastos`

| Paso | Archivo | Qué hace |
|---|---|---|
| 1 | [`security/jwt_auth_middleware.py`](app/entrypoints/rest/v1/security/jwt_auth_middleware.py) | **Valida el JWT** y deja el actor en `request.user` |
| 2 | [`security/guards.py`](app/entrypoints/rest/v1/security/guards.py) | **Permiso por rol**: ADMIN o MEMBER |
| 3 | [`controllers/gasto_controller.py`](app/entrypoints/rest/v1/controllers/gasto_controller.py) | Traduce el JSON a `CreateGastoCommand` |
| 4 | [`services/create_gasto_service.py`](app/application/services/create_gasto_service.py) | Caso de uso: orquesta, no decide reglas |
| 5 | [`domain/models/gasto.py`](app/domain/models/gasto.py) | **Reglas del caso**: liquida y cuadra el IVA, permisos por dueño |
| 6 | [`adapter/gasto_persistence_adapter.py`](app/adapters/output/persistence/sql/mysql/adapter/gasto_persistence_adapter.py) | Implementa el puerto de salida y guarda en MySQL |

---

## 2. Principios SOLID aplicados

| Principio | Dónde se ve |
|---|---|
| **S** — Responsabilidad única | Un servicio por operación (`CreateGastoService`, `DeleteUserService`...). El controlador solo traduce HTTP |
| **O** — Abierto/cerrado | El correo de bienvenida se suscribe al evento `UserCreated`; ningún servicio de cuentas cambió para agregarlo |
| **L** — Sustitución de Liskov | `InMemoryGastoAdapter` y `GastoPersistenceAdapter` cumplen los mismos puertos: las pruebas cambian uno por otro sin tocar servicios |
| **I** — Segregación de interfaces | Puertos de salida pequeños: `SaveGastoPort`, `GetGastoByIdPort`, `SearchGastosPort`, `DeleteGastoPort`... cada servicio pide solo lo que usa |
| **D** — Inversión de dependencias | Los servicios reciben puertos (abstracciones); [`config/container.py`](app/config/container.py) es el único lugar que conoce las clases concretas |

---

## 3. El agregado Gasto y sus reglas

`Gasto` es un **modelo rico**: la regla se aplica al construirlo, así que no puede existir en
memoria un gasto descuadrado.

```
valorTotalSinIVA + ivaTotal = valorTotalConIVA   (± medio centavo)
```

| Regla | Respuesta si se rompe |
|---|---|
| Base + IVA debe dar el total | **422** `IVA_INCONSISTENTE` |
| Solo tarifas legales: `GENERAL` 19 %, `REDUCIDA` 5 %, `EXENTA` 0 % | 422 |
| El IVA no puede superar el 19 % de la base | 422 |
| La base es mayor que cero; ningún importe es negativo | 422 |
| La fecha no puede ser futura (hora de Colombia) ni anterior a 2000 | 422 |
| El lugar tiene entre 3 y 120 caracteres; la descripción, hasta 500 | 422 |
| El gasto pertenece a una cuenta que existe y está activa | 422 |
| Importes en `Decimal`, dos decimales, redondeo mitad hacia arriba | — |

**Dos formas de enviar los importes.** Con `tarifaIva`, el dominio liquida el IVA y el total.
Sin tarifa, se envían los tres valores y el dominio verifica que cuadren.

**Relación con Usuario.** `nombreUsuario` guarda el **identificador de la cuenta** (el
`username`, que es inmutable). En la base es una llave foránea con `RESTRICT`: una cuenta con
gastos no se puede borrar (409); se desactiva y conserva su historial.

---

## 4. Autenticación y permisos

1. `POST /api/v1/auth/login` con `usuario` (o correo) y `password` devuelve `accessToken`.
2. Las rutas protegidas exigen la cabecera `Authorization: Bearer <token>`.
3. El token es un JWT HS256 que vence en 60 minutos. En cada petición se vuelve a leer la
   cuenta: si la desactivaron o le cambiaron el rol, el token viejo deja de servir.

Los permisos se aplican en **dos barreras**: guards por rol en las rutas y reglas finas en el
dominio (`Actor`, `Gasto.ensure_modifiable_by`).

| Operación | ADMIN | MEMBER | REVIEWER |
|---|:-:|:-:|:-:|
| Gestionar cuentas (CRUD de usuarios) | ✅ | ❌ 403 | ❌ 403 |
| Ver y editar su propio perfil | ✅ | ✅ | ✅ |
| Registrar gastos | ✅ a cualquier cuenta | ✅ solo a la suya | ❌ 403 |
| Ver gastos | todos | solo los suyos | todos |
| Modificar gastos | todos | solo los suyos | ❌ 403 |
| Eliminar gastos | ✅ | ❌ 403 | ❌ 403 |
| Reportes | ✅ | ❌ 403 | ✅ |
| Bitácora de eventos | ✅ | ❌ 403 | ❌ 403 |

Reglas de cuentas: el registro público siempre crea `MEMBER`; nadie se borra ni se cambia el
rol a sí mismo; el sistema nunca se queda sin un administrador activo (409).

---

## 5. API REST v1

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Público | Obtiene el JWT |
| `POST` | `/api/v1/auth/registro` | Público | Crea una cuenta MEMBER |
| `GET` `PUT` | `/api/v1/auth/perfil` | Autenticado | Perfil propio |
| `GET` `POST` | `/api/v1/usuarios` | ADMIN | Listar / crear cuentas |
| `GET` `PUT` `DELETE` | `/api/v1/usuarios/{id}` | ADMIN | Consultar / modificar / eliminar |
| `GET` | `/api/v1/gastos` | Autenticado | Listado paginado con 8 filtros |
| `POST` | `/api/v1/gastos` | ADMIN, MEMBER | Registrar |
| `GET` | `/api/v1/gastos/{id}` | Dueño, ADMIN, REVIEWER | Consultar |
| `PUT` | `/api/v1/gastos/{id}` | Dueño (MEMBER), ADMIN | Modificar |
| `DELETE` | `/api/v1/gastos/{id}` | ADMIN | Eliminar |
| `GET` | `/api/v1/gastos/{id}/usd` | Dueño, ADMIN, REVIEWER | Valor en dólares a la TRM del día (servicio externo) |
| `GET` | `/api/v1/reportes/...` | ADMIN, REVIEWER | Siete reportes |
| `GET` | `/api/v1/catalogos` | Público | Tarifas, roles y estados válidos |
| `GET` | `/api/v1/eventos` | ADMIN | Eventos de dominio recientes |
| `GET` | `/health` | Público | Estado del servicio y de la base |

**Filtros del listado** (todos opcionales y combinables): `nombreUsuario`, `fechaDesde`,
`fechaHasta`, `lugar`, `tarifaIva`, `montoMinimo`, `montoMaximo`, `texto`, más `page` y `size`.

### Ejemplo

```bash
curl -X POST "$URL/api/v1/gastos" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"fecha":"2026-11-20","valorTotalSinIVA":100000,"tarifaIva":"GENERAL","lugar":"Ferretería El Constructor"}'
```

```json
{
  "id": 8, "fecha": "2026-11-20",
  "valorTotalSinIVA": 100000.0, "ivaTotal": 19000.0, "valorTotalConIVA": 119000.0,
  "nombreUsuario": "maria.demo", "lugar": "Ferretería El Constructor", "descripcion": null,
  "tarifaIva": "GENERAL", "tarifaEfectiva": 19.0,
  "creadoEn": "2026-11-28T15:04:11Z", "actualizadoEn": "2026-11-28T15:04:11Z"
}
```

### Códigos de respuesta

`200` correcto · `201` creado · `204` eliminado · `400` formato inválido · `401` sin token o
token inválido · `403` rol insuficiente · `404` no existe · `409` conflicto · `422` regla del
negocio · `429` demasiados intentos de login. Todos los errores tienen el mismo formato:

```json
{"status": 422, "error": "Unprocessable Content", "codigo": "IVA_INCONSISTENTE",
 "mensaje": "Los totales no cuadran: ...", "ruta": "/api/v1/gastos", "fecha": "2026-11-28T15:04:11Z"}
```

---

## 6. Reportes analíticos

Siete proyecciones de solo lectura (lado Q de CQRS). **Cada una tiene sus propios filtros**.
Todas parten de una sola lectura de la base guardada en caché 60 segundos; cualquier escritura
la invalida. Con `?formato=csv` se descargan como CSV.

| # | Ruta | Filtros | CSV |
|---|---|---|:-:|
| 1 | `/api/v1/reportes/iva` | `desde`, `hasta`, `tarifaIva` | ✅ |
| 2 | `/api/v1/reportes/lugares` | `lugar`, `desde`, `hasta` | ✅ |
| 3 | `/api/v1/reportes/usuarios` | `nombreUsuario`, `montoMinimo`, `montoMaximo` | ✅ |
| 4 | `/api/v1/reportes/mensual` | `desde`, `hasta` | ✅ |
| 5 | `/api/v1/reportes/top` | `limite`, `lugar` | — |
| 6 | `/api/v1/reportes/detalle` | los 8 criterios combinados | ✅ |
| 7 | `/api/v1/reportes/roles` | — | — |

---

## 7. Seguridad aplicada

Cubre las diez categorías del **OWASP Top 10 (2021)**:

| Amenaza (OWASP) | Mitigación |
|---|---|
| **A01** Control de acceso roto | Guards por rol en las rutas + reglas de dueño en el dominio; el token se revalida contra la cuenta en cada petición |
| **A02** Fallos criptográficos | Contraseñas con **bcrypt** (sal por hash); JWT HS256 con clave de 32 bytes o más, solo por variable de entorno; HSTS en producción |
| **A03** Inyección | SQL siempre parametrizado (SQLAlchemy); `LIKE` con escape automático de `%` y `_`; DTO con `extra="forbid"` (no se cuela un campo `rol` en el registro) |
| **A04** Diseño inseguro | Reglas en el dominio con dos barreras de permisos; el registro público nunca crea administradores; nunca se pierde el último administrador |
| **A05** Mala configuración | CSP, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`; cuerpo máximo de 1 MB; contenedor sin root; en producción se niega a arrancar sin `JWT_SECRET` o con SQLite |
| **A06** Componentes vulnerables | Dependencias con versión fija y **`pip-audit`** en cada push del CI (hoy: 0 vulnerabilidades conocidas) |
| **A07** Fallos de identificación | 5 intentos fallidos por origen en 15 minutos → **429** con `Retry-After`; mismo mensaje para usuario o clave errados; tiempo de respuesta igual aunque la cuenta no exista; tokens con vencimiento |
| **A08** Integridad de software y datos | JWT firmado con algoritmo fijo (rechaza `alg: none`); `CHECK` del IVA y llave foránea en la base; despliegue solo desde `main` con CI |
| **A09** Registro y monitoreo | Log `app.seguridad` de logins fallidos, bloqueos y accesos rechazados (401/403) con origen y cuenta; sin contraseñas ni tokens y limpio de saltos de línea (anti log injection); bitácora de eventos de dominio |
| **A10** SSRF | Las llamadas salientes solo aceptan `https` hacia IP públicas y no siguen redirecciones |
| Inyección CSV | Celdas que empiezan por `=`, `+`, `-`, `@`, tabulador o retorno se neutralizan con apóstrofo |
| Fuga de datos | Ninguna respuesta incluye la contraseña ni su hash; los errores 500 no muestran trazas |

---

## 8. Ejecución: Docker, sin Docker y nube

Los tres caminos usan **las mismas migraciones** y llegan al mismo sistema: base creada,
administrador, cuentas y gastos de demostración, y Swagger en `/docs`.

### Sin Docker (solo Python 3.12+)

```powershell
.\arrancar.ps1            # Windows (o doble clic en arrancar.cmd)
```
```bash
./arrancar.sh             # Linux, macOS o Git Bash
```

Crea el entorno virtual, instala dependencias, migra una base SQLite en `data/gastos.db` y
arranca en `http://localhost:8000/docs`. Si el puerto está ocupado, usa el siguiente.

### Con Docker (API + MariaDB 11.4)

```bash
docker compose up --build       # o: .\arrancar.ps1 -Modo docker
```

### Nube

Cualquier proveedor que ejecute contenedores: se construye el `Dockerfile` y se configuran
las [variables de entorno](#12-variables-de-entorno). En Render está declarado en
[`render.yaml`](render.yaml).

**Cuentas de los modos locales** (solo para tu equipo): `admin` / `AdminLocal2026` y
`maria.demo`, `carlos.demo`, `revisor.demo` / `DemoLocal2026`.

---

## 9. Pruebas

```bash
.\arrancar.ps1 -Modo pruebas    # o: ./arrancar.sh pruebas
```

**106 pruebas**, sin avisos de obsolescencia:

| Capa | Qué verifica |
|---|---|
| Dominio | Regla del IVA (tarifas, redondeo, tolerancia, tope del 19 %), fechas, objetos de valor, permisos por dueño y por rol |
| Aplicación | Casos de uso con adaptadores en memoria: dueño del gasto, roles, último administrador, cuenta con gastos, token de cuenta inactiva, caché que se invalida |
| Adaptadores | Caché con TTL, cola con tope, SSRF (`file://`, `127.0.0.1`, `169.254.169.254`), mapper de la TRM, inyección CSV |
| API | La aplicación real sobre SQLite **con las migraciones de producción**: 401, 403, 404, 409, 422, 429, CRUD completo, reportes, CSV, cabeceras |

La colección Postman tiene **39 peticiones con pruebas automáticas** que guardan los tokens
solas. Configura `baseUrl` y las credenciales del administrador en las variables de la
colección y ejecútala completa con el Runner.

---

## 10. Despliegue e integración continua

**Render** construye el `Dockerfile` (imagen de dos etapas, usuario sin privilegios, health
check) y redespliega en cada push a `main`. Al arrancar, la aplicación aplica las migraciones
pendientes y crea el administrador desde las variables de entorno si no existe.

**GitHub Actions** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) automatiza la
integración y el despliegue en cada push:

| Job | Qué hace |
|---|---|
| Estilo y pruebas | `ruff` y las 106 pruebas de `pytest` |
| Migraciones en MariaDB | Suben, bajan y vuelven a subir contra un **MariaDB 11.4 real**; luego arranca la API contra esa base, inicia sesión y registra un gasto |
| Dependencias (OWASP A06) | `pip-audit` contra la base de vulnerabilidades de PyPI |
| Docker Compose | `docker compose up --build` levanta API + MariaDB como en local y se prueban `/health`, el 401, el login, la creación de un gasto y el 422 del IVA |
| Despliegue continuo | Solo en `main` y si todo lo anterior pasó: ordena el despliegue en Render (webhook `RENDER_DEPLOY_HOOK_URL`) y verifica en línea `/health`, `/docs` y el 401 |

### Ramas

Siguen la convención del repositorio original del curso; cada una se cerró con merge a `main`:
`feature/domain-layer-components`, `feature/application-layer-components`,
`feature/infrastructure-layer-components`, `feature/litestar-rest-migration`,
`security/owasp-hardening`, `chore/litestar-build-setup`, `chore/ci-cd-github-actions` y
`docs/diagramas-arquitectura`.

> El plan gratis de Render se duerme tras 15 minutos sin tráfico: la primera petición puede
> tardar hasta un minuto mientras despierta.

---

## 11. Base de datos compartida

La instancia MariaDB de Alwaysdata la comparten los ejercicios del curso. Por eso:

1. **Todas las tablas de este proyecto llevan el prefijo `ls_`** (`ls_usuarios`, `ls_gastos`)
   y la tabla de versiones de Alembic es propia (`ls_alembic_version`). No hay forma de chocar
   con `usuarios`, `gastos` o `users` de los otros proyectos.
2. **Las migraciones solo crean tablas propias.** La de bajada solo retira las suyas.
3. La regla del IVA también queda como `CHECK` en la tabla, como última barrera.

Las migraciones se probaron contra la MariaDB 11.4 real (subir, bajar y volver a subir).

---

## 12. Variables de entorno

| Variable | Obligatoria | Descripción |
|---|:-:|---|
| `APP_ENV` | — | `local` o `production` |
| `DATABASE_URL` | En nube | `mysql+pymysql://usuario:clave@host:3306/base`. Sin ella: SQLite local |
| `JWT_SECRET` | En nube | 32 caracteres o más. En local se genera uno por arranque |
| `JWT_EXPIRES_MINUTES` | — | Vigencia del token (60) |
| `ADMIN_USERNAME` `ADMIN_EMAIL` `ADMIN_PASSWORD` | — | Administrador que se crea al arrancar si no existe |
| `SEED_DEMO` `DEMO_PASSWORD` | — | Cuentas y gastos de demostración |
| `TRUST_PROXY_HEADERS` | — | `true` detrás de un proxy como el de Render |
| `TRM_ENABLED` `TRM_URL` | — | Servicio externo de la TRM (datos.gov.co) |
| `EMAIL_GATEWAY_URL` `EMAIL_GATEWAY_KEY` | — | Pasarela HTTPS de correo; sin ella el correo va al log |

Plantilla en [`.env.ejemplo`](.env.ejemplo). El `.env` real nunca se sube al repositorio.
