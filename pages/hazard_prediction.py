import pandas as pd
import streamlit as st

from app import VALID_HAZARD_STATUSES, load_data


PREDICTION_TEMPLATE_COLUMNS = [
    "timestamp",
    "mine_area",
    "methane_pct",
    "temperature_c",
    "forecast_horizon_minutes",
    "future_hazard_status",
]


st.title("Hazard Prediction Readiness")
st.warning(
    "Predictions are not enabled. The bundled readings are synthetic, and their "
    "hazard_status describes the same observation rather than a future outcome."
)

try:
    data = load_data()
except (FileNotFoundError, pd.errors.EmptyDataError, ValueError) as error:
    st.error(f"Could not load mine-safety data: {error}")
    st.stop()

status_order = sorted(VALID_HAZARD_STATUSES)
status_counts = (
    data["hazard_status"]
    .value_counts()
    .reindex(status_order, fill_value=0)
    .rename("Observations")
    .to_frame()
)
area_status_counts = pd.crosstab(data["mine_area"], data["hazard_status"]).reindex(
    columns=status_order, fill_value=0
)

metric_columns = st.columns(3)
metric_columns[0].metric("Sample observations", len(data))
metric_columns[1].metric("Mine areas", data["mine_area"].nunique())
metric_columns[2].metric("Current label classes", data["hazard_status"].nunique())
st.caption(
    f"Sample coverage: {data['timestamp'].min():%Y-%m-%d %H:%M} to "
    f"{data['timestamp'].max():%Y-%m-%d %H:%M}"
)

chart_column, table_column = st.columns(2)
with chart_column:
    st.subheader("Current sample label distribution")
    st.bar_chart(status_counts, y_label="Observations")

with table_column:
    st.subheader("Labels by mine area")
    st.dataframe(area_status_counts, width="stretch")

st.subheader("Prepare data for a future model")
st.markdown(
    """
    A forecasting dataset needs sensor readings at `timestamp` and a verified
    `future_hazard_status` measured after a defined `forecast_horizon_minutes`.
    Define the forecast horizon and label process with qualified mine-safety
    personnel before collecting training data. Keep representative examples
    across areas and time, then evaluate on a later time period before considering
    any operational use.
    """
)

template = pd.DataFrame(columns=PREDICTION_TEMPLATE_COLUMNS).to_csv(index=False)
st.download_button(
    "Download prediction data template",
    data=template,
    file_name="coalguard_prediction_data_template.csv",
    mime="text/csv",
)