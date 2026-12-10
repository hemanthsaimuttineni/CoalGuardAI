# CoalGuardAI

## Run the dashboard

This MVP uses illustrative readings stored in `data/mining_safety_data.csv`. Each
CSV row represents one sensor observation for one mine area at one timestamp.

| Field | Meaning |
| --- | --- |
| `timestamp` | Local sample observation time (`YYYY-MM-DD HH:MM`) |
| `mine_area` | Mine section where the reading was recorded |
| `methane_pct` | Sample methane reading, expressed as a percentage |
| `temperature_c` | Sample temperature in degrees Celsius |
| `hazard_status` | Sample label: `Normal`, `Elevated`, or `Critical` |

The included readings are synthetic examples for demonstrating the interface,
not validated safety limits or operational guidance.

The sidebar includes optional methane and temperature thresholds. Enter limits
approved for your operation to flag sample readings that strictly exceed them;
leave a field blank to disable its rule. These demo checks do not replace
operational alarms.

The **Hazard Prediction Readiness** page summarizes the bundled sample labels
and provides a CSV template for future-outcome data. It does not train a model:
the sample labels describe current observations and are synthetic, not verified
future outcomes.

Install dependencies and launch from the project directory:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The empty model and database placeholders are not used by this MVP.
