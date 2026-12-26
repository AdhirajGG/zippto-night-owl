# Zippto Night Owl deployment QA

[Public dashboard](https://zippto-night-owl-adhiraj.streamlit.app/)

**22 December 2026 · 9 of 9 categories passed**

Playwright opened the public Streamlit app in a fresh Microsoft Edge browser context with no existing cookies or signed-in session. The desktop viewport was 1,440 × 1,000 pixels. The checks started with all cities, Night, all experiment groups and weeks 1–8.

| Check | Observed result | Status |
|---|---|---|
| 1. Public access | The dashboard opened without a sign-in prompt and displayed 29,343 night orders. | Pass |
| 2. Navigation | Overview, Unit economics, Customers, Fee experiment, Forecast and Ask the data opened without a visible Streamlit exception. | Pass |
| 3. Charts | All six Plotly charts rendered with data. Overview showed weekly orders and city margins. The other charts showed cost components, repeat rates, weekly treatment effects and forecast demand. | Pass |
| 4. City, hour band and group filters | Hyderabad showed 5,061 night orders and −₹52.14 per order. Across all cities, Day showed 1,44,383 orders and Both showed 1,73,726. Free delivery and control showed 15,754 and 13,589 night orders respectively. | Pass |
| 5. Week range | With Hyderabad and Night selected, moving the end week from 8 to 7 reduced deliveries to 4,476. Contribution changed to −₹51.10 per order. | Pass |
| 6. Store drill-down | Expanded the Hyderabad store detail and selected SHYD01. The daily export reflected the selected store. | Pass |
| 7. CSV downloads | Both files downloaded successfully. The city export was zippto-cities.csv (149 bytes) and the store export was SHYD01.csv (3,644 bytes). | Pass |
| 8. Chat queries and input validation | Mumbai night orders returned 8,973. Hyderabad night CM per order returned −₹52.14. The comparison recognized Bangalore as Bengaluru. Delhi and week 9 prompted validation messages. | Pass |
| 9. Chat history | Clear history reset the conversation and removed the clear-history control. | Pass |

## Reconciliation and scope

The two assignment groups sum to 29,343 night orders. Adding daytime orders gives 1,73,726 launch deliveries. The Hyderabad weeks 1–7 count matches the aggregate ledger.

The download check verified filenames and non-empty files. It did not compare every exported row. These results describe the signed-out desktop session on the test date.
