# Stage 1: Build React + TypeScript + Vite SPA
FROM node:22-alpine AS web-builder
WORKDIR /build/frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI + LangGraph + SQLAlchemy runtime
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/camelcase
COPY backend/ ./backend/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ./backend

COPY --from=web-builder /build/frontend/dist ./frontend/dist

EXPOSE 8000
WORKDIR /srv/camelcase/backend
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
