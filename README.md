# Notification Service — уведомления по событиям и HTTP

## Назначение проекта

Доставляет сообщения о лидах и почтовые уведомления по событиям других компонентов.

## Функциональность

HTTP-приём заявки для уведомления в Telegram. Отдельный модуль Kafka подписывается на new_leads, user_registered и payment_success. Для двух почтовых типов обработчик пишет в лог. Отправка шаблонных писем реализована отдельной функцией.

## Архитектура

`main.py` предоставляет FastAPI. `kafka_consumer.py` читает события отдельно, `mail.py` обращается к SMTP, а обработчики лидов используют Telegram Bot API. Локальная БД отсутствует.

### С чего начать чтение кода

- [`main.py`](main.py)
- [`kafka_consumer.py`](kafka_consumer.py)
- [`mail.py`](mail.py)

[Граф связей Graphify](graphify-out/graph.html) · [Отчёт Graphify](graphify-out/GRAPH_REPORT.md)

Для поиска по графу из корня репозитория выполните `graphify god-nodes --top 5` или `graphify query "имя функции или модуля"`.

## Технологический стек

Python 3.11, FastAPI, aiohttp, aiokafka, FastAPI-Mail, SMTP, Telegram Bot API, Docker Compose.

## Технические решения

Consumer декодирует JSON и пропускает невалидные сообщения. Почтовые шаблоны вынесены в `templates/`. HTTP-ответ подтверждает приём вызова, а фактический результат доставки нужно сверять с обработкой ошибок Telegram.

## Запуск проекта

Задайте `BOT_TOKEN`, `CHAT_ID`, `KAFKA_BOOTSTRAP_SERVERS` для consumer и `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USER`, `MAIL_PASSWORD`, `MAIL_FROM` для SMTP. Сверьте отображение `KAFKA_BROKER_URL` из Compose в переменную процесса. Запустите `docker compose up --build` в сети `saas_network`. HTTP опубликован на 8009. В контейнере запускается только Uvicorn. Для отдельного запуска consumer нужно вызвать `start_consuming()` из его модуля. Миграций нет.

## Примеры API

`POST /notifications` принимает JSON с полями hypothesis_id, name и contact. Пример показывает описание маршрута без отправки сообщения.

```bash
curl -i http://localhost:8009/openapi.json
```

## Тестирование

В исходниках проекта отдельный набор автоматических тестов не обнаружен. Для ручной проверки используйте сценарий из раздела «Примеры API» на тестовой инфраструктуре.

## Ограничения и дальнейшее развитие

Нужны выделенный запуск consumer, подключение функции отправки писем к событиям, контракт по топикам и обработка временных отказов доставки.

## Мой вклад

TODO — описать свою роль, реализованные компоненты и принятые технические решения.

[Технический обзор проекта](PROJECT_REVIEW.md)

## Integration v4
Public POST /notifications retired. main:app is liveness only. Run worker_v4.py with requirements-v4.txt, BILLING_TEST=yes, private durable /state, /ca.pem, /mail-ca and a mounted /notification-secret. Pre-seed notification-v4 offsets for billing.events.v1 and identity.events.v1 before starting. Never replay historical traffic without a decision on already delivered effects. One replica, internal synthetic network only. No live SMTP. The notification client needs identity:contact:read for audience identity. No address stored locally. Verification tokens stay in the separate Identity worker.

Offsets follow the SQLite Inbox commit. Bad data stops the consumer for review. Review an ambiguous send against Mailpit before any manual retry. Reconcile pending effects before rollback. The standalone new_leads adapter retains its group, requires TLS, explicit opt-in and separate credentials. Validate broker access and offsets before cutover. Revoke historical Telegram and proxy secrets outside Git. No history rewrite performed.

Run python -m pytest test_effects.py. Five local tests passed with simulated delivery. An isolated Kafka probe replayed one Identity event 100 times, performed one authorized contact lookup and received one Mailpit ACK. Group rebalance and crash drills remain pending.
