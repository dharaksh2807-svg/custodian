# CUSTODIAN Phase 01 — Multi-stage image (compiled React SPA + FastAPI backend)
# No API keys or secrets are passed as build arguments.

FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements.lock ./requirements.lock
RUN pip install --no-cache-dir -r requirements.lock

COPY backend/custodian ./custodian
COPY backend/logiflow ./logiflow
COPY backend/migrations ./migrations
COPY examples/portable ./examples/portable
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN useradd --uid 1000 --create-home --shell /usr/sbin/nologin custodian \
    && groupadd --gid 65532 custodian-api \
    && useradd --uid 65532 --gid 65532 --create-home --shell /usr/sbin/nologin custodian-api \
    && mkdir /state && chown custodian:custodian /state
USER 65532:65532

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2)"

CMD ["uvicorn", "custodian.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
