# 5. Контракты API

Базовый префикс JSON API: `/hog`; интерактивная документация: `/codehog/hog/docs`.
Актуальные схемы находятся в `app/schemas/`, OpenAPI генерируется FastAPI автоматически.
Любая ошибка имеет вид `{"detail": "понятное сообщение"}`; невалидный DTO получает 422.

## Эндпоинты

| Метод | Путь | Доступ | Назначение |
|---|---|---|---|
| GET | `/health` | все | Health check |
| GET | `/hog/bootstrap` | все | Язык, переводы, base path, текущий пользователь |
| PUT | `/hog/preferences/language` | все | Язык интерфейса |
| POST | `/hog/auth/register` | гость | JSON-регистрация и создание курса |
| POST | `/hog/auth/login` | гость | Вход по почте или логину |
| POST | `/hog/auth/logout` | все | Удаление сессионной cookie |
| GET | `/hog/auth/me` | все | Текущий пользователь или null |
| GET | `/hog/test/questions` | все | Первые вопросы и guest-cookie |
| POST | `/hog/test/submit` | все | Следующий этап или результат |
| GET | `/hog/registration/options` | все | Уровень гостя и стартовые скины |
| GET | `/hog/course` | ученик | Карта курса, прогресс, награды |
| GET | `/hog/lessons/{id}` | владелец | Урок и безопасные DTO заданий |
| POST | `/hog/tasks/{id}/check` | владелец | Проверка ответа/кода |
| POST | `/hog/tasks/{id}/assistant` | владелец | Подсказка ёжика без решения |
| GET | `/hog/profile` | ученик | Профиль, коллекция, медали |
| GET | `/hog/shop` | ученик | Магазин по уровням |
| POST | `/hog/shop/buy/{sku}` | ученик | Покупка |
| POST | `/hog/shop/equip/{sku}` | ученик | Выбор активного ежа |
| GET | `/hog/wheel/state` | ученик | Доступные вращения |
| POST | `/hog/wheel/spin` | ученик | Серверный розыгрыш |
| GET | `/hog/admin/stats` | админ | Аналитика |
| POST | `/hog/admin/bonus` | админ | Массовый бонус |
| POST | `/hog/admin/reset[/{id}]` | админ | Сброс прогресса |
| POST | `/hog/admin/unlock` | админ | Вся коллекция |
| POST | `/hog/admin/complete` | админ | Тестовое завершение курса |

## Помощник

Запрос:

```json
{
  "question": "Не понимаю, почему цикл не запускается",
  "code": "def solve(numbers):\n    pass",
  "hint_step": 1
}
```

Ответ содержит `message`, `source`, `hint_step`, `can_request_more`. `source=policy` означает
отказ выдать решение, `safety_filter` — отброшенный небезопасный ответ модели, `static` —
локальную подсказку. В `TaskOut` нет `answer`, `solution` и `checks`.

## Аутентификация и граница frontend/backend

Сессия — подписанная cookie с истечением и HttpOnly; SameSite настраивается, в production добавляется
Secure. Гостевая cookie связывает диагностику с последующей регистрацией. Frontend передаёт
`credentials: "include"`, а backend разрешает только точные origins из `CORS_ORIGINS`.
Backend `/` возвращает JSON service info; `index.html`, clean URL и статические изображения обслуживает
отдельный `codehog-frontend`. Для разных сайтов требуется HTTPS и SameSite=None; wildcard CORS запрещён.
