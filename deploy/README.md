# Backend развёртывание и CI/CD

Backend установлен в `/opt/codehog`, слушает только `127.0.0.1:8791`, systemd-юнит — `codehog.service`.
Это независимый JSON API: HTML, JavaScript, CSS и изображения frontend здесь не размещаются.

## Фактический production

- Публичный health: `https://maks.my/codehog/health` и `https://www.maks.my/codehog/health`.
- Swagger: `https://maks.my/codehog/hog/docs`.
- Reverse proxy: Caddy, изолированная конфигурация `/etc/caddy/codehog.caddy`.
- Frontend: отдельный `/opt/codehog-frontend`, публикация в `/var/www/codehog-frontend`.
- LLM: OpenAI-compatible ExperientialLabs gateway; ключ хранится только в `/opt/codehog/.env`.

Caddy проксирует на backend только `/codehog/hog/` и `/codehog/health`. Совместная конфигурация находится
в `codehog-frontend/deploy/Caddyfile.maks.my`. Чужие сайты, сервисы и порты этим сценарием не меняются.

## Нейросетевой помощник

В production `.env` должны быть заполнены:

```dotenv
EXPLABS_API_KEY=<секретный-ключ>
EXPLABS_BASE_URL=https://api.experientiallabs.ai/v1
COURSE_MODEL=deepseek-v4-flash
COURSE_MODEL_FALLBACK=gpt-5.4-mini
```

Ключ нельзя коммитить или записывать в документацию. После изменения `.env`:

```bash
sudo systemctl restart codehog
curl --fail http://127.0.0.1:8791/codehog/health
```

Для подключённой модели health возвращает `"ai":true`. Если ключа нет или провайдер недоступен, API
остаётся рабочим, но помощник использует статические подсказки и health возвращает `"ai":false`.
Реальный production-прогон подтвердил ответ модели `deepseek-v4-flash` и отказ на просьбу выдать решение.

## Автоматический сценарий GitHub Actions

Workflow `.github/workflows/ci-cd.yml` запускается для pull request и push в `main`:

1. Python 3.12, установка зависимостей.
2. `ruff check` и проверка форматирования.
3. 9 тестов `pytest`, включая CORS и JSON-only boundary.
4. Только после успеха и только из `main`: SSH-деплой, restart `codehog.service`, health check.

Нужны secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PORT`. На сервере `/opt/codehog`
должен быть git-рабочим каталогом backend-репозитория. Первый ручной deploy уже выполнен; реальный
GitHub Actions pipeline проверяется после загрузки репозитория и настройки secrets.

## Обязательные production-настройки

В `/opt/codehog/.env`:

```dotenv
APP_ENV=production
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
SECRET_KEY=<случайная строка не короче 32 символов>
ADMIN_PASSWORD=<уникальный длинный пароль>
BASE_PATH=codehog
DATABASE_URL=sqlite:////opt/codehog/data/codehog.db
CORS_ORIGINS=https://maks.my,https://www.maks.my
EXPLABS_API_KEY=<секретный-ключ>
```

При same-origin Caddy `CORS_ORIGINS` можно оставить пустым; точные origins также поддерживаются. Для
действительно разных сайтов нужны HTTPS, точный frontend origin и `COOKIE_SAMESITE=none` с
`COOKIE_SECURE=true`. Wildcard `*` с cookie запрещён.

Права после установки или синхронизации:

```bash
sudo chown root:www-data /opt/codehog/.env
sudo chmod 640 /opt/codehog/.env
sudo chown -R www-data:www-data /opt/codehog/data
sudo chmod 750 /opt/codehog/data
```

## Ручной deploy

```bash
CODEHOG_DEPLOY_SERVER=user@server bash deploy/deploy.sh
```

Скрипт синхронизирует backend без сохранения локальных UID/GID, не трогает `.env`, базу и виртуальное
окружение, восстанавливает права, перезапускает только `codehog.service` и проверяет health endpoint.

## Откат

```bash
cd /opt/codehog
git log --oneline -5
git checkout <предыдущий-коммит>
sudo systemctl restart codehog
curl --fail http://127.0.0.1:8791/codehog/health
```
