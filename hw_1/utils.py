from pathlib import Path
import pandas as pd
import requests
import streamlit as st

REQUIRED_COLUMNS = {
    "hotel",
    "is_canceled",
    "lead_time",
    "arrival_date_year",
    "arrival_date_month",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "adr",
    "country",
    "market_segment",
}

DEFAULT_DATA_PATH = Path(__file__).parent / "data" / "hotel_bookings.csv"


@st.cache_data(ttl=3600, max_entries=3, show_spinner="Загрузка и предобработка датасета...")
def load_and_clean_data(file_source) -> pd.DataFrame:
    """Загружает CSV/Excel, проверяет структуру и выполняет базовую очистку."""
    if isinstance(file_source, (str, Path)):
        path = Path(file_source)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {path}")
        if path.suffix.lower() in {".xlsx", ".xls"}:
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path)
    else:
        if file_source.name.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_source)
        else:
            df = pd.read_csv(file_source)

    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        raise ValueError(
            f"В файле отсутствуют обязательные столбцы: {', '.join(sorted(missing_cols))}"
        )

    # 1. Обработка пропусков
    df["children"] = df["children"].fillna(0)
    df["country"] = df["country"].fillna("Unknown")
    df["agent"] = df["agent"].fillna(0)
    df["company"] = df["company"].fillna(0)

    # 2. Фильтрация некорректных значений цены (отрицательный ADR и выбросы > 1000 EUR)
    df = df[(df["adr"] >= 0) & (df["adr"] <= 1000)].copy()

    # 3. Создание новых столбцов
    df["total_nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df["total_guests"] = df["adults"] + df["children"] + df.get("babies", 0)
    df["estimated_revenue_eur"] = (df["adr"] * df["total_nights"]).round(2)
    df["booking_status"] = df["is_canceled"].map({0: "Подтверждено", 1: "Отменено"})

    return df


@st.cache_data(ttl=1800, max_entries=5, show_spinner="Получение актуальных курсов валют...")
def fetch_exchange_rates(base_currency: str = "EUR") -> tuple[dict[str, float], bool]:
    """Запрашивает курсы валют через внешний API. Возвращает (словарь курсов, флаг успеха)."""
    fallback_rates = {"EUR": 1.0, "USD": 1.08, "RUB": 105.0, "GBP": 0.85}
    url = f"https://open.er-api.com/v6/latest/{base_currency}"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        payload = response.json()
        if payload.get("result") == "success" and "rates" in payload:
            rates = payload["rates"]
            return {
                "EUR": float(rates.get("EUR", 1.0)),
                "USD": float(rates.get("USD", 1.08)),
                "RUB": float(rates.get("RUB", 105.0)),
                "GBP": float(rates.get("GBP", 0.85)),
            }, True
    except (requests.RequestException, ValueError, KeyError):
        pass
    return fallback_rates, False


def ensure_data_loaded() -> pd.DataFrame | None:
    """Возвращает DataFrame из session_state или загружает локальный файл."""
    if "df" in st.session_state and st.session_state["df"] is not None:
        return st.session_state["df"]

    if DEFAULT_DATA_PATH.exists():
        try:
            st.session_state["df"] = load_and_clean_data(DEFAULT_DATA_PATH)
            st.session_state["data_source_name"] = DEFAULT_DATA_PATH.name
            return st.session_state["df"]
        except Exception as exc:
            st.error(f"Ошибка при чтении локального файла: {exc}")
            return None
    return None
