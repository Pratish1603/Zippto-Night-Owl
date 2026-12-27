# Zippto Night Owl — Final Analysis Report

**Question:** Are late-night orders making or losing money?  
**Analysis period:** 28 September–22 November 2026 (IST)  
**Data:** Zippto Night Owl v1.1, 340,249 raw order rows

## Executive summary
My view is that night delivery is not paying for itself yet. A night order loses **₹21.52** after all costs, while a day order earns **₹97.17**. Night is **16.89%** of delivered orders since launch, and the losses are largest in Hyderabad and Gurugram. Free delivery lifted night orders by **14.85%** overall, but the lift faded to nothing by week 8. I would fix costs before expanding.

## Answers to the 12 business questions

| # | Business question | Answer |
|---:|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch, ranked | **1. Bengaluru ₹32,123,771.74**; **2. Mumbai ₹29,164,027.49**; **3. Gurugram ₹17,017,372.66**; **4. Hyderabad ₹16,815,852.52** |
| 3 | Share of orders since launch that are night | **16.89%** (29,343 / 173,726) |
| 4 | Average GMV, night vs day | **Night ₹475.08**; **Day ₹575.30** |
| 5 | On-time %, night vs day | **Night 80.31%**; **Day 66.58%** |
| 6 | Contribution margin per order, night vs day | **Night –₹21.52**; **Day ₹97.17**. Night store cost: ₹2,060,800 across 896 store-nights, including zero-order store-nights. |
| 7 | City with most negative night contribution margin/order | **Hyderabad: –₹52.14** (Gurugram: –₹50.65; Mumbai: –₹9.41; Bengaluru: –₹1.77) |
| 8 | Night repeat rate | **85.72%** of night customers placed 2+ night orders |
| 9 | Refund rate, night vs day | **Night 2.72%**; **Day 1.81%** |
| 10 | Duplicate order rows removed | **3,702** duplicate order-ID rows. Of these, 1,133 were exact row duplicates; the rest were alternate app/legacy representations of the same order. |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Experiment night orders per assigned user | **Free delivery 0.7467** (15,754 / 21,098); **Control 0.6501** (13,589 / 20,902); **+14.85% lift** |

`outputs/answer_table.csv` contains each answer and the SQL that reproduces it (also in `sql/queries.sql`). The full pipeline is in `analysis.py`.

## Data quality and cleaning
- Raw order rows: **340,249**.
- Unique order IDs after deduplication: **336,547**; **3,702** duplicate order-ID rows removed.
- Exact byte-for-byte duplicate rows: **1,133**.
- UTC-stamped `legacy_pos` rows: **102,224**; converted to IST. App timestamps were already local IST.
- Test rows removed after order-level deduplication: **900**.
- Clean delivered rows: **316,981**; refund rows: **10,005**; cancelled rows: **8,661**.
- City spellings normalized to Bengaluru, Mumbai, Gurugram and Hyderabad; no unmapped city values remained.
- Refund rows were linked to original delivered order IDs and attributed to the original order's city and night/day period.

## Data issues: rows affected and fixes (M1)
| Issue | Rows | Fix | Before | After |
| --- | --- | --- | --- | --- |
| Duplicate order_id rows | 3702 | Keep one row per order_id, app row first | 340249 | 336547 |
| Non-standard city spellings (raw rows) | 102359 | Map to four city names | 13 | 4 |
| UTC timestamps (raw rows) | 102224 | Convert to IST | 340249 | 340249 |
| Test orders (after deduplication) | 900 | Remove | 336547 | 335647 |
| Refund rows (negative) | 10005 | Separate and link to original order | 335647 | 325642 |
| Cancelled rows | 8661 | Exclude from delivered orders | 325642 | 316981 |

For city spellings, before and after are distinct values. Otherwise they are row counts.

## Unit economics by hour band and city (M2)
Per order, in rupees, since launch. Night orders are not margin-positive in any of the four cities.

