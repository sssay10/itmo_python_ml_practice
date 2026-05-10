from __future__ import annotations

import os
import time
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

import httpx
import streamlit as st

API_BASE = os.environ.get("STREAMLIT_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def _headers() -> dict[str, str]:
    token = st.session_state.get("token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def _client() -> httpx.Client:
    return httpx.Client(base_url=API_BASE, headers=_headers(), timeout=30.0)


def init_session() -> None:
    if "token" not in st.session_state:
        st.session_state.token = None


def login(email: str, password: str) -> bool:
    try:
        with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
            r = c.post("/api/v1/auth/login", json={"email": email, "password": password})
            r.raise_for_status()
            data = r.json()
        st.session_state.token = data["access_token"]
        return True
    except httpx.HTTPStatusError as e:
        st.error(f"Ошибка входа: {e.response.status_code} — {e.response.text}")
    except httpx.RequestError as e:
        st.error(f"Нет связи с API ({API_BASE}): {e}")
    return False


def register(email: str, password: str) -> bool:
    try:
        with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
            r = c.post("/api/v1/auth/register", json={"email": email, "password": password})
            r.raise_for_status()
            data = r.json()
        st.session_state.token = data["access_token"]
        return True
    except httpx.HTTPStatusError as e:
        st.error(f"Ошибка регистрации: {e.response.status_code} — {e.response.text}")
    except httpx.RequestError as e:
        st.error(f"Нет связи с API ({API_BASE}): {e}")
    return False


def fetch_me() -> dict[str, Any] | None:
    try:
        with _client() as c:
            r = c.get("/api/v1/users/me")
            r.raise_for_status()
            return r.json()
    except httpx.HTTPStatusError:
        st.session_state.token = None
        return None
    except httpx.RequestError as e:
        st.warning(f"Не удалось загрузить профиль: {e}")
        return None


def poll_job(job_id: UUID) -> dict[str, Any]:
    with _client() as c:
        last: dict[str, Any] = {}
        for _ in range(120):
            r = c.get(f"/api/v1/predictions/{job_id}")
            r.raise_for_status()
            last = r.json()
            if last["status"] in ("succeeded", "failed"):
                return last
            time.sleep(0.4)
        return last


def render_admin_loyalty_section() -> None:
    """Базовая цена, пороги и скидки по тирам, пересчёт (только для JWT с ролью admin)."""
    st.subheader("Базовая цена предсказания")
    st.caption(
        "Кредиты до скидки лояльности. Используется воркером при списании за успешное предсказание."
    )
    try:
        with _client() as c:
            br = c.get("/api/v1/admin/billing/base-prediction-price")
            br.raise_for_status()
            base_row = br.json()
    except httpx.HTTPStatusError as e:
        st.error(f"{e.response.status_code}: {e.response.text}")
        return
    except httpx.RequestError as e:
        st.error(f"Запрос к API: {e}")
        return

    base_cur = int(base_row["value_int"])
    bc1, bc2 = st.columns([3, 1])
    with bc1:
        new_base = st.number_input(
            "Кредитов за предсказание (база)",
            min_value=1,
            max_value=1_000_000,
            value=base_cur,
            step=1,
            key="admin_base_prediction_price",
        )
    with bc2:
        st.write("")
        st.write("")
        if st.button("Сохранить базовую цену", key="admin_save_base_price"):
            if int(new_base) == base_cur:
                st.info("Значение не изменилось.")
            else:
                try:
                    with _client() as c:
                        pr = c.patch(
                            "/api/v1/admin/billing/base-prediction-price",
                            json={"value_int": int(new_base)},
                        )
                        pr.raise_for_status()
                    st.success("Базовая цена обновлена.")
                    st.rerun()
                except httpx.HTTPStatusError as e:
                    st.error(e.response.text)

    st.divider()
    st.subheader("Уровни лояльности")
    st.caption(
        "Порог — минимум успешных предсказаний за выбранный месяц пересчёта для попадания в уровень "
        "(см. правила в коде: берётся наивысший подходящий тир). Скидка — процент от базовой цены; "
        "после сохранения скидки обновляется кэш у всех пользователей на этом уровне."
    )
    try:
        with _client() as c:
            r = c.get("/api/v1/admin/loyalty-tiers")
            r.raise_for_status()
            tiers: list[dict[str, Any]] = r.json()
    except httpx.HTTPStatusError as e:
        st.error(f"{e.response.status_code}: {e.response.text}")
        return
    except httpx.RequestError as e:
        st.error(f"Запрос к API: {e}")
        return

    for t in tiers:
        tid = int(t["id"])
        with st.container(border=True):
            st.markdown(f"**{t['display_name']}** (`{t['code']}`)")
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                new_min = st.number_input(
                    "Порог (успехов в месяц)",
                    min_value=0,
                    max_value=1_000_000,
                    value=int(t["min_successful_predictions_in_month"]),
                    step=1,
                    key=f"admin_min_succ_{tid}",
                )
            with c2:
                new_pct = st.number_input(
                    "Скидка, %",
                    min_value=0,
                    max_value=100,
                    value=int(t["discount_percent"]),
                    step=1,
                    key=f"admin_discount_{tid}",
                )
            with c3:
                st.write("")
                st.write("")
                if st.button("Сохранить", key=f"admin_save_tier_{tid}"):
                    patch: dict[str, int] = {}
                    if int(new_min) != int(t["min_successful_predictions_in_month"]):
                        patch["min_successful_predictions_in_month"] = int(new_min)
                    if int(new_pct) != int(t["discount_percent"]):
                        patch["discount_percent"] = int(new_pct)
                    if not patch:
                        st.info("Нет изменений.")
                    else:
                        try:
                            with _client() as c:
                                pr = c.patch(
                                    f"/api/v1/admin/loyalty-tiers/{tid}",
                                    json=patch,
                                )
                                pr.raise_for_status()
                            st.success("Уровень обновлён.")
                            st.rerun()
                        except httpx.HTTPStatusError as e:
                            st.error(e.response.text)

    st.divider()
    st.subheader("Пересчёт уровней")
    now_utc = datetime.now(tz=UTC)
    activity_month = date(now_utc.year, now_utc.month, 1)
    st.caption(
        f"Тиры пересчитываются по числу **успешных предсказаний за текущий месяц** "
        f"(**{activity_month.isoformat()}**, UTC) — те же счётчики, что ведёт API при списании, "
        "чтобы уровень и скидка обновлялись сразу после накопления активности."
    )

    if st.button("Запустить пересчёт лояльности", type="primary", key="admin_recalc_loyalty"):
        body = {"activity_month": activity_month.isoformat()}
        try:
            with st.spinner("Пересчёт…"):
                with _client() as c:
                    r = c.post("/api/v1/admin/loyalty/recalculate", json=body)
                    r.raise_for_status()
                    out = r.json()
            st.success(
                f"Готово: обновлено пользователей **{out['users_updated']}**, "
                f"месяц статистики **{out['activity_month']}**."
            )
        except httpx.HTTPStatusError as e:
            st.error(e.response.text)
        except httpx.RequestError as e:
            st.error(str(e))


def main() -> None:
    st.set_page_config(page_title="Wine ML — демо", layout="wide")
    init_session()

    st.title("Wine ML — демо-панель")
    st.caption(f"API: `{API_BASE}`")

    with st.sidebar:
        st.subheader("Аккаунт")
        if st.session_state.token:
            if st.button("Выйти"):
                st.session_state.token = None
                st.session_state.pop("pred_result", None)
                st.rerun()
        else:
            tab_login, tab_reg = st.tabs(["Вход", "Регистрация"])
            with tab_login:
                le = st.text_input("Email", key="login_email")
                lp = st.text_input("Пароль", type="password", key="login_pw")
                if st.button("Войти"):
                    if le and lp and login(le, lp):
                        st.rerun()
            with tab_reg:
                re = st.text_input("Email ", key="reg_email")
                rp = st.text_input("Пароль (≥8 символов)", type="password", key="reg_pw")
                if st.button("Зарегистрироваться"):
                    if re and rp and register(re, rp):
                        st.rerun()

    if not st.session_state.token:
        st.info("Войдите или зарегистрируйтесь в боковой панели.")
        return

    me = fetch_me()
    if me is None:
        st.error("Сессия сброшена — войдите снова.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Баланс кредитов", me["balance_credits"])
    c2.metric("Email", me["email"])
    c3.metric("Роль", me["role"])

    if me.get("role") == "admin":
        st.divider()
        with st.expander("Панель администратора — лояльность", expanded=True):
            render_admin_loyalty_section()

    st.divider()

    col_left, col_right = st.columns([2, 1])

    with col_right:
        st.subheader("Пополнение (stub)")
        amt = st.number_input("Кредиты", min_value=1, value=50, step=1)
        ref = st.text_input("Комментарий / reference", value="streamlit-demo")
        if st.button("Пополнить баланс"):
            try:
                with _client() as c:
                    r = c.post(
                        "/api/v1/billing/topup",
                        json={"amount_credits": int(amt), "reference": ref or None},
                    )
                    r.raise_for_status()
                    out = r.json()
                st.success(f"Новый баланс: **{out['new_balance']}**")
                st.rerun()
            except httpx.HTTPStatusError as e:
                st.error(e.response.text)

        st.subheader("Последние транзакции")
        try:
            with _client() as c:
                r = c.get("/api/v1/billing/transactions", params={"limit": 15})
                r.raise_for_status()
                txs = r.json()
            if txs:
                st.dataframe(txs, use_container_width=True, hide_index=True)
            else:
                st.caption("Пока нет операций.")
        except httpx.HTTPStatusError as e:
            st.error(e.response.text)

    with col_left:
        st.subheader("Предсказание качества вина")
        st.caption("Признаки в стиле датасета Wine Quality (красное вино). После отправки задача выполняется в Celery — подождите пару секунд.")

        if "pred_result" not in st.session_state:
            st.session_state.pred_result = None

        with st.form("predict"):
            fc1, fc2 = st.columns(2)
            fixed_acidity = fc1.number_input("fixed acidity", value=7.4, format="%.4f")
            volatile_acidity = fc2.number_input("volatile acidity", value=0.7, format="%.4f")
            fc3, fc4 = st.columns(2)
            citric_acid = fc3.number_input("citric acid", value=0.0, format="%.4f")
            residual_sugar = fc4.number_input("residual sugar", value=1.9, format="%.4f")
            fc5, fc6 = st.columns(2)
            chlorides = fc5.number_input("chlorides", value=0.076, format="%.6f")
            free_so2 = fc6.number_input("free sulfur dioxide", value=11.0, format="%.2f")
            fc7, fc8 = st.columns(2)
            total_so2 = fc7.number_input("total sulfur dioxide", value=34.0, format="%.2f")
            density = fc8.number_input("density", value=0.9978, format="%.4f")
            fc9, fc10 = st.columns(2)
            ph = fc9.number_input("pH", value=3.51, format="%.4f")
            sulphates = fc10.number_input("sulphates", value=0.56, format="%.4f")
            alcohol = st.number_input("alcohol", value=9.4, format="%.4f")

            submitted = st.form_submit_button("Отправить предсказание")

        if submitted:
            payload = {
                "fixed_acidity": fixed_acidity,
                "volatile_acidity": volatile_acidity,
                "citric_acid": citric_acid,
                "residual_sugar": residual_sugar,
                "chlorides": chlorides,
                "free_sulfur_dioxide": free_so2,
                "total_sulfur_dioxide": total_so2,
                "density": density,
                "ph": ph,
                "sulphates": sulphates,
                "alcohol": alcohol,
            }
            try:
                with _client() as c:
                    r = c.post("/api/v1/predictions", json=payload)
                    r.raise_for_status()
                    created = r.json()
                job_id = UUID(created["job_id"])
                status_q = created["status"]
                st.info(f"Задача **{job_id}** поставлена в очередь (`{status_q}`).")

                with st.spinner("Ожидание результата от воркера…"):
                    result = poll_job(job_id)

                if result["status"] == "succeeded":
                    st.success(
                        f"**Качество (оценка):** `{result.get('predicted_quality')}` — "
                        f"списано кредитов: **{result.get('credits_charged')}** "
                        f"(база {result.get('base_price_credits')}, скидка {result.get('discount_percent_applied')}%, "
                        f"уровень `{result.get('loyalty_tier_code_snapshot')}`)"
                    )
                else:
                    st.error(result.get("error_message") or "Неизвестная ошибка")
                st.session_state.pred_result = result
            except httpx.HTTPStatusError as e:
                st.error(f"{e.response.status_code}: {e.response.text}")

        if st.session_state.pred_result:
            with st.expander("Последний ответ API (полный JSON)", expanded=False):
                st.json(st.session_state.pred_result)


main()
