# Wine ML Practice

Репозиторий с **ML-сервисом** на Python: REST API для асинхронных предсказаний качества вина (регрессия по датасету Wine Quality), JWT-аутентификация, биллинг внутренними кредитами, логикой лояльности (уровни и скидки), Streamlit-клиент, Prometheus и Grafana.

## Состав

- **API** (FastAPI): регистрация/логин, профиль, очередь предсказаний (ответ 202, задачи в Celery), биллинг (пополнение, история транзакций), админ-эндпоинты для тиров лояльности и базовой цены.
- **БД**: PostgreSQL, миграции Alembic.
- **Очередь**: Redis, Celery worker; Celery beat — ежемесячный пересчёт лояльности.
- **ML**: пайплайн scikit-learn из `joblib`; ноутбук обучения — `notebooks/wine_quality_training.ipynb`. При отсутствии файла артефакта используется детерминированная заглушка.
- **UI**: Streamlit в каталоге `streamlit_app/` — демо-панель и панель администратора (лояльность, базовая цена, пересчёт уровней).
- **Наблюдаемость**: эндпоинт `/metrics` у API, Prometheus, Grafana; JSON-дашборды лежат в `docker/grafana/dashboards/` (экспорт описан в `docker/grafana/dashboards/README.txt`).

## Docker Compose

Из корня репозитория:

```bash
cp .env.example .env
docker compose up --build -d
```

- Контейнер **`migrate`** один раз выполняет `alembic upgrade head` (схема, сиды, админ).
- Данные PostgreSQL монтируются в **`data/pg_data`**.

### Сервисы и URL

| Сервис     | URL по умолчанию      | Примечание |
|------------|----------------------|------------|
| API        | http://localhost:8000 | Swagger: `/docs`, OpenAPI: `/openapi.json` |
| Streamlit  | http://localhost:8501 | В compose задаётся `STREAMLIT_API_BASE_URL` |
| Prometheus | http://localhost:9090 | Скрейп цели `backend:8000/metrics` |
| Grafana    | http://localhost:3000 | Учётная запись по умолчанию: `admin` / `admin` |
| PostgreSQL | `localhost:5432`    | БД `wine_ml`; пользователь и пароль — в `docker-compose.yml` |
| Redis      | `localhost:6379`    | Брокер Celery |

### Сид-администратор

После миграций в БД есть пользователь:

- **Email:** `wine-ml-admin@example.com`
- **Пароль:** `AdminDevChangeMe!`

Под этим аккаунтом в Streamlit открывается панель администратора.

## ML-артефакт

- Файл по умолчанию: `backend/app/ml/artifacts/wine_quality_model.joblib`.
- Путь к файлу задаётся переменной **`MODEL_ARTIFACT_PATH`** в `.env`.
- Версия модели для ответов API — **`MODEL_VERSION`** в `.env`.

## Тесты

```bash
uv sync --group dev --group backend --group alembic
uv run pytest
```

## Мониторинг

- Метрики HTTP и бизнес-счётчики с префиксом `wine_ml_*` отдаются с **`/metrics`**, когда **`EXPOSE_METRICS=true`**.
- Grafana читает провижининг из `docker/grafana/provisioning/` и дашборды из `docker/grafana/dashboards/`.
- Состояние Grafana и TSDB Prometheus в compose пишется в **`data/grafana`** и **`data/prometheus`**; каталог **`data/`** в `.gitignore`.

## Структура репозитория

| Путь | Содержимое |
|------|------------|
| `backend/app/` | FastAPI: роуты, схемы, сервисы, ML |
| `backend/workers/` | Celery: предсказания, пересчёт лояльности |
| `alembic/` | Миграции БД |
| `streamlit_app/` | Streamlit UI, свой `pyproject.toml` |
| `docker/` | Dockerfile’ы, Prometheus, Grafana, init SQL |
| `notebooks/` | Обучение модели |
| `tests/` | Pytest: unit и integration |
