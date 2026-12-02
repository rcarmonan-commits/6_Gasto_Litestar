# Diagramas de arquitectura

GitHub dibuja estos diagramas directamente (Mermaid).

## Capas y dirección de las dependencias

```mermaid
flowchart LR
    subgraph EP["EntryPoints · REST v1"]
        MW["JwtAuthMiddleware"] --> G["Guards por rol"] --> C["Controllers"]
    end
    subgraph APP["Aplicación"]
        UC["Puertos de entrada<br/>XUseCase"] --> S["Servicios<br/>XService"]
    end
    subgraph DOM["Dominio"]
        M["Gasto · User<br/>Value Objects · Reglas"]
        PO["Puertos de salida"]
    end
    subgraph AD["Adaptadores de salida"]
        DB["MySQL / SQLite"]
        SEC["bcrypt · JWT"]
        EXT["REST TRM datos.gov.co"]
        INF["Caché · Cola · Correo"]
    end
    C --> UC
    S --> M
    S --> PO
    DB -. implementa .-> PO
    SEC -. implementa .-> PO
    EXT -. implementa .-> PO
    INF -. implementa .-> PO
```

## Recorrido de `POST /api/v1/gastos`

```mermaid
sequenceDiagram
    actor Cliente
    participant MW as JwtAuthMiddleware
    participant GD as Guard (ADMIN/MEMBER)
    participant CT as GastoController
    participant SV as CreateGastoService
    participant DM as Gasto (dominio)
    participant AD as GastoPersistenceAdapter
    participant BD as MariaDB

    Cliente->>MW: POST /api/v1/gastos + Bearer JWT
    MW->>MW: valida firma, vencimiento y cuenta activa
    alt token ausente o inválido
        MW-->>Cliente: 401
    end
    MW->>GD: actor en request.user
    alt rol REVIEWER
        GD-->>Cliente: 403
    end
    GD->>CT: continúa
    CT->>SV: CreateGastoCommand
    SV->>DM: Gasto.register(...)
    DM->>DM: liquida el IVA y verifica base + IVA = total
    alt no cuadra
        DM-->>Cliente: 422 IVA_INCONSISTENTE
    end
    SV->>AD: SaveGastoPort.save(gasto)
    AD->>BD: INSERT parametrizado
    SV->>SV: invalida caché y publica GastoCreated
    SV-->>CT: GastoResponse
    CT-->>Cliente: 201 + JSON
```

## Modelo de datos

```mermaid
erDiagram
    ls_usuarios ||--o{ ls_gastos : "registra"
    ls_usuarios {
        BIGINT id PK
        VARCHAR username UK "inmutable"
        VARCHAR nombre
        VARCHAR email UK
        VARCHAR password_hash "bcrypt"
        VARCHAR rol "ADMIN | MEMBER | REVIEWER"
        VARCHAR estado "ACTIVE | INACTIVE"
        DATETIME creado_en
        DATETIME actualizado_en
    }
    ls_gastos {
        BIGINT id PK
        DATE fecha
        DECIMAL valor_total_sin_iva "mayor que 0"
        DECIMAL iva_total "mayor o igual a 0"
        DECIMAL valor_total_con_iva "CHECK base + IVA"
        VARCHAR tarifa_iva "GENERAL | REDUCIDA | EXENTA | null"
        VARCHAR nombre_usuario FK "RESTRICT"
        VARCHAR lugar
        VARCHAR descripcion
        DATETIME creado_en
        DATETIME actualizado_en
    }
```
