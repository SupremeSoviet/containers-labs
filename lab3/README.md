# ЛР 3. Kubernetes

Развернул Nextcloud с PostgreSQL в minikube по манифестам из методички и потом доработал их по заданию, в папке лежат манифесты уже после доработки

## Запуск

minikube 1.39.0 на macOS, Docker Desktop не ставил, поэтому minikube работает через colima

```bash
kubectl create -f pg_configmap.yml -f pg_secret.yml -f pg_service.yml -f pg_deployment.yml
kubectl create -f nextcloud_configmap.yml -f nextcloud.yml
kubectl expose deployment nextcloud --type=NodePort --port=80
minikube service nextcloud
```

Логин `nc_admin`, пароль в [nextcloud.yml](nextcloud.yml)

## Ход работы

Чтобы проверить, важен ли порядок манифестов, сначала создал Deployment Postgres без ConfigMap

```
$ kubectl get pods
NAME                        READY   STATUS                       RESTARTS   AGE
postgres-54d5c5bf9b-hq894   0/1     CreateContainerConfigError   0          1s
```

В `kubectl describe deployment postgres` полей больше, чем в манифесте, например `Namespace: default` и `StrategyType: RollingUpdate`, их Kubernetes добавляет сам

Nextcloud установился примерно за минуту

```
$ kubectl logs nextcloud-c5944df7f-shnp4
Starting nextcloud installation
Nextcloud was successfully installed
```

`minikube service nextcloud` открыл его в браузере на `http://127.0.0.1:58378`

| Вход | После входа |
|---|---|
| ![Вход в Nextcloud](screenshots/nextcloud-login.webp) | ![Nextcloud после входа](screenshots/nextcloud-after-login.webp) |

С лимитом памяти 256Mi из методички Nextcloud установился, но на первом входе упал по OOM, а после перезапуска пытался установиться заново и не мог, потому что в базе остались таблицы от первой установки. Поднял лимит до 512Mi и пересоздал базу, после этого вход работает

`minikube dashboard`

![minikube dashboard](screenshots/dashboard-pods.webp)

## Задание

- у Postgres логин и пароль перенесены из ConfigMap в Secret ([pg_secret.yml](pg_secret.yml)). `kubectl describe secret postgres-secret` показывает только размер значений, а `kubectl get secret -o yaml` вернет base64
- у Nextcloud переменные из Deployment перенесены в его ConfigMap ([nextcloud_configmap.yml](nextcloud_configmap.yml)) и Secret, Deployment подключает их целиком через `envFrom`. Имя базы, логин и пароль продублированы у Nextcloud, а не взяты из ConfigMap и Secret Postgres, чтобы сервисы не зависели от конфигов друг друга
- readiness проверяет `/status.php`, он отдает 200, когда Nextcloud подключен к базе, и 500, когда база сломана. Liveness проверяет только, что открыт порт 80, чтобы падение базы не перезапускало Nextcloud, и начинает через 120 секунд, потому что пока идет установка, порт закрыт

Readiness сначала падала с кодом 400, потому что Kubernetes обращается к Nextcloud по IP пода, а Nextcloud пускает только `127.0.0.1`, помог заголовок `Host: 127.0.0.1` в пробе

```
$ kubectl get pods
NAME                         READY   STATUS    RESTARTS   AGE
nextcloud-66c7dddcdd-m86wg   1/1     Running   0          2m32s
postgres-595987776b-j5rm4    1/1     Running   0          3m33s
```

## Ответы на вопросы

**Важен ли порядок выполнения манифестов?** Не критично, Deployment без ConfigMap ждет в `CreateContainerConfigError` и сам запускается, когда ConfigMap появляется, но пока его нет, Postgres не работает, поэтому удобнее создавать ConfigMap раньше

**Что будет, если отскейлить Postgres в 0, потом в 1, и зайти в Nextcloud?** Nextcloud отдает Internal Server Error, в логе `password authentication failed for user "oc_admin"`. У Postgres нет volume, поэтому вместе с подом пропала и база, а новый под создал пустую, при этом Nextcloud помнит, что уже установлен, и идет в базу за пользователем и таблицами, которых больше нет

![Nextcloud после scale Postgres 0 и 1](screenshots/nextcloud-after-postgres-scale.webp)
