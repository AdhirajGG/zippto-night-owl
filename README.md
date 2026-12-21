# Zippto Night Owl | Independent audit

Round 2 • Adhiraj Singh Chauhan • 21 December 2026

Run from this directory with the organiser v1.1 files extracted into a folder named raw beside this repository. Python 3.14.4, pandas 3.0.5, NumPy 2.5.1 and SciPy 1.18.0 were used for this audit. Use a normal interpreter with assertions enabled.

~~~powershell
python audit.py ../raw
python test_calendar.py
~~~

An optional second argument to audit.py points to the folder containing daily.csv for row-by-row reconciliation. The audit prints aggregate checks and a sample duplicate. Keep raw data outside Git.

## Cleaning reconciliation

|Step|Removed|Remaining|
|---|---:|---:|
|Input|0|340,249|
|Repeated event IDs|3,702|336,547|
|Test events|900|335,647|
|Cancellations|8,661|326,986|
|Refunds moved to a separate ledger|10,005|316,981|
|Restrict purchases to launch onward|143,255|173,726|

Raw issue counts overlap. Of 917 raw test rows, 17 were repeats. The remaining 900 include 30 cancellations. Only 1,133 duplicates were exact copies. After normalizing city and time and ignoring the source label, all copies agree on every remaining field. Stop on conflicting IDs. Keep refund suffixes until after this check. All credits match delivered parents and use the purchase period.

Replace 102,359 raw city labels using the unique store map. All non-test rows agree with rider and customer cities. Convert only the 102,224 Z timestamps from UTC by adding 330 minutes. Compared with reading wall clocks literally, 10,423 raw rows change date, 17,710 change day/night band and 201 cross launch. These are overlapping raw counts. The 04:00 boundary belongs to day.

## Economics

Revenue = 0.22 × (GMV − discount) + fee. Subtract the IST rider rate and ₹7 packaging. Refunds enter net GMV and refund rate separately under the supplied formula. Taking an additional 22% of credits would reduce night CM by ₹2.84 per order.

For each enabled store, join 56 dates to aggregated orders. Each night costs ₹2,300 even with zero deliveries. All 896 slots had deliveries. A separate synthetic test forces 55 idle nights. Never average store averages equally. Divide total contribution by total orders. Allocating the cost within a populated slot gives ₹2,300 divided by its order count per delivery.

|City|Day orders|Day CM/order ₹|Night orders|Night CM/order ₹|Night orders needed per store-night at current mix, rounded up|
|---|---:|---:|---:|---:|---:|
|Bengaluru|48,679|96.98|10,070|−1.77|47|
|Mumbai|44,353|97.14|8,973|−9.41|48|
|Gurugram|25,770|97.63|5,239|−50.65|49|
|Hyderabad|25,581|97.14|5,061|−52.14|47|

Night CM was −₹631,513.43. Hyderabad had the worst loss per order. Gurugram had the largest total loss. Bengaluru needs about 46.57 orders per store-night against 44.96 observed, assuming constant variable margin and sufficient capacity.

## Fee experiment

42,000 unique assignments match the customer population. All assignment dates equal launch. The assumed equal split has exact binomial p=.341. City mix has chi-square p=.492. Pre-launch day frequency has Welch p=.826. Night fees match assignment on every delivery. Balance checks cannot establish randomization.

|Night outcome|Free|Control|Free minus control and 95% interval|Two-sided p|
|---|---:|---:|---|---:|
|Conversion %|21.528|21.175|+0.353 percentage points [−0.431, 1.137]|.377|
|Orders per assigned user|0.74671|0.65013|+0.09658 [0.06696, 0.12619]|<.0001|
|GMV per order ₹|475.54|474.54|+0.99 [−4.21, 6.19]|.708|
|Variable CM per user ₹|27.82|40.30|−12.48 [−14.16, −10.80]|<.0001|
|Variable CM per order ₹|37.26|61.99|−24.73 [−25.87, −23.59]|<.0001|

Use all assigned users, including 33,032 non-buyers. Welch comparisons allow different variances across arms. Conversion is a 0/100 indicator with a large-sample interval. For per-order ratios, estimate variance using each user's total minus the arm ratio times their count, scaled by mean count. This preserves dependence within users. Basket mix can change with treatment. Use per-user CM for policy decisions with unchanged fixed coverage.

Relative frequency lift was 14.85% [10.09%, 19.83%] using a log-ratio interval. The lift in absolute weekly orders per user fell by 0.01192 [0.00792, 0.01593] from weeks 1–4 to 5–8, p<.0001. Compare each user's late minus early average across arms. This exploratory contrast is consistent with fading effects. It cannot isolate novelty from market changes. Interference through shared capacity and multiple exploratory comparisons limit interpretation. Intervals are pointwise.

## Bonus evidence

Night buyers placed 3.439 daytime orders versus 3.437 among other assignees. The gap was 0.002 [−0.069, 0.073]. Comparing changes from the prior eight weeks gives −0.053 [−0.114, 0.008]. Self-selection limits causal claims. Random assignment to free delivery changed day orders by +0.033 [−0.026, 0.091]. This tests the offer, not the effect of becoming a night buyer.

For weeks starting 23 and 30 November and 7 and 14 December, use 3,538 orders each under unchanged coverage and fee mix. The last-week baseline beat two- and four-week means in rolling one-step MAE (55 vs 77.5 and 89.125). Training through week four and forecasting weeks five through eight without updates gave MAE 32 vs 105.5 and 195.75. Only one such holdout is available and overlaps model selection. The competing totals of 14,152, 14,210 and 14,280 illustrate model sensitivity, not a prediction interval. Reforecast after any fee change.

## AI assistance

ChatGPT generated the earlier project. Codex reviewed it, executed the SQL build, wrote the independent Pandas checks and ran the synthetic calendar test. The earlier generated app omitted the required experiment filter and repeat metric. Its chat silently ignores unsupported locations. These are open defects. Candidate verification should be recorded separately after it takes place.
