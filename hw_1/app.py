import streamlit as st
from utils import ensure_data_loaded, fetch_exchange_rates, load_and_clean_data

st.set_page_config(
    page_title="Hotel Booking Analytics",
    page_icon="🏨",
    layout="wide",
)

# Инициализация session_state (Сценарий 1: хранение настроек валюты и датасета)
if "currency" not in st.session_state:
    st.session_state["currency"] = "EUR"
if "edit_history_count" not in st.session_state:
    st.session_state["edit_history_count"] = 0

rates, api_ok = fetch_exchange_rates("EUR")
st.session_state["rates"] = rates
st.session_state["api_ok"] = api_ok

with st.sidebar:
    st.header("Настройки сервиса")

    # Виджет 1 (selectbox) + доп. параметр help
    st.session_state["currency"] = st.selectbox(
        "Валюта отображения цен",
        options=list(rates.keys()),
        index=list(rates.keys()).index(st.session_state["currency"]),
        help="Цены в датасете указаны в EUR и пересчитываются по актуальному курсу API.",
    )

    current_rate = rates[st.session_state["currency"]]
    if api_ok:
        st.caption(f"Курс API: 1 EUR = {current_rate:.2f} {st.session_state['currency']}")
    else:
        st.warning("API курсов недоступен — используются резервные значения.")

    st.divider()

    # Загрузка пользовательского файла (важно для деплоя и проверки обработки ошибок)
    uploaded_file = st.file_uploader(
        "Загрузить CSV/Excel датасет",
        type=["csv", "xlsx"],
        help="Если локальный файл отсутствует или вы хотите проверить свой датасет, загрузите его здесь.",
    )
    if uploaded_file is not None:
        try:
            st.session_state["df"] = load_and_clean_data(uploaded_file)
            st.session_state["data_source_name"] = uploaded_file.name
            st.success(f"Загружен файл: {uploaded_file.name}")
        except Exception as exc:
            st.error(f"Некорректный файл: {exc}")

ensure_data_loaded()

# Многостраничная навигация
pages = [
    st.Page("views/overview.py", title="Обзор и фильтры", icon="📊", default=True),
    st.Page("views/analytics.py", title="Визуализация Plotly", icon="📈"),
    st.Page("views/editor.py", title="Редактор данных", icon="✏️"),
]
pg = st.navigation(pages)
pg.run()
