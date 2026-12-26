# Zippto Night Owl

Zippto lost **₹21.52 per night delivery** across four cities. Waiving the ₹25 fee increased orders but reduced contribution per customer. I wanted to know whether demand justified opening more stores overnight and whether the fee waiver should continue.

The launch period covers 28 September–22 November 2026. Night runs from midnight to just before 04:00 IST.

## Dashboard and report

[Live dashboard](https://zippto-night-owl-adhiraj.streamlit.app/) · [One-page CFO memo](CFO-memo.pdf) · [Full report](report.pdf) · [12 answers with SQL](data/answers.csv)

The dashboard opens without sign-in. Filter by city, hour band, experiment group and launch week, then drill down to individual stores. The [dashboard guide](DASHBOARD.md) explains which views use the full study population.

## Key findings

| Measure | Result |
|---|---:|
| Night orders | 29,343 of 1,73,726 deliveries (16.89%) |
| Night contribution per order | **−₹21.52** |
| Day contribution per order | **+₹97.17** |
| Total night contribution | −₹6,31,513.43 |
| Orders per store-night | 32.75 observed vs 47.22 to break even |
| Night buyers who ordered again at night | 7,687 of 8,968 (85.72%) |
| Free delivery effect on night orders per assigned user | +14.85% |
| Free delivery effect on variable contribution per assigned user | −₹12.48 |

## Business recommendation

**Pause expansion and retain the fee.** Test a minimum-basket offer in Bengaluru, the closest city to break-even at 44.96 orders per store-night against 46.57 required.

Hyderabad lost the most per order (−₹52.14). Gurugram lost the most overall (₹2,65,380 rounded). Reduce coverage only where staffing savings exceed lost contribution.

## Tech stack

Python and SQLite for the SQL pipeline, pandas and NumPy for reconciliation, SciPy for inference, and Streamlit with Plotly for the dashboard.

## Data preparation

Cleaning reduced 3,40,249 raw events to 3,16,981 deliveries over 16 weeks. [Cleaning counts](data/quality.csv)

<details>
<summary>Cleaning decisions and checks</summary>

- Convert UTC timestamps to IST before assigning the hour band. This reclassifies 17,710 rows. Store IDs resolve 1,02,359 inconsistent city labels.
- Remove 3,702 repeated event IDs after normalization. Only 1,133 were exact copies. The audit rejects conflicting copies.
- Exclude 900 tests and 8,661 cancellations. Preserve refund suffixes until deduplication, then match 10,005 credits to their original orders for net GMV and refund rates.

</details>

## Unit economics

Revenue equals **22% × (GMV − discount) + delivery fee**. After hourly rider costs and ₹7 packaging, each night order contributes ₹48.71 before store costs.

Keeping 16 stores open for 56 nights cost ₹20,60,800, or ₹70.23 per delivery. That turns ₹48.71 into **−₹21.52**. Break-even assumes unchanged order economics and spare capacity.

## Experiment analysis

The intention-to-treat comparison keeps all 42,000 assigned users, including 33,032 with no night orders. Free delivery raised orders per user from 0.65013 to 0.74671. The 95% confidence interval for relative lift was **10.09% to 19.83%**. Variable contribution fell by **₹10.80 to ₹14.16 per user** at 95% confidence.

<details>
<summary>Statistical checks and limitations</summary>

[Group size and city balance](data/balance.csv) and pre-launch daytime orders showed no clear imbalance. These checks cannot prove randomization.

Welch tests compare users so repeat purchases stay together. Both frequency and variable contribution differed significantly (two-sided p < 0.0001). A log ratio gives the lift interval. A user-level delta method accounts for repeat orders when estimating average order value. Neither conversion nor basket value showed a clear change.

The frequency advantage narrowed in weeks 5–8. Shared rider capacity and changing demand make it difficult to isolate novelty. See the [effect estimates and intervals](data/effects.csv).

</details>

## Bonus analysis

- **Daytime demand.** Night buyers averaged 3.439 daytime orders versus 3.437 for other assignees. The difference was inconclusive, and buyers self-selected.
- **Four-week forecast.** The last observed week had the lowest rolling error, 55 orders per week. The [baseline](data/forecast.csv) projects 14,152 orders under unchanged coverage and fees. Only one four-week holdout was available.
- **Ask the data.** The keyword assistant accepts queries such as “Mumbai night orders” and displays the filters it applied. It cannot answer arbitrary questions.

<details>
<summary>Repository structure, setup and test commands</summary>

## Repository structure

| Files | Purpose |
|---|---|
| [build.py](build.py), [model.sql](model.sql), [answers.sql](answers.sql) | Build the ledger and execute the 12 queries |
| [data/](data/) | Aggregate results used by the dashboard |
| [app.py](app.py), [.streamlit/config.toml](.streamlit/config.toml) | Dashboard and theme |
| [audit.py](audit.py), [test_results.py](test_results.py) | Independent pandas calculations and reconciliation |
| [test_calendar.py](test_calendar.py), [test_app.py](test_app.py) | Store costs, filters, drill-down and chat tests |

## Installation and reproduction

Run from the repository root in an activated virtual environment. Tested with Python 3.14. The dashboard needs no raw files or API keys.

~~~sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
~~~

Stop Streamlit with Ctrl+C. To rebuild the CSVs, extract the organiser’s v1.1 dataset into a sibling folder named `raw` containing `orders.csv` and `questions.md` directly.

~~~sh
python build.py ../raw
python test_results.py ../raw
~~~

## Validation and testing

The results test runs the independent audit against all 12 answers, 2,464 ledger rows, 864 repeat-rate segments, experiment estimates and forecast checks. Two further tests run without raw data.

~~~sh
python test_calendar.py
python test_app.py
~~~

The calendar test forces 55 empty nights and verifies all 56 charges. The app test checks known KPI values, combined filters, store selection and chat responses.

</details>

## AI assistance and analytical judgment

I focused on the business decisions behind the analysis, the assumptions used in the financial model and the presentation of the results.

One result I questioned was the negative night contribution despite all 896 store-nights receiving orders. I requested a recheck of the original currency, cost sheet and fixed-cost allocation. The calculation confirmed that each store averaged 32.75 orders per night against 47.22 required to break even. I retained the ₹2,300 charge because it applies to every enabled store-night regardless of order volume.

I selected Streamlit for public accessibility and directed the dashboard redesign around compact KPIs, Indian currency formatting and meaningful city-level comparisons.

ChatGPT and Codex assisted throughout development, including the initial implementation, SQL and Python analysis, dashboard development, documentation and automated testing.

The initial dashboard omitted repeat-rate calculations and the experiment group filter. The revised dashboard includes both, and regression tests check the repeat rate and order counts for each group.

## Author

**Adhiraj Singh Chauhan**<br>
India AI Open 2026 — Data Analyst, Round 2
