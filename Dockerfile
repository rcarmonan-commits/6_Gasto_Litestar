# Imagen única para Docker local, Render y cualquier otra nube.
# Lo que cambia entre un sitio y otro son las variables de entorno, no la imagen.

# --- Etapa 1: instala dependencias en un entorno aislado -------------------------
FROM python:3.13-slim AS dependencias
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install -r requirements.txt

# --- Etapa 2: imagen final, liviana y sin herramientas de compilación -------------
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_ENV=production \
    PORT=8000

# Usuario sin privilegios: si alguien compromete el proceso, no es root.
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=dependencias /opt/venv /opt/venv
COPY --chown=app:app app ./app
COPY --chown=app:app migrations ./migrations
COPY --chown=app:app alembic.ini ./
RUN mkdir -p /app/data && chown app:app /app/data
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health', timeout=4)"

# Las migraciones corren solas al arrancar (AUTO_MIGRATE=true por defecto).
# Render inyecta PORT; en local queda 8000.
CMD ["sh", "-c", "uvicorn app.main:create_app --factory --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
