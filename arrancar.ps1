<#
  Arranque con una sola orden en Windows (PowerShell 5.1 o 7).

    .\arrancar.ps1                 -> sin Docker: Python + SQLite (data\gastos.db)
    .\arrancar.ps1 -Modo docker    -> Docker: API + MariaDB 11 (docker compose)
    .\arrancar.ps1 -Modo pruebas   -> ejecuta la suite de pruebas

  El script revisa lo que necesita, lo instala en el entorno virtual del proyecto y,
  si falta algo del sistema, dice la orden exacta para instalarlo. No cambia nada
  fuera de esta carpeta.
#>
param(
    [ValidateSet("local", "docker", "pruebas")]
    [string]$Modo = "local",
    [int]$Puerto = 8000
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

function Write-Paso([string]$texto) { Write-Host ""; Write-Host "==> $texto" -ForegroundColor Cyan }
function Stop-ConError([string]$texto) { Write-Host ""; Write-Host "ERROR: $texto" -ForegroundColor Red; exit 1 }

function Find-Python {
    # Busca un Python 3.12 o posterior que sea una version estable (no alfa ni beta).
    $candidatos = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in @("3.13", "3.12", "3.14")) { $candidatos += ,@("py", "-$v") }
    }
    foreach ($exe in @("python", "python3")) {
        if (Get-Command $exe -ErrorAction SilentlyContinue) { $candidatos += ,@($exe) }
    }
    foreach ($c in $candidatos) {
        try {
            $args2 = @()
            if ($c.Count -gt 1) { $args2 = $c[1..($c.Count - 1)] }
            $salida = & $c[0] @args2 -c "import sys; print(sys.version_info >= (3,12) and sys.version_info.releaselevel == 'final')" 2>$null
            if ($salida -eq "True") { return ,$c }
        } catch { }
    }
    return $null
}

function Test-PuertoLibre([int]$p) {
    $ocupado = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
    return ($null -eq $ocupado)
}

if ($Modo -eq "docker") {
    Write-Paso "Modo Docker: API + MariaDB"
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Stop-ConError "No se encontro Docker. Instalalo con: winget install Docker.DockerDesktop"
    }
    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-ConError "Docker esta instalado pero apagado. Abre Docker Desktop, espera a que diga 'Engine running' y repite."
    }
    Write-Host "Primera vez: descarga imagenes (unos minutos). Luego arranca en segundos."
    Write-Host "Cuando aparezca 'API lista', abre http://localhost:8000/docs"
    Write-Host "Cuentas locales: admin / AdminLocal2026  y  maria.demo / DemoLocal2026"
    docker compose up --build
    exit $LASTEXITCODE
}

Write-Paso "Buscando Python 3.12 o posterior"
$python = Find-Python
if ($null -eq $python) {
    Stop-ConError "No hay Python 3.12+ estable. Instalalo con: winget install Python.Python.3.13  (luego abre otra consola)"
}
$pyArgs = @()
if ($python.Count -gt 1) { $pyArgs = $python[1..($python.Count - 1)] }
Write-Host ("Usando: " + ($python -join " "))

$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Paso "Creando el entorno virtual .venv"
    & $python[0] @pyArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { Stop-ConError "No se pudo crear el entorno virtual" }
}

$requisitos = "requirements.txt"
if ($Modo -eq "pruebas") { $requisitos = "requirements-dev.txt" }
$marca = Join-Path $PSScriptRoot (".venv\.instalado-" + $Modo)
$huella = (Get-FileHash requirements.txt).Hash + (Get-FileHash requirements-dev.txt).Hash
$previa = ""
if (Test-Path $marca) { $previa = Get-Content $marca -Raw }
if ($previa.Trim() -ne $huella) {
    Write-Paso "Instalando dependencias ($requisitos)"
    & $venvPy -m pip install --disable-pip-version-check -q -r $requisitos
    if ($LASTEXITCODE -ne 0) { Stop-ConError "Fallo la instalacion de dependencias. Revisa tu conexion a internet." }
    Set-Content -Path $marca -Value $huella
}

if ($Modo -eq "pruebas") {
    Write-Paso "Ejecutando las pruebas"
    & $venvPy -m pytest
    exit $LASTEXITCODE
}

# Valores locales solo para esta sesion; si existe un .env, sus valores mandan.
if (-not $env:ADMIN_USERNAME) { $env:ADMIN_USERNAME = "admin" }
if (-not $env:ADMIN_EMAIL) { $env:ADMIN_EMAIL = "admin@local.test" }
if (-not $env:ADMIN_PASSWORD) { $env:ADMIN_PASSWORD = "AdminLocal2026" }
if (-not $env:SEED_DEMO) { $env:SEED_DEMO = "true" }
if (-not $env:DEMO_PASSWORD) { $env:DEMO_PASSWORD = "DemoLocal2026" }

while (-not (Test-PuertoLibre $Puerto)) {
    Write-Host "El puerto $Puerto esta ocupado; pruebo el siguiente."
    $Puerto++
}

Write-Paso "Arrancando en http://localhost:$Puerto/docs"
Write-Host "Cuentas locales: $($env:ADMIN_USERNAME) / $($env:ADMIN_PASSWORD)  y  maria.demo / $($env:DEMO_PASSWORD)"
Write-Host "Para detener: Ctrl+C"
& $venvPy -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port $Puerto
