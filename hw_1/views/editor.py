import streamlit as st

st.title("✏️ Редактор датасета")

df = st.session_state.get("df")
if df is None:
    st.warning("Датасет не загружен.")
    st.stop()

st.info(
    f"Изменений сохранено за сессию: **{st.session_state.get('edit_history_count', 0)}**. "
    "Для удобства редактирования отображаются первые 100 записей."
)

editable_cols = [
    "hotel",
    "booking_status",
    "arrival_date_year",
    "country",
    "market_segment",
    "adults",
    "adr",
    "total_nights",
]

subset = df[editable_cols].head(100).copy()

edited_subset = st.data_editor(
    subset,
    num_rows="dynamic",
    width="stretch",
    disabled=["hotel", "arrival_date_year"],
    help="Вы можете изменить цену (adr), страну, количество гостей или добавить новую строку.",
)

col1, col2 = st.columns([1, 2])

with col1:
    if st.button("Сохранить изменения", type="primary", width="stretch"):
        # Обработка некорректных данных при редактировании
        if (edited_subset["adr"] < 0).any():
            st.error("Ошибка валидации: цена за ночь (adr) не может быть отрицательной.")
        elif (edited_subset["adults"] < 0).any() or (edited_subset["total_nights"] < 0).any():
            st.error("Ошибка валидации: количество гостей и ночей не может быть отрицательным.")
        else:
            # Применяем изменения к исходным строкам в session_state
            common_idx = edited_subset.index.intersection(df.index)
            df.loc[common_idx, editable_cols] = edited_subset.loc[common_idx, editable_cols]
            df["estimated_revenue_eur"] = (df["adr"] * df["total_nights"]).round(2)
            st.session_state["df"] = df
            st.session_state["edit_history_count"] += 1
            st.success("Изменения успешно применены и обновлены на всех страницах!")

with col2:
    csv_bytes = edited_subset.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Скачать отредактированный фрагмент (CSV)",
        data=csv_bytes,
        file_name="edited_hotel_bookings.csv",
        mime="text/csv",
    )