| Hours | City | Orders | GMV | Net revenue | Rider | Packaging | Store | Margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 00-04 night | bengaluru | 10070 | 477.32 | 114.39 | 58.0 | 7.0 | 51.16 | -1.77 |
| 00-04 night | gurugram | 5239 | 471.39 | 112.68 | 58.0 | 7.0 | 98.34 | -50.65 |
| 00-04 night | hyderabad | 5061 | 478.21 | 114.65 | 58.0 | 7.0 | 101.8 | -52.14 |
| 00-04 night | mumbai | 8973 | 472.94 | 113.01 | 58.0 | 7.0 | 57.42 | -9.41 |
| 04-12 | bengaluru | 10267 | 573.55 | 138.7 | 34.0 | 7.0 | 0.0 | 97.7 |
| 04-12 | gurugram | 5413 | 575.99 | 139.12 | 34.0 | 7.0 | 0.0 | 98.12 |
| 04-12 | hyderabad | 5523 | 570.68 | 137.94 | 34.0 | 7.0 | 0.0 | 96.94 |
| 04-12 | mumbai | 9342 | 573.71 | 138.62 | 34.0 | 7.0 | 0.0 | 97.62 |
| 12-18 | bengaluru | 16608 | 579.72 | 139.93 | 34.0 | 7.0 | 0.0 | 98.93 |
| 12-18 | gurugram | 8958 | 579.61 | 139.86 | 34.0 | 7.0 | 0.0 | 98.86 |
| 12-18 | hyderabad | 8818 | 574.43 | 138.84 | 34.0 | 7.0 | 0.0 | 97.84 |
| 12-18 | mumbai | 15250 | 574.81 | 138.93 | 34.0 | 7.0 | 0.0 | 97.93 |
| 18-24 | bengaluru | 21804 | 570.8 | 137.98 | 35.82 | 7.0 | 0.0 | 95.16 |
| 18-24 | gurugram | 11399 | 576.55 | 139.25 | 35.83 | 7.0 | 0.0 | 96.42 |
| 18-24 | hyderabad | 11240 | 577.9 | 139.5 | 35.82 | 7.0 | 0.0 | 96.68 |
| 18-24 | mumbai | 19761 | 575.94 | 139.15 | 35.83 | 7.0 | 0.0 | 96.31 |

## Randomisation and effects (M4)
The groups look balanced: the split is consistent with 50:50 (p = 0.34), and pre-launch order frequency and AOV do not differ significantly. Night margin per order is averaged by user.

| Metric | Free delivery | Control | 95% CI of difference | p |
| --- | --- | --- | --- | --- |
| Pre-launch orders per user | 3.408 | 3.414 | -0.065 to 0.052 | 0.826 |
| Pre-launch average order value | 575.664 | 578.492 | -6.524 to 0.867 | 0.134 |
| Conversion | 0.215 | 0.212 | -0.004 to 0.011 | 0.377 |
| Night orders per user | 0.747 | 0.65 | 0.067 to 0.126 | 1.66e-10 |
| Contribution per assigned user | 311.973 | 326.131 | -20.389 to -7.929 | 8.43e-06 |
| AOV per converting user | 473.893 | 474.338 | -6.448 to 5.558 | 0.884 |
| Night margin per order, per user | -33.004 | -8.326 | -26.331 to -23.026 | 5.25e-180 |

## Experiment readout (M4)
- Primary metric: night delivered orders per assigned user, with all assigned users—including zero-order users—in the denominator.
- Free delivery: **0.7467** vs control **0.6501**, a **14.85% lift**. Welch p-value **1.66 × 10⁻¹⁰**; bootstrap 95% CI for lift **10.18% to 19.88%**.
- Conversion: **21.53%** vs **21.18%**, a **+0.35 percentage-point** difference; 95% CI **–0.42 to +1.15 pp**, which includes zero.
- AOV: **₹475.54** vs **₹474.54**; order-level p-value **0.707**, so no evidence of an AOV change.
- Contribution guardrail: night-order contribution after allocating occupied store-night costs is **–₹32.91/order** for free delivery vs **–₹8.31/order** for control. Contribution per assigned user is **₹311.97** vs **₹326.13** (difference **–₹14.16**, user-level Welch p-value **8.43 × 10⁻⁶**). This arm-level allocation spreads costs across orders in occupied store-nights; empty store-night costs are included in the overall night contribution calculation in Q6.
- Possible novelty effect: the night-order lift falls from **36.6% in week 1** to **0.0% in week 8**. This is a warning sign, not proof of a lasting trend.

## My recommendation
No blanket free delivery. Start with cost to serve in Hyderabad and Gurugram, test minimum basket values and capped offers, and expand only where night margin holds at or above zero. The one-page brief is in `docs/CFO_memo.md`.

## Methodology
- Night = 00:00–03:59 IST; day = all other hours.
- Since launch = 28 September 2026 00:00 IST onward.
- Net GMV = delivered GMV minus linked refunded GMV.
- Net revenue = 22% × (GMV − discount) + delivery fee.
- Contribution = net revenue − rider cost by order hour − ₹7 packaging − ₹2,300 per night-enabled store per night.
- There are 16 night-enabled stores and 56 nights in the observed post-launch delivered-order window: **896 store-nights**. The full store-night cost pool is included even where order count is zero.
- On-time = delivered minutes less than or equal to promised minutes.
- Duplicate rows are identified at the order-ID level after recognizing the paired app/legacy representations; the app-local record is preferred when both exist.
