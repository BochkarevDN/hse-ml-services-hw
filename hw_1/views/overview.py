import streamlit as st

st.title("🏨 Обзор бронирований отелей")

df = st.session_state.get("df")
if df is None:
    st.warning("Датасет не загружен. Загрузите CSV/Excel файл в боковой панели.")
    st.stop()

currency = st.session_state["currency"]
rate = st.session_state["rates"][currency]

# Инициализация состояния фильтров (session_state — Сценарий 2)
hotels_all = sorted(df["hotel"].unique().tolist())
years_all = sorted(df["arrival_date_year"].unique().tolist())
max_adr_val = int(df["adr"].max())

if "filter_hotels" not in st.session_state:
    st.session_state["filter_hotels"] = hotels_all
if "filter_status" not in st.session_state:
    st.session_state["filter_status"] = "Все"
if "filter_adr" not in st.session_state:
    st.session_state["filter_adr"] = (0, max_adr_val)
if "filter_country" not in st.session_state:
    st.session_state["filter_country"] = ""
if "filter_only_repeat" not in st.session_state:
    st.session_state["filter_only_repeat"] = False


# Callback-функция для сброса фильтров
def reset_filters() -> None:
    st.session_state["filter_hotels"] = hotels_all
    st.session_state["filter_status"] = "Все"
    st.session_state["filter_adr"] = (0, max_adr_val)
    st.session_state["filter_country"] = ""
    st.session_state["filter_only_repeat"] = False


with st.expander("Фильтры выборки", expanded=True):
    col1, col2, col3 = st.columns(3)

    with col1:
        # Виджет 2 (multiselect) + доп. параметр placeholder
        selected_hotels = st.multiselect(
            "Тип отеля",
            options=hotels_all,
            key="filter_hotels",
            placeholder="Выберите один или несколько отелей...",
        )

    with col2:
        # Виджет 3 (radio) + доп. параметр horizontal
        selected_status = st.radio(
            "Статус бронирования",
            options=["Все", "Подтверждено", "Отменено"],
            horizontal=True,
            key="filter_status",
        )

    with col3:
        # Виджет 4 (text_input) + доп. параметр placeholder и max_chars
        country_query = st.text_input(
            "Код страны (например, PRT, GBR, FRA)",
            key="filter_country",
            placeholder="Оставьте пустым для всех стран",
            max_chars=10,
        )

    col4, col5, col6 = st.columns([2, 1, 1])

    with col4:
        # Виджет 5 (slider) + доп. параметры step и format
        adr_range = st.slider(
            "Диапазон цены за ночь (ADR в EUR)",
            min_value=0,
            max_value=max_adr_val,
            step=5,
            format="%d €",
            key="filter_adr",
        )

    with col5:
        # Виджет 6 (checkbox)
        only_repeat = st.checkbox(
            "Только повторные гости",
            key="filter_only_repeat",
            help="Показать только гостей, которые ранее уже останавливались в отеле.",
        )

    with col6:
        st.write("")
        # Кнопка с Callback-функцией
        st.button("Сбросить фильтры", on_click=reset_filters, width="stretch")

# Фильтрация DataFrame
filtered = df[
    (df["hotel"].isin(selected_hotels))
    & (df["adr"] >= adr_range[0])
    & (df["adr"] <= adr_range[1])
].copy()

if selected_status != "Все":
    filtered = filtered[filtered["booking_status"] == selected_status]

if country_query.strip():
    filtered = filtered[
        filtered["country"].str.contains(country_query.strip().upper(), na=False)
    ]

if only_repeat:
    filtered = filtered[filtered["is_repeated_guest"] == 1]

# Сохраняем отфильтрованный датасет для страницы графиков
st.session_state["filtered_df"] = filtered

if filtered.empty:
    st.warning("По заданным фильтрам ничего не найдено. Попробуйте изменить условия.")
    st.stop()

# Ключевые метрики с пересчётом в выбранную валюту
m1, m2, m3, m4 = st.columns(4)
avg_adr = filtered["adr"].mean() * rate
total_rev = filtered["estimated_revenue_eur"].sum() * rate
cancel_rate = filtered["is_canceled"].mean() * 100

m1.metric("Бронирований в выборке", f"{len(filtered):,}".replace(",", " "))
m2.metric(f"Средняя цена за ночь ({currency})", f"{avg_adr:,.2f}")
m3.metric(f"Оценка выручки ({currency})", f"{total_rev / 1e6:,.2f} млн")
m4.metric("Доля отмен", f"{cancel_rate:.1f}%")

st.subheader("Сводка по типам отелей (группировка и сортировка)")
summary = (
    filtered.groupby("hotel", as_index=False)
    .agg(
        bookings=("is_canceled", "count"),
        cancel_rate_pct=("is_canceled", lambda s: round(s.mean() * 100, 1)),
        avg_adr_eur=("adr", "mean"),
        avg_nights=("total_nights", "mean"),
    )
    .sort_values(by="bookings", ascending=False)
)
summary[f"avg_adr_{currency.lower()}"] = (summary["avg_adr_eur"] * rate).round(2)
st.dataframe(summary, width="stretch", hide_index=True)

st.subheader("Просмотр данных (первые 200 строк)")
display_cols = [
    "hotel",
    "booking_status",
    "arrival_date_year",
    "arrival_date_month",
    "country",
    "market_segment",
    "total_nights",
    "total_guests",
    "adr",
    "estimated_revenue_eur",
]
st.dataframe(filtered[display_cols].head(200), width="stretch")
