# ЛР 1. Dockerfile

Взял свой магазин на FastAPI + Postgres из курса Python Backend ([PR](https://github.com/L1mple/python-backend-2026/pull/197)). Из кода только вынес создание таблиц в [create_tables.py](../shop_api/create_tables.py), чтобы запускать их отдельным init-сервисом во второй лабе

Плохой и хороший Dockerfile лежат в корне репозитория, [Dockerfile.bad](../Dockerfile.bad) и [Dockerfile](../Dockerfile)

## Запуск

```bash
docker network create shop-net
docker run -d --name shop-db --network shop-net -e POSTGRES_USER=shop -e POSTGRES_PASSWORD=shop -v shop-db-data:/var/lib/postgresql/data postgres:17.12-alpine
docker build -t shop-api:good .
docker run --rm --network shop-net -e DATABASE_URL=postgresql+psycopg://shop:shop@shop-db:5432/shop shop-api:good python -m shop_api.create_tables
docker run -d --name shop --network shop-net -p 8000:8000 -e DATABASE_URL=postgresql+psycopg://shop:shop@shop-db:5432/shop shop-api:good
```

Плохой образ собирается через `docker build -f Dockerfile.bad -t shop-api:bad .` и запускается так же, оба отвечают одинаково, например на `curl -X POST localhost:8000/item -H 'content-type: application/json' -d '{"name":"teapot","price":12.5}'`

Volume подключен к Postgres, потому что сам магазин на диск ничего не пишет, все данные лежат в базе, и после `docker rm -f shop-db` и запуска с тем же `shop-db-data` товары на месте

## Плохие практики в Dockerfile.bad

| | Dockerfile.bad | Dockerfile |
|---|---|---|
| размер образа | 1.77 GB | 303 MB |
| Python | 3.15.2 | 3.12.16 |
| пересборка после правки кода | 30-83 с | 1.7 с |
| пользователь | root | shop |
| `docker stop` | 10.2 с, код 137 | 0.56 с, код 0 |

- `FROM python:latest` - пуллит Python 3.15 вместо 3.12, под который писался магазин, плюс сам базовый образ весит 1.6 GB. Поменял на `python:3.12.16-slim`
- `COPY . .` до `pip install` - любая правка кода сбрасывает кэш зависимостей и pip ставит все заново, плюс в образ попадают лишние файлы. Сначала скопировал `requirements.txt` и поставил зависимости, код копируется после
- `pip install` без `--no-cache-dir` - кэш pip остается в образе (+34 MB), добавил флаг
- нет `USER`, процесс идет под root - добавил пользователя `shop`
- `CMD` строкой - Docker запускает команду через `/bin/sh`, `SIGTERM` получает shell, а не uvicorn, поэтому `docker stop` ждет 10 секунд и шлет `SIGKILL` (код 137). Переписал на форму списком

## Плохие практики использования контейнера

- хранить данные внутри контейнера без volume, при `docker rm` они пропадут, в третьей лабе так пропала база Postgres после scale в 0
- открывать наружу порт базы через `-p 5432:5432`, тогда база доступна с любой машины в сети, хотя магазину она нужна только внутри `shop-net`

## Когда контейнеры не нужны

- когда нужна полная изоляция, например запуск чужого недоверенного кода - контейнеры делят одно ядро Linux, тут лучше VM
- простой скрипт или небольшой сервис на одном ПК без сложных зависимостей - проще запустить через venv, чем поддерживать Dockerfile и пересобирать образ
