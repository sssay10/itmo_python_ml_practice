"""Проектные Prometheus-счётчики (процесс API; скрейпятся с /metrics)."""

from __future__ import annotations

from prometheus_client import Counter

prediction_jobs_enqueued_total = Counter(
    "wine_ml_prediction_jobs_enqueued_total",
    "Новые задачи предсказания поставлены в очередь (Celery).",
)

prediction_jobs_idempotent_hits_total = Counter(
    "wine_ml_prediction_jobs_idempotent_hits_total",
    "Повторный POST /predictions с тем же Idempotency-Key (дедупликация).",
)

billing_topup_requests_total = Counter(
    "wine_ml_billing_topup_requests_total",
    "Вызовы POST /billing/topup (stub).",
)

billing_topup_credits_total = Counter(
    "wine_ml_billing_topup_credits_total",
    "Сумма начисленных кредитов через topup (value_int).",
)

admin_loyalty_recalc_total = Counter(
    "wine_ml_admin_loyalty_recalc_total",
    "Ручной пересчёт лояльности (admin API).",
)

admin_loyalty_tier_updates_total = Counter(
    "wine_ml_admin_loyalty_tier_updates_total",
    "PATCH уровня лояльности (скидка/порог).",
)

admin_base_price_updates_total = Counter(
    "wine_ml_admin_base_prediction_price_updates_total",
    "PATCH базовой цены предсказания в кредитах.",
)
