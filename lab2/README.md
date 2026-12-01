# ЛР 2. Docker Compose

[docker-compose.yml](../docker-compose.yml) поднимает магазин из первой лабы вместе с Postgres, переменные лежат в [.env](../.env)

## Запуск

```bash
docker compose up -d --build
docker compose ps -a
```

```
NAME           IMAGE                   COMMAND                  SERVICE   CREATED          STATUS                     PORTS
shop-api       shop-api:1.0            "uvicorn shop_api.ma…"   shop      12 seconds ago   Up 8 seconds               0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
shop-db        postgres:17.12-alpine   "docker-entrypoint.s…"   db        12 seconds ago   Up 12 seconds (healthy)    5432/tcp
shop-migrate   shop-api:1.0            "python -m shop_api.…"   migrate   12 seconds ago   Exited (0) 8 seconds ago
```

Сначала `db` становится healthy, потом `migrate` создает таблицы и выходит с кодом 0, и только после этого стартует `shop`. `docker compose down -v` удаляет все вместе с базой

## Что в docker-compose.yml

- init + 2 сервиса - `migrate` создает таблицы и завершается, `db` и `shop` работают постоянно
- сборка образа - у `shop` `build: .` и `image: shop-api:1.0`. У `migrate` тот же образ и `pull_policy: never`, иначе compose сначала пытается спуллить `shop-api:1.0` из Docker Hub и пишет ошибку
- имена контейнеров - `container_name` у всех трех
- depends_on - задает порядок запуска через `service_healthy` и `service_completed_successfully`
- volume - `shop-db-data` у `db`
- порт - 8000 у `shop`, порт базы наружу не открываю
- command - у `migrate` `python -m shop_api.create_tables`
- healthcheck - у `db` через `pg_isready` раз в 2 секунды до 15 попыток. По умолчанию Docker проверяет раз в 30 секунд, и `migrate` ждал бы дольше
- переменные - у всех `env_file: .env`. `.env` лежит в репо по заданию, в реальном проекте положил бы `.env.example` без паролей
- сеть - одна `shop-net` на всех

## Ответы на вопросы

**Можно ли ограничивать ресурсы для сервисов?** Да, через `deploy.resources.limits`. Проверил на `shop` с лимитами ниже, в `docker inspect` у контейнера появились `Memory=268435456` и `NanoCpus=500000000`

```yaml
deploy:
  resources:
    limits:
      cpus: "0.5"
      memory: 256M
```

**Как запустить только определенный сервис?** `docker compose up -d db` поднимет только базу. Если сервис от чего-то зависит, например `docker compose up -d shop`, compose поднимет и `db` с `migrate`, это отключается флагом `--no-deps`
