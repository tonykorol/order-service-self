# Order Service

Тестовый сервис оформления заказов с поддержкой идемпотентности, конкурентного резервирования, outbox-паттерна и интеграции с “платёжкой”.

## Что внутри

Сервис позволяет:

- создавать заказы (`POST /orders`)
- гарантировать идемпотентность через `Idempotency-Key`
- резервировать остатки товаров с защитой от гонок (`FOR UPDATE`)
- обрабатывать оплату через outbox + fake payment API
- принимать webhook от платёжной системы с HMAC-подписью
- отменять заказы с возвратом остатков
- ограничивать частоту создания заказов (rate limit через Redis)

---

## Основные решения

### Идемпотентность

Каждый `POST /orders` требует `Idempotency-Key`.

- повтор того же запроса → вернёт тот же заказ
- тот же ключ + другой payload → `409 Conflict`

Реализовано через таблицу `idempotency_keys` и `request_hash`.

---

### Конкурентный доступ

При создании заказа:

```sql
SELECT ... FOR UPDATE
```

Это гарантирует, что два запроса не смогут одновременно списать один и тот же stock.

---

### Outbox

Создание заказа пишет событие:

```
order.created
```

в таблицу `outbox`.

Фоновый воркер:
- читает события
- создаёт платеж
- помечает событие как sent
- при ошибках делает retry с backoff

---

### Платёжка

Сделана имитация::
- `POST /_fake_payments` — создание платежа
- `POST /payments/callback` — webhook

Webhook защищён HMAC-подписью (`X-Signature`).

---

### Rate limiting

Ограничение: **5 заказов в минуту на user_email**

Реализовано через Redis (sliding window).

---

### Логи

- добавлен `request_id`
- прокидывается в воркер
- используется в логах для трассировки

---

### Метрики

```
/metrics
```

- `orders_total`
- `outbox_pending`
- `worker_errors`

---

### Healthcheck

```
/healthz
```

Проверяет:

- PostgreSQL
- Redis

---

### Стек
- Python 3.12
- FastAPI, Uvicorn
- PostgreSQL + SQLAlchemy 2.0 (async) + Alembic
- Pydantic v2
- Redis
- httpx
- pytest + anyio


---

## Запуск
### Запуск через Docker Compose
Для запуска через Docker Compose отдельный PostgreSQL и Redis поднимать не нужно — они описаны в `docker-compose.yml`.

```env
MODE=DEV

POSTGRES_DB=order_service_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=db
POSTGRES_PORT=5432

REDIS_HOST=redis
REDIS_PORT=6379
REDIS_USER=
REDIS_PASSWORD=
REDIS_DB=0

ADMIN_SECRET=supersecretkey123
PAYMENT_WEBHOOK_SECRET=supersecretkey123
```

Запуск:
```bash
docker compose up --build
```

Приложение будет доступно на:

```
http://localhost:8000
```

Проверка:

```bash
curl http://localhost:8000/healthz
```

---

### Локальный запуск без Docker Compose

При локальном запуске приложение стартует на хостовой машине, поэтому PostgreSQL и Redis должны быть доступны отдельно.

Например, Redis можно поднять так:
```bash
docker run --name order-service-redis -p 6379:6379 -d redis:7-alpine
```

PostgreSQL можно поднять локально или отдельным контейнером. Для локального запуска переменные окружения должны указывать на localhost:
```env
MODE=DEV

POSTGRES_DB=order_service_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_USER=
REDIS_PASSWORD=
REDIS_DB=0

ADMIN_SECRET=supersecretkey123
PAYMENT_WEBHOOK_SECRET=supersecretkey123
```

Применить миграции:

```bash
alembic upgrade head
```

Запустить приложение:

```bash
uvicorn src.main:app --reload
```
---

## Примеры запросов

### Создание товара
```bash
curl -X POST http://localhost:8000/admin/products \
  -H "X-Admin-Secret: dev-secret" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test",
    "price": "100.00",
    "stock": 10,
    "is_active": true
  }'
```

---

### Создание заказа
```bash
curl -X POST http://localhost:8000/orders \
  -H "Idempotency-Key: test-key-1" \
  -H "Content-Type: application/json" \
  -d '{
    "user_email": "user@test.com",
    "items": [
      {
        "product_id": "UUID",
        "quantity": 1
      }
    ]
  }'
```

---

### Callback
```python
import hmac, hashlib

secret = "dev-payment-secret"
body = b'{"payment_id":"PAYMENT_ID","status":"success"}'

print(hmac.new(secret.encode(), body, hashlib.sha256).hexdigest())
```

```bash
curl -X POST http://localhost:8000/payments/callback \
  -H "X-Signature: SIGNATURE" \
  -H "Content-Type: application/json" \
  -d '{"payment_id":"PAYMENT_ID","status":"success"}'
```

---

### DLQ

Dead outbox events можно посмотреть и вернуть в обработку:

```bash
curl http://localhost:8000/admin/outbox/dead \
  -H "X-Admin-Secret: supersecretkey123"
```

```bash
curl -X POST http://localhost:8000/admin/outbox/{event_id}/retry \
  -H "X-Admin-Secret: supersecretkey123"
```
---

## Тесты

```bash
pytest -v
```

Покрыты сценарии:

- идемпотентность
- конкурентное резервирование
- webhook оплаты
