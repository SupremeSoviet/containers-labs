# ЛР 4. Магазин в Kubernetes

Перенес связку из второй лабы в minikube, манифесты в [postgres.yml](postgres.yml) и [shop.yml](shop.yml)

## Запуск

```bash
docker build -t shop-api:1.0 .
minikube image load shop-api:1.0
kubectl apply -f lab4/
minikube service shop-api --url
```

Образ локальный, поэтому закидываю его в minikube через `minikube image load`

```
$ kubectl get pods -l project=shop
NAME                        READY   STATUS     RESTARTS     AGE
shop-api-759ff69dcc-kb8nh   0/1     Init:0/1   1 (1s ago)   2s
shop-db-5bb86c6dc-qf89n     1/1     Running    0            2s

$ kubectl get pods -l project=shop
NAME                        READY   STATUS    RESTARTS   AGE
shop-api-759ff69dcc-kb8nh   1/1     Running   0          12s
shop-db-5bb86c6dc-qf89n     1/1     Running   0          12s
```

Init-контейнер `migrate` сначала упал, потому что Postgres еще не принимал подключения, Kubernetes перезапустил его через несколько секунд, и магазин запустился

![Shop API в браузере](screenshots/shop-api-docs.webp)

![minikube dashboard](screenshots/dashboard-pods.webp)

## Что в манифестах

- два Deployment - `shop-db` с Postgres и `shop-api` с магазином
- свой образ - `shop-api:1.0` из Dockerfile первой лабы
- init-контейнер - в `shop-api` перед магазином запускается `migrate` и создает таблицы, как `migrate` во второй лабе
- volume - у `shop-db` PVC `shop-db-data` на 1Gi
- Secret - у базы логин и пароль, у магазина строка подключения к базе. ConfigMap не понадобился, несекретных настроек нет
- Service - `shop-db`, чтобы магазин находил базу по имени, и `shop-api` типа NodePort для доступа снаружи
- проба - readiness у магазина на `/item`, этот запрос ходит в базу, поэтому под считается готовым, только когда база доступна
- метки - у подов кроме `app` есть общая метка `project: shop`, по ней `kubectl get pods -l project=shop` показывает оба сервиса

## Проверка volume

```
$ curl -X POST localhost:58395/item -H 'content-type: application/json' -d '{"name":"samovar","price":99}'
{"id":1,"name":"samovar","price":99.0,"deleted":false}

$ kubectl delete pod -l app=shop-db
pod "shop-db-5bb86c6dc-qf89n" deleted from default namespace

$ kubectl get pods -l project=shop
NAME                        READY   STATUS    RESTARTS   AGE
shop-api-759ff69dcc-kb8nh   1/1     Running   0          5m24s
shop-db-5bb86c6dc-4vrt7     1/1     Running   0          5s

$ curl localhost:58395/item
[{"id":1,"name":"samovar","price":99.0,"deleted":false}]
```

Под базы пересоздался, товар на месте (в отличие от третьей лабы, тут база в PVC)
