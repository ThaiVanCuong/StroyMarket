# Deployment Record — StroyMarket v1.0.0

## 1. Общие сведения

| Параметр | Значение |
|---|---|
| Проект | StroyMarket |
| Задача Jira | SM-35 |
| Контрольная точка | M4 |
| Версия приложения | v1.0.0 |
| Дата развёртывания | 26.12.2026 |
| Время проверки | 21:49:20 (UTC+3) |
| Среда | Windows, Docker Desktop |
| Платформа образа | linux/amd64 |
| Ответственный по Jira | Quan |
| Результат развёртывания | SUCCESS |

## 2. Идентификация выпуска

- Git Tag: v1.0.0.
- Ветка выпуска: main.
- Git commit: 98ce8108626038ad8cc7e3431ea191715c3dd095.
- Pull Request: https://github.com/ThaiVanCuong/StroyMarket/pull/16
- GitHub Release: https://github.com/ThaiVanCuong/StroyMarket/releases/tag/v1.0.0
- Release workflow: https://github.com/ThaiVanCuong/StroyMarket/actions/runs/51991082176
- Docker-образ: stroy-market:1.0.0.
- Image ID: sha256:4c5b8c7fcf13d81111e44ab1fcaee4ec2fd0a4e7ee45415b22d899fee4f70dae.
- Версия схемы базы данных: V002.

## 3. Состав релизного пакета

- stroy-market-1.0.0.tar.
- compose.yaml.
- SHA256SUMS.txt.
- build-info.txt.

Контрольные суммы SHA-256 файлов Docker-образа
и compose.yaml проверены успешно.

Идентификатор загруженного Docker-образа совпадает
с идентификатором в build-info.txt.

## 4. Процедура развёртывания

Развёртывание выполнено из готового релизного артефакта
без повторной сборки Docker-образа.

~~~powershell
docker load -i stroy-market-1.0.0.tar
docker compose -p stroy-market up -d --no-build --wait --wait-timeout 90
docker compose -p stroy-market ps
Invoke-RestMethod http://localhost:8080/health
~~~

Параметры развёртывания:

| Параметр | Значение |
|---|---|
| Compose project | stroy-market |
| Контейнер | stroy-market-web-1 |
| Docker-образ | stroy-market:1.0.0 |
| HTTP-адрес | http://localhost:8080/ |
| Health Check | http://localhost:8080/health |
| Порт | 127.0.0.1:8080 -> 8000/tcp |
| WSGI-сервер | Gunicorn 23.0.0 |
| Docker volume | stroy-market_stroy_data |
| База данных | /data/stroy.sqlite3 |

## 5. Результаты проверок

| Проверка | Результат |
|---|---|
| Автоматические тесты | PASSED, 33/33 |
| Проверки PR #16 | PASSED, 2/2 |
| Рецензирование PR #16 | APPROVED, jtquan |
| Интеграция в main | PASSED |
| CI после интеграции в main | PASSED |
| Публикация GitHub Release | PASSED |
| Проверка SHA-256 | PASSED, 2/2 |
| Загрузка Docker-образа | PASSED |
| Запуск контейнера | PASSED |
| Health Check | HTTP 200, status: ok |
| Миграция V001 | PASSED |
| Миграция V002 | PASSED |
| SQLite integrity_check | ok |
| Количество товаров | 4 |
| Отображение каталога | PASSED |
| Поиск по запросу "арм" | PASSED |

Контейнер находится в состоянии healthy.
Каталог содержит четыре товара с корректными ценами
и единицами измерения.

По запросу "арм" найден товар "Арматура",
цена которого составляет 180,00 руб. за метр.

## 6. Резервное копирование и восстановление

Дата проверки: 26.12.2026.

При первом развёртывании создан новый Docker volume,
поэтому резервное копирование предыдущей рабочей
базы данных не требовалось.

После развёртывания выполнено резервное копирование
текущей базы данных SQLite средствами SQLite Backup API.

Резервная копия сохранена вне Git-репозитория.

- Каталог проверки: backup-check-20261226-215217.
- Файл резервной копии: stroy-backup.sqlite3.
- Размер резервной копии: 20480 байт.
- Восстановленный файл: stroy-restored.sqlite3.

| Проверка восстановления | Результат |
|---|---|
| Создание резервной копии | PASSED |
| Восстановление в отдельный файл | PASSED |
| Целостность восстановленной БД | ok |
| Версии миграций | V001, V002 |
| Количество товаров | 4/4 |
| Сохранность всех записей каталога | PASSED |
| Работоспособность контейнера после проверки | Healthy |

Рабочая база данных при проверке восстановления
не изменялась.

## 7. План отката

План отката подготовлен в документе
docs/rollback_plan_v1.0.0.md.

Проверена возможность резервного копирования
и восстановления данных.

Фактический переход на предыдущую версию
Docker-образа не выполнялся, поскольку v1.0.0
является первым официальным Docker-выпуском.

## 8. Итог

Развёртывание StroyMarket v1.0.0 выполнено успешно.

Приложение доступно по адресу http://localhost:8080/.
Контейнер находится в состоянии healthy.
Целостность базы данных подтверждена.

Для завершения контрольной точки M4 необходимо
выполнить формальное smoke-тестирование TC-07 и TC-08
в рамках задачи SM-36.
