# Multi-stage Dockerfile for Kaveri Foods Order-to-Audit ERP
# Stage 1: Build front-end assets with Node
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm ci || npm install
COPY tailwind.config.js ./
COPY static/ ./static/
COPY templates/ ./templates/
COPY scripts/ ./scripts/
RUN npm run build

# Stage 2: Python / Django runtime
FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1


WORKDIR /app

# System dependencies for WeasyPrint (cairo, pango, gdk-pixbuf, libffi) and PostgreSQL
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt


# Copy front-end built artifacts and backend code
COPY --from=frontend-builder /app/static/dist /app/static/dist
COPY --from=frontend-builder /app/static/vendor /app/static/vendor
COPY . .

COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
