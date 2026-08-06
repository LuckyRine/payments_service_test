# Payments Service
 
Асинхронный микросервис процессинга платежей. Сервис
принимает запросы на оплату, обрабатывает их через внешний платежный шлюз
(эмуляцию) и уведомляет клиента о результате через webhook

 
## Стек
 
- **FastAPI** + **Pydantic v2**
- **SQLAlchemy 2.0** (async)
- **PostgreSQL** 
- **RabbitMQ** + **FastStream**
- **Alembic**
- **Docker Compose** 
- **pytest** + **testcontainers** 
- **uv** — управление зависимостями

## Архитектура
FastAPI  (container: api)  
Создает Payment  
Создает Событие о новом платеже пишется в таблицу `outbox` в той же транзакции, что и сам платёж.  
->  
PostgreSQL  
->  
relay - outbox manager (container: relay)  
Публикация в RabbitMQ сообщений из Outbox  
Реализация at-least-once  
Поддерживает идемпотентность и конкурентность через блокировку.  
->  
RabbitMq (container: consumer)  
->  
consumer - emulate payment + sending web_hook (container: consumer)  
Выполняет Эмуляцию выполнения платежа 

Реализует Идемпотентность по двум параметрам:  
1) с помощью idempotency_key  
2) с помощью статуса webhook_delivered  

Отправляет уведомление клиенту о результате через webhook  
Реализует Два уровня ретраев при отправке  
1) 3 попытки с экспоненциальной задержкой  
2) RabbitMQ retry-очереди с отправкой сообщения в очередь, если первый уровень не помог.  
Отправляет в DLQ в случае если второй уровень не помог.  

Поддерживает идемпотентность и конкурентность через блокировку.

container migrate - применение миграций при запуске

## Быстрый старт
 
git clone https://github.com/LuckyRine/payments_service_test.git  
cp .env.example .env  
(в .env заменить API_KEY)  
uv lock  
docker compose up --build  
uv sync # для локальной разработки  

## API
Swagger UI  http://localhost:8000/docs  
RabbitMQ Management  http://localhost:15672 (guest / guest)  
`GET /docs` — Swagger UI  
`GET :15672/#` — RabbitMQ Management  

`POST /api/v1/payments` — создать платёж  
`GET /api/v1/payments/{payment_id}` — получить платёж  

Пример Создания Платежа
```bash
curl -i -X POST http://localhost:8000/api/v1/payments \
  -H "X-API-Key: dev-secret-change-me" \
  -H "Idempotency-Key: 11111111-1111-1111-1111-111111111111" \
  -H "Content-Type: application/json" \
  -d '{
        "amount": "100.50",
        "currency": "RUB",
        "description": "Test payment",
        "metadata": {"order_id": 42},
        "webhook_url": "https://webhook.site/your-uuid"
      }'
```
Пример Получения Платежа
```bash
curl -H "X-API-Key: dev-secret-change-me" \
  http://localhost:8000/api/v1/payments/<PAYMENT_ID>
```

## Tests
Покрываются:  
Сервис Payment  
API Payment  

uv run pytest -v