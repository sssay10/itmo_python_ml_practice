-- Создаётся только при первом запуске тома Postgres (docker-entrypoint-initdb.d).
-- Отдельная БД для pytest integration — не трогает ``wine_ml`` с вашими пользователями.

CREATE DATABASE wine_ml_test;
