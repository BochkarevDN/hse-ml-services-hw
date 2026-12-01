import pandas as pd
import plotly.express as px
import streamlit as st

st.title("📈 Интерактивная аналитика (Plotly)")

df = st.session_state.get("filtered_df")
if df is None:
    df = st.session_state.get("df")

if df is None or df.empty:
    st.warning("Нет данных для визуализации. Проверьте загрузку и фильтры.")
    st.stop()

currency = st.session_state["currency"]
rate = st.session_state["rates"][currency]

work_df = df.copy()
work_df["adr_converted"] = (work_df["adr"] * rate).round(2)

MONTH_ORDER = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# 1. Линейный график (Line chart): динамика бронирований по месяцам
st.subheader("1. Сезонность бронирований по месяцам")
monthly = (
    work_df.groupby(["arrival_date_month", "hotel"], as_index=False)
    .size()
    .rename(columns={"size": "bookings"})
)
monthly["arrival_date_month"] = pd.Categorical(
    monthly["arrival_date_month"], categories=MONTH_ORDER, ordered=True
)
monthly = monthly.sort_values("arrival_date_month")

fig_line = px.line(
    monthly,
    x="arrival_date_month",
    y="bookings",
    color="hotel",
    markers=True,
    labels={"arrival_date_month": "Месяц", "bookings": "Кол-во бронирований", "hotel": "Отель"},
)
st.plotly_chart(fig_line, width="stretch")

col1, col2 = st.columns(2)

# 2. Столбчатый график (Bar chart): сегменты рынка и отмены
with col1:
    st.subheader("2. Сегменты рынка по статусу")
    seg = (
        work_df.groupby(["market_segment", "booking_status"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
    fig_bar = px.bar(
        seg,
        x="market_segment",
        y="count",
        color="booking_status",
        barmode="group",
        labels={"market_segment": "Сегмент", "count": "Бронирования", "booking_status": "Статус"},
    )
    st.plotly_chart(fig_bar, width="stretch")

# 3. Ящик с усами (Box plot): распределение цены за ночь
with col2:
    st.subheader(f"3. Распределение цены за ночь ({currency})")
    sample_df = work_df.sample(min(15000, len(work_df)), random_state=42)
    fig_box = px.box(
        sample_df,
        x="hotel",
        y="adr_converted",
        color="booking_status",
        labels={"hotel": "Тип отеля", "adr_converted": f"ADR ({currency})", "booking_status": "Статус"},
    )
    st.plotly_chart(fig_box, width="stretch")

# 4. Горизонтальный барчарт: Топ-10 стран по количеству бронирований
st.subheader("4. Топ-10 стран гостей")
top_countries = (
    work_df["country"]
    .value_counts()
    .head(10)
    .reset_index()
    .rename(columns={"country": "Страна", "count": "Бронирования"})
)
fig_countries = px.bar(
    top_countries,
    x="Бронирования",
    y="Страна",
    orientation="h",
    text_auto=True,
)
fig_countries.update_layout(yaxis={"categoryorder": "total ascending"})
st.plotly_chart(fig_countries, width="stretch")
