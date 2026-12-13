# CodeHogwarts Backend — независимый FastAPI JSON API

Backend учебной платформы: регистрация, адаптивный тест, курс, проверка Python-кода, ёжик-помощник,
игровая экономика и admin API. **Frontend находится в отдельном репозитории `codehog-frontend`.**
Здесь нет HTML-шаблонов, SPA, CSS, JavaScript или каталога `app/static`.

## Запуск backend

Требуется Python 3.12+.

```bash
cp .env.example .env
# Заполнить SECRET_KEY, ADMIN_PASSWORD и EXPLABS_API_KEY для нейросетевого помощника.
bash run.sh
```

По умолчанию API слушает `127.0.0.1:8000`, `BASE_PATH=codehog`:

- service info: `http://127.0.0.1:8000/codehog/`;
- Swagger: `http://127.0.0.1:8000/codehog/hog/docs`;
- health: `http://127.0.0.1:8000/codehog/health`.

Для локального frontend `.env.example` уже разрешает origins `http://127.0.0.1:7100` и
`http://localhost:7100`. Без API-ключа модели курс и помощник используют локальные fallback-данные.

## Запуск отдельного frontend

Во втором терминале из соседней папки:

```bash
cd ../codehog-frontend
npm run dev
```

Frontend откроется на `http://127.0.0.1:7100/` и будет вызывать этот backend через
`CODEHOG_API_BASE_URL`. Cookie-сессии отправляются с `credentials: "include"`.

## Архитектура и разделение ответственности

```text
app/
├── main.py                 # application factory, lifespan, middleware, JSON-only boundary
├── config.py               # typed settings, CORS/cookie и production-проверки
├── database.py             # engine и request-scoped session
├── api/
│   ├── deps.py             # Depends: session, user, admin
│   ├── router.py           # сборка /hog API
│   └── routes/             # auth, learning, assistant, game, placement, admin
├── schemas/                # Pydantic request/response-контракты
├── services/               # бизнес-сценарии; не зависят от FastAPI
├── repositories/           # SQLAlchemy-запросы и ownership-проверки
├── models/                 # 16 таблиц SQLAlchemy
└── core/security.py        # security headers, Origin и rate limits
```

Поток: **HTTP router → application service → repository → SQLAlchemy**. Роутеры принимают и
возвращают DTO, сервисы выполняют сценарии, репозитории изолируют SQL и проверяют владельца ресурса.

## Контракт с frontend

Frontend вызывает `CODEHOG_API_BASE_URL`, по умолчанию `/codehog/hog` на production и
`http://127.0.0.1:8000/codehog/hog` при локальном раздельном запуске.

- `CORS_ORIGINS` — список точных frontend origins через запятую, без путей и `*`.
- Изменяющие запросы с неизвестным `Origin` получают 403.
- CORS и `SecurityMiddleware` используют один whitelist.
- Cookie: HttpOnly, настраиваемые Secure/SameSite и ограниченный `path`.
- Для разных сайтов нужны HTTPS, `COOKIE_SAMESITE=none`, `COOKIE_SECURE=true`.
- При совместном Caddy-домене достаточно `SameSite=Lax`, CORS можно оставить пустым.

## Ёжик-помощник

`POST /hog/tasks/{task_id}/assistant` принимает вопрос, черновик кода и уровень подсказки.
Ограничение «не решать за ученика» обеспечено слоями:

1. В prompt не передаются правильный ответ, эталонное решение и скрытые проверки.
2. Прямая просьба выдать решение отклоняется до обращения к модели.
3. Ответ модели считается недоверенным: фильтр ищет ответ, строки эталона и готовую функцию.
4. При утечке или недоступности модели возвращается безопасная локальная подсказка.
5. `TaskOut` не содержит поля `answer`, `solution`, `checks`.

## Основные API

| Ресурс | Эндпоинты |
|---|---|
| Auth | `POST /hog/auth/register`, `/login`, `/logout`, `GET /hog/auth/me` |
| Диагностика | `GET /hog/test/questions`, `POST /hog/test/submit` |
| Курс | `GET /hog/course`, `GET /hog/lessons/{id}`, `GET /hog/profile` |
| Задания | `POST /hog/tasks/{id}/check`, `POST /hog/tasks/{id}/assistant` |
| Игра | `GET /hog/shop`, `POST /hog/shop/buy/{sku}`, `/equip/{sku}`, `/wheel/spin` |
| Админ | `GET /hog/admin/stats`, bonus/reset/unlock/complete |
| Сервис | `GET /health`, `GET /hog/openapi.json` |

## Проверки качества и безопасность

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check app tests
python -m ruff format --check app tests
python -m pytest -q
```

9 тестов проверяют API, auth, ownership, скрытие ответов, помощника, placement, sandbox, JSON-only
границу и CORS. Дополнительно: bcrypt, подписанные expiring-сессии, security headers, rate limits,
SQLite foreign keys и production fail-fast для небезопасных секретов.

Sandbox запускает код в отдельном процессе с лимитами, но не заменяет контейнер без сети и с
read-only filesystem для публичного запуска недоверенного кода.

## CI/CD

`.github/workflows/ci-cd.yml`: PR/push → Ruff и 9 тестов → deploy только из `main` после `quality`.
Настройка сервера, secrets, Caddy и ручной deploy описаны в `deploy/README.md`.
