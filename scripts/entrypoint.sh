#!/bin/bash
set -e

echo "Waiting for Redis..."
until python -c "
import redis
redis.from_url('${BLOG_REDIS_URL:-redis://redis:6379/0}').ping()
" 2>/dev/null; do
    sleep 1
done
echo "Redis is up."

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput -v 0

echo "Compiling translations..."
python manage.py compilemessages -v 0 2>/dev/null || echo "(skipped)"

if [ "${BLOG_SEED_DB}" = "true" ]; then
    echo "Seeding database..."
    python manage.py seed
fi

exec "$@"