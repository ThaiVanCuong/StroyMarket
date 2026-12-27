# StroyMarket

Интернет-магазин строительных материалов.

Учебный проект по дисциплине «Программная инженерия».

## 1. Функциональность

- Просмотр каталога строительных материалов.
- Отображение названия, описания и цены товара.
- Отображение единиц измерения.
- Поиск товаров по названию без учёта регистра.
- Сброс результатов поиска.

## 2. Технологии

- Python 3.11
- Flask
- SQLite
- Pytest
- Docker и Docker Compose
- GitHub Actions
- Jira

## 3. Локальный запуск

Требования: Git и Python 3.11.

~~~powershell
git clone --branch v1.0.0 --single-branch https://github.com/ThaiVanCuong/StroyMarket.git
cd StroyMarket


py -3.11 -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

python -m scripts.init_db

python -m flask --app app:create_app run
~~~

Каталог доступен по адресу:

http://localhost:5000/

Проверка состояния приложения:

http://localhost:5000/health

## 4. Автоматизированное тестирование

~~~powershell
python -m pytest -v
~~~

Для версии v1.0.0 предусмотрено 33 автоматизированных теста.

## 5. Развёртывание официального релиза

Требования: запущенный Docker Desktop и Docker Compose.

Официальный релиз:

https://github.com/ThaiVanCuong/StroyMarket/releases/tag/v1.0.0

Необходимо скачать файлы релизного пакета:

- stroy-market-1.0.0.tar
- compose.yaml
- SHA256SUMS.txt
- build-info.txt

В каталоге релизного пакета проверить контрольные суммы:

~~~powershell
Get-FileHash .\stroy-market-1.0.0.tar -Algorithm SHA256

Get-FileHash .\compose.yaml -Algorithm SHA256

Get-Content .\SHA256SUMS.txt
~~~

Полученные значения должны совпадать с опубликованными
контрольными суммами.

Загрузка образа и запуск приложения:

~~~powershell
docker load -i stroy-market-1.0.0.tar

docker compose -p stroy-market up -d --no-build --wait --wait-timeout 90

docker compose -p stroy-market ps

Invoke-RestMethod http://localhost:8080/health
~~~

Каталог доступен по адресу:

http://localhost:8080/

Ожидаемый результат Health Check:

~~~json
{"application":"StroyMarket","status":"ok"}
~~~

Остановка приложения с сохранением данных:

~~~powershell
docker compose -p stroy-market down
~~~

Не следует использовать параметр -v, если необходимо
сохранить существующие данные.

## 6. База данных

Используется SQLite.

Миграции:

- V001 — создание исходной схемы базы данных.
- V002 — добавление единиц измерения товаров.

Цены хранятся в целых копейках.

При развёртывании в Docker база данных хранится
в постоянном томе stroy_data.

## 7. Структура репозитория

- app/ — исходный код приложения.
- migrations/ — SQL-миграции.
- scripts/ — служебные скрипты.
- tests/ — автоматизированные тесты.
- docs/ — документация проекта.
- .github/workflows/ — CI и Release Workflow.
- Dockerfile — описание Docker-образа.
- compose.yaml — конфигурация развёртывания.

## 8. Документация проекта

- [Ручные тест-кейсы](docs/manual_test_cases.md)
- [Отчёт о тестировании Sprint 1](docs/test_report_sprint1.md)
- [Отчёт о тестировании Sprint 2](docs/test_report_sprint2.md)
- [Отчёт о тестировании Sprint 3](docs/test_report_sprint3.md)
- [Release Notes](docs/release_notes_v1.0.0.md)
- [Release Quality Gate](docs/release_quality_gate_v1.0.0.md)
- [Rollback Plan](docs/rollback_plan_v1.0.0.md)
- [Deployment Record](docs/deployment_record_v1.0.0.md)
- [Smoke Test Report](docs/smoke_test_report_v1.0.0.md)
- [Итоговый отчёт о приёмке](docs/final_acceptance_report_v1.0.0.md)

## 9. Управление проектом

Jira:

https://tvc30191202.atlassian.net/browse/SM

GitHub:

https://github.com/ThaiVanCuong/StroyMarket

Версии проекта:

- v0.1.0 — каталог товаров.
- v0.2.0 — единицы измерения.
- v1.0.0 — поиск и официальный релиз.
