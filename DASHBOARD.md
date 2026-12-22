# Zippto Night Owl dashboard

## Running the app

Run these commands in the repository root using a virtual environment. The checked-in aggregate files are sufficient to run the interface.

~~~sh
python -m pip install -r requirements.txt
python -m pip check
python test_app.py
python -m streamlit run app.py
~~~

For Community Cloud use the repository root, main branch and app.py. Include .streamlit/config.toml, requirements.txt and all files in data/. No API keys or local database are required. The application resolves data paths from the script directory. Use the same Python release as the local test environment when available and run the tests again if versions differ.

## How the redesign works

The project theme sets the background, typography, widget colours, borders and 4 px corners. app.py uses the same palette for Plotly charts and responsive HTML tables. A single-line heading gives the analysis window and IST cutoff. White cards separate related measures. Formatted values are display-only. The CSV downloads retain numeric columns for analysis.

| View | Change and reason |
|---|---|
| Overview | Six indicators precede the weekly trend and ranked margins. The Both selection separates day and night into labelled series to make their different volumes visible. Solid navy circles indicate Night and dashed blue squares indicate Day. Select Both for combined KPIs. The chart shows endpoint labels and hover values for every week. Signed rupee labels distinguish gains and losses even without colour. Use the store expander for dates and daily CSV exports. |
| Unit economics | The four KPIs separate revenue, contribution before store costs, fixed charges and final contribution. The horizontal waterfall places values beside component names so long labels remain readable on a phone. Losses are red and gains green. |
| Customers | The chart compares repeat percentages on a fixed zero-to-100 scale. Hover for numerator and denominator. Counts remain in the table. The separate daytime comparison uses the full study population. |
| Fee experiment | Four headline effects, arm totals and weekly intervals lead into a table of user-level estimates, two-sided p-values and confidence limits. The design keeps assignment checks visible. The controls on Overview cannot change the study denominators. |
| Forecast | Observed demand uses solid navy circles. The amber dashed baseline uses diamonds. A dated plan and backtest errors appear together. The first segment starts at the last observed week to connect the forecast. |
| Ask the data | Three example buttons run the existing keyword parser. The field guide lists supported terms. Each reply restates the interpreted scope. Results appear newest first, with a clear-history button. Unsupported questions still prompt clarification. |

The original SQL, financial definitions, fixed-cost allocation, experiment estimators, repeat-rate denominator, forecast selection and aggregate data are unchanged. City, band, assignment and inclusive week range apply to operating views. Chat uses its own explicit scope. Wide tables scroll horizontally inside their card on narrow screens. On a phone, swipe the tab row to reach later tabs.

## Verification and release

The local test environment used Python 3.14, Streamlit 1.68.0, Plotly 6.9.0, pandas 3.1.2, NumPy 2.5.5 and SciPy 1.18.1. The browser check used Edge at 1440 px and a simulated 390 px viewport. Browser automation is a development check and is not needed by the app. test_app.py checks displayed values, both signs of contribution, single and combined filters, example buttons, conversation reset and unsupported inputs.

Before submission open the deployed link in a private browser session. Test a cold start, all six tabs, filters, both downloads, store detail and chat. Check 29,343 night deliveries, 85.72% repeat, Hyderabad −₹52.14 and 1,44,383 day deliveries. The local tests cannot establish public availability.
