Blog API

REST API для блога с JWT-аутентификацией, кэшированием Redis, rate limiting и публикацией событий через Pub/Sub. Проект выполнен в рамках учебного задания.

тек технологий

- Backend: Django 6.0 + Django REST Framework
- База данных: PostgreSQL (разработка) / SQLite (локально)
- Аутентификация: JWT (djangorestframework-simplejwt)
- Кэширование и Pub/Sub: Redis + django-redis
- Rate limiting: django-ratelimit
- Логирование: встроенный модуль logging с ротацией файлов
- Версионирование: Git (ветки hw1 → main)


ERD

![ERD](docs/erd.png)

## HW4 — Nginx Verification

# 1. Запуск
docker compose up --build -d

# 2. 200 OK с заголовком Server: nginx/...
curl -I http://localhost/admin/login/

# 3. Статика с длинным Cache-Control
curl -I http://localhost/static/admin/css/base.css

# 4. API возвращает JSON
curl http://localhost/api/posts/

# 5. Остановить web → nginx отвечает 502, нe connection refused
docker compose stop web
curl -I http://localhost/api/posts/
docker compose start web

# 6. Порт 8000 недоступен снаружи
curl http://localhost:8000/  # connection refused

# 7. WebSocket (нужен wscat: npm install -g wscat)
# Получи токен:
curl -X POST http://localhost/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@blog.com","password":"admin123"}'

# Подключись:
wscat -c "ws://localhost/ws/posts/test-post-2/comments/?token="