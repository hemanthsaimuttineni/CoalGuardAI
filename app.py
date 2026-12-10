from pathlib import Path

import pandas as pd
import streamlit as st  # pyright: ignore[reportMissingImports]


DATA_FILE = Path(__file__).parent / "data" / "mining_safety_data.csv"
REQUIRED_COLUMNS = {
    "timestamp",
    "mine_area",
    "methane_pct",
    "temperature_c",
    "hazard_status",
}
VALID_HAZARD_STATUSES = {"Normal", "Elevated", "Critical"}
ALERT_COLUMNS = ["Timestamp", "Mine area", "Reading", "Rule"]


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load and validate the sample mine-safety observations."""
    data = pd.read_csv(DATA_FILE)
    missing_columns = REQUIRED_COLUMNS.difference(data.columns)
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing_columns))}")
    if data.empty:
        raise ValueError("The mine-safety CSV has no observations.")

    data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce")
    if data["timestamp"].isna().any():
        raise ValueError("Every observation must have a valid timestamp.")

    for column in ("methane_pct", "temperature_c"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
        if data[column].isna().any():
            raise ValueError(f"Every observation must have a numeric {column} value.")

    data["mine_area"] = data["mine_area"].astype("string").str.strip()
    if data["mine_area"].isna().any() or data["mine_area"].eq("").any():
        raise ValueError("Every observation must name a mine area.")

    invalid_statuses = set(data["hazard_status"].dropna()).difference(VALID_HAZARD_STATUSES)
    if data["hazard_status"].isna().any() or invalid_statuses:
        raise ValueError(
            "Hazard status must be Normal, Elevated, or Critical."
        )

    return data.sort_values("timestamp")


def find_threshold_alerts(
    data: pd.DataFrame,
    methane_threshold: float | None,
    temperature_threshold: float | None,
) -> pd.DataFrame:
    """Return readings that exceed explicitly configured demo thresholds."""
    alerts = []
    rules = (
        ("methane_pct", methane_threshold, "Methane", "%"),
        ("temperature_c", temperature_threshold, "Temperature", "°C"),
    )
    for column, threshold, label, unit in rules:
        if threshold is None:
            continue
        exceeded = data.loc[
            data[column] > threshold, ["timestamp", "mine_area", column]
        ]
        for timestamp, mine_area, reading in exceeded.itertuples(index=False, name=None):
            alerts.append(
                {
                    "Timestamp": timestamp,
                    "Mine area": mine_area,
                    "Reading": f"{reading:.2f}{unit}",
                    "Rule": f"{label} > {threshold:.2f}{unit}",
                }
            )
    return pd.DataFrame(alerts, columns=ALERT_COLUMNS)


def main() -> None:
    st.set_page_config(page_title="CoalGuardAI | Safety Dashboard", page_icon="⛏️", layout="wide")
    st.title("⛏️ CoalGuardAI Mine Safety Dashboard")
    st.caption(
        "A local MVP using illustrative sample readings. This dashboard is not an "
        "operational safety system."
    )

    try:
        data = load_data()
    except (FileNotFoundError, pd.errors.EmptyDataError, ValueError) as error:
        st.error(f"Could not load mine-safety data: {error}")
        st.stop()

    areas = sorted(data["mine_area"].unique().tolist())
    selected_areas = st.sidebar.multiselect("Mine areas", areas, default=areas)
    st.sidebar.subheader("Rule-based alert thresholds")
    st.sidebar.caption(
        "Set limits approved for your operation. Blank fields disable that rule; "
        "these checks are for demo purposes only."
    )
    methane_threshold = st.sidebar.number_input(
        "Methane threshold (%)",
        min_value=0.0,
        max_value=100.0,
        value=None,
        step=0.01,
        format="%.2f",
    )
    temperature_threshold = st.sidebar.number_input(
        "Temperature threshold (°C)",
        value=None,
        step=0.1,
        format="%.1f",
    )
    filtered_data = data[data["mine_area"].isin(selected_areas)]
    if filtered_data.empty:
        st.warning("Select at least one mine area to view readings.")
        st.stop()

    latest_timestamp = filtered_data["timestamp"].max()
    latest_readings = filtered_data[filtered_data["timestamp"] == latest_timestamp]
    active_hazards = latest_readings[
        latest_readings["hazard_status"].isin({"Elevated", "Critical"})
    ]
    critical_count = int(latest_readings["hazard_status"].eq("Critical").sum())
    max_methane = latest_readings["methane_pct"].max()

    metric_columns = st.columns(3)
    metric_columns[0].metric("Peak methane (latest readings)", f"{max_methane:.2f}%")
    metric_columns[1].metric("Areas with active hazards", len(active_hazards))
    metric_columns[2].metric("Critical readings", critical_count)
    st.caption(f"Latest sample timestamp: {latest_timestamp:%Y-%m-%d %H:%M}")

    chart_columns = st.columns(2)
    with chart_columns[0]:
        st.subheader("Methane over time")
        methane_chart = filtered_data.pivot(
            index="timestamp", columns="mine_area", values="methane_pct"
        )
        st.line_chart(methane_chart, y_label="Methane (%)")

    with chart_columns[1]:
        st.subheader("Temperature over time")
        temperature_chart = filtered_data.pivot(
            index="timestamp", columns="mine_area", values="temperature_c"
        )
        st.line_chart(temperature_chart, y_label="Temperature (°C)")

    st.subheader("Latest readings by mine area")
    latest_table = latest_readings.sort_values("mine_area").rename(
        columns={
            "timestamp": "Timestamp",
            "mine_area": "Mine area",
            "methane_pct": "Methane (%)",
            "temperature_c": "Temperature (°C)",
            "hazard_status": "Hazard status",
        }
    )
    st.dataframe(latest_table, hide_index=True, width="stretch")

    if not active_hazards.empty:
        st.subheader("Sample hazard alerts")
        alert_table = active_hazards[
            ["mine_area", "methane_pct", "hazard_status"]
        ].rename(
            columns={
                "mine_area": "Mine area",
                "methane_pct": "Methane (%)",
                "hazard_status": "Hazard status",
            }
        )
        st.dataframe(alert_table, hide_index=True, width="stretch")

    st.subheader("Configurable threshold alerts")
    st.caption(
        "Checks selected sample readings using strict greater-than comparisons. "
        "These demo checks are not a substitute for operational alarms."
    )
    threshold_alerts = find_threshold_alerts(
        filtered_data, methane_threshold, temperature_threshold
    )
    if threshold_alerts.empty:
        if methane_threshold is None and temperature_threshold is None:
            st.info("Set a threshold in the sidebar to evaluate the selected readings.")
        else:
            st.info("No selected sample readings exceeded the configured thresholds.")
    else:
        st.dataframe(threshold_alerts, hide_index=True, width="stretch")


if __name__ == "__main__":
    main()