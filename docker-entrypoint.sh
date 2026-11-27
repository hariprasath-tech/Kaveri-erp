#!/bin/sh
set -e

echo "Waiting for PostgreSQL database..."
python << 'EOF'
import sys
import time
import os
import dj_database_url
import psycopg

db_url_str = os.environ.get("DATABASE_URL", "")
db_conf = dj_database_url.parse(db_url_str) if db_url_str else {}

start_time = time.time()
while time.time() - start_time < 30:
    try:
        conn = psycopg.connect(
            dbname=db_conf.get("NAME"),
            user=db_conf.get("USER"),
            password=db_conf.get("PASSWORD"),
            host=db_conf.get("HOST"),
            port=db_conf.get("PORT") or 5432,
            connect_timeout=3,
        )
        conn.close()
        print("PostgreSQL connection confirmed.")
        sys.exit(0)
    except Exception as exc:
        time.sleep(1)

print("Timed out waiting for PostgreSQL.")
sys.exit(1)
EOF

echo "Applying database migrations..."
python manage.py migrate --noinput

if [ "$DEMO_MODE" = "True" ] || [ "$DEMO_MODE" = "true" ] || [ "$DEMO_MODE" = "1" ]; then
    echo "Ensuring demo users are seeded..."
    python manage.py create_demo_users --force
fi

# Ensure static files are collected for WhiteNoise production serving
if [ ! -d "/app/staticfiles" ] || [ -z "$(ls -A /app/staticfiles 2>/dev/null)" ]; then
    echo "Collecting static assets for WhiteNoise..."
    python manage.py collectstatic --noinput
fi

APP_PORT="${PORT:-8000}"

# If command starts daphne, bind dynamically to $PORT (supporting Render $PORT assignment)
if [ "$1" = "daphne" ]; then
    echo "Starting Daphne ASGI application server on port $APP_PORT..."
    exec daphne -b 0.0.0.0 -p "$APP_PORT" config.asgi:application
fi

echo "Starting application process..."
exec "$@"
