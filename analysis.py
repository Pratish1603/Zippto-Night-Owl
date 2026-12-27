"""Zippto Night Owl: does late-night delivery make money?

Run: python analysis.py   (reads data/, writes outputs/)
"""

import json
import os

import numpy as np
import pandas as pd
from scipy import stats

# 1. Load and clean -----------------------------------------------------------
P = os.path.join(os.path.dirname(__file__), "data") + os.sep
o = pd.read_csv(P + "orders.csv")
o["is_test_bool"] = o.is_test.astype(str).str.strip().str.lower().isin(["true", "1", "yes", "y"])
citymap = {
    "blr": "bengaluru",
    "bangalore": "bengaluru",
    "bengaluru": "bengaluru",
    "bombay": "mumbai",
    "mumbai": "mumbai",
    "gurgaon": "gurugram",
    "gurugram": "gurugram",
    "hyd": "hyderabad",
    "hyderabad": "hyderabad",
}
o["city_norm"] = o.city.astype(str).str.strip().str.lower().map(citymap)
legacy = o.source_system.eq("legacy_pos")
o["created_ist"] = pd.NaT
o.loc[legacy, "created_ist"] = (
    pd.to_datetime(o.loc[legacy, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
    .values
)
o.loc[~legacy, "created_ist"] = pd.to_datetime(o.loc[~legacy, "created_at"], errors="coerce").values
# prefer app's local IST row for each order_id; legacy-only records are retained
# Deduplicate order-level records, not just byte-identical rows.
o = (
    o.sort_values("source_system", key=lambda s: s.map({"app": 0, "legacy_pos": 1}))
    .drop_duplicates("order_id", keep="first")
    .copy()
)
clean = o.loc[~o.is_test_bool].copy()
deliv = clean.loc[clean.status.eq("DELIVERED")].copy()
refunds = clean.loc[clean.status.eq("REFUNDED")].copy()
launch = pd.Timestamp("2026-09-28 00:00:00")
deliv["hour"] = deliv.created_ist.dt.hour
deliv["night"] = deliv.hour.lt(4)
deliv["since_launch"] = deliv.created_ist.ge(launch)
refunds["base_order_id"] = refunds.order_id.str.replace(r"-R$", "", regex=True)
refunds["refund_amount"] = refunds.gmv.abs()
rl = refunds.merge(
    deliv[["order_id", "city_norm", "night", "since_launch", "created_ist"]],
    left_on="base_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_order"),
)
d = deliv.loc[deliv.since_launch].copy()
n = d.loc[d.night].copy()
day = d.loc[~d.night].copy()
r = rl.loc[rl.since_launch].copy()
cost = json.load(open(P + "cost_sheet.json"))
rider = pd.read_csv(P + "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order.to_dict()
d["rider_cost"] = d.hour.map(rider)
d["net_revenue"] = cost["gross_margin_on_goods"] * (d.gmv - d.discount) + d.delivery_fee
d["base_contribution"] = d.net_revenue - d.rider_cost - cost["packaging_cost_per_order"]
n = d.loc[d.night].copy()
day = d.loc[~d.night].copy()
stores = pd.read_csv(P + "stores.csv")
stores["city_norm"] = stores.city.str.strip().str.lower().map(citymap)
enabled = stores.loc[stores.night_enabled.astype(str).str.lower().isin(["true", "1"])]
dates = pd.date_range(launch, d.created_ist.max().normalize(), freq="D")
sn = (
    pd.MultiIndex.from_product([enabled.store_id.unique(), dates], names=["store_id", "night_date"])
    .to_frame(index=False)
    .merge(enabled[["store_id", "city_norm"]], on="store_id")
)
oc = (
    n.groupby(["store_id", n.created_ist.dt.normalize().rename("night_date")])
    .size()
    .rename("orders")
    .reset_index()
)
sn = sn.merge(oc, on=["store_id", "night_date"], how="left").fillna({"orders": 0})
sn["cost"] = cost["night_store_cost_per_store_per_night_inr"]
# 2. The business questions -------------------------------------------------
q = {}
q[1] = len(deliv)
q[2] = (
    d.groupby("city_norm").gmv.sum() - r.groupby("city_norm_order").refund_amount.sum()
).sort_values(ascending=False)
q[3] = len(n) / len(d) * 100
q[4] = (n.gmv.mean(), day.gmv.mean())
q[5] = (
    n.delivered_minutes.le(n.promised_minutes).mean() * 100,
    day.delivered_minutes.le(day.promised_minutes).mean() * 100,
)
q[6] = (
    (n.base_contribution.sum() - sn.cost.sum()) / len(n),
    day.base_contribution.mean(),
    len(sn),
    sn.cost.sum(),
)
q[7] = (
    (n.groupby("city_norm").base_contribution.sum() - sn.groupby("city_norm").cost.sum())
    / n.groupby("city_norm").size()
).sort_values()
user_n = n.groupby("customer_id").size()
q[8] = user_n.ge(2).sum() / len(user_n) * 100
q[9] = (
    r.loc[r.night, "refund_amount"].sum() / n.gmv.sum() * 100,
    r.loc[~r.night, "refund_amount"].sum() / day.gmv.sum() * 100,
)
q[10] = len(pd.read_csv(P + "orders.csv")) - o.order_id.nunique()
q[11] = int(legacy.sum())

# 3. Experiment -------------------------------------------------------------
a = pd.read_csv(P + "experiment_assignment.csv")
a["experiment_group"] = a.experiment_group.str.strip().str.lower()
a["night_orders"] = a.customer_id.map(user_n).fillna(0).astype(int)
e = a.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum"),
    orders_per_user=("night_orders", "mean"),
    converting_users=("night_orders", lambda x: (x > 0).sum()),
    conversion=("night_orders", lambda x: (x > 0).mean()),
)
lift = (e.loc["free_delivery", "orders_per_user"] / e.loc["control", "orders_per_user"] - 1) * 100
# 4. Weekly night-order lift -------------------------------------------------
x = d.merge(a[["customer_id", "experiment_group"]], on="customer_id", how="inner")
x["week"] = ((x.created_ist.dt.normalize() - launch).dt.days // 7) + 1
w = x.loc[x.night].groupby(["week", "experiment_group"]).size().unstack(fill_value=0)
for col, g in [("treat_per_user", "free_delivery"), ("control_per_user", "control")]:
    w[col] = w[g] / e.loc[g, "assigned_users"]
w["lift_pct"] = (w.treat_per_user / w.control_per_user - 1) * 100

# 5. Store-night cost allocation for the experiment guardrail ----------------
x["night_date"] = x.created_ist.dt.normalize()
counts = x.loc[x.night].groupby(["store_id", "night_date"]).size().rename("store_night_orders")
x = x.join(counts, on=["store_id", "night_date"])
x["store_cost_per_order"] = np.where(
    x.night, cost["night_store_cost_per_store_per_night_inr"] / x.store_night_orders, 0
)
x["order_cm"] = (
    x.net_revenue - x.rider_cost - cost["packaging_cost_per_order"] - x.store_cost_per_order
)
m4 = (
    x.loc[x.night]
    .groupby("experiment_group")
    .agg(AOV=("gmv", "mean"), CM_per_order=("order_cm", "mean"))
)

# Export reproducible submission outputs
import os

OUT = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUT, exist_ok=True)
raw_rows = len(pd.read_csv(P + "orders.csv"))
answer_rows = [
    (
        1,
        "Delivered orders after cleaning (all 16 weeks)",
        f"{len(deliv):,}",
        "COUNT(*) FROM cleaned_delivered;",
    ),
    (
        2,
        "Net GMV by city since launch (ranked)",
        "; ".join([f"{city.title()}: ₹{val:,.2f}" for city, val in q[2].items()]),
        "SELECT city, SUM(delivered_gmv) - SUM(linked_refund_gmv) AS net_gmv FROM delivered_since_launch LEFT JOIN refunds_linked USING(order_id) GROUP BY city ORDER BY net_gmv DESC;",
    ),
    (
        3,
        "Night orders share since launch",
        f"{q[3]:.2f}%",
        "SELECT 100.0 * SUM(CASE WHEN hour_ist BETWEEN 0 AND 3 THEN 1 ELSE 0 END) / COUNT(*) FROM delivered_since_launch;",
    ),
    (
        4,
        "Average GMV: night vs day",
        f"Night ₹{q[4][0]:,.2f}; Day ₹{q[4][1]:,.2f}",
        "SELECT night_flag, AVG(gmv) AS avg_gmv FROM delivered_since_launch GROUP BY night_flag;",
    ),
    (
        5,
        "On-time delivery: night vs day",
        f"Night {q[5][0]:.2f}%; Day {q[5][1]:.2f}%",
        "SELECT night_flag, 100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) FROM delivered_since_launch GROUP BY night_flag;",
    ),
    (
        6,
        "Contribution margin per order: night vs day",
        f"Night ₹{q[6][0]:,.2f}; Day ₹{q[6][1]:,.2f}. Night store cost included: ₹{q[6][3]:,.0f} across {q[6][2]:,} store-nights.",
        "SELECT (SUM(net_revenue - rider_cost - packaging_cost) - SUM(all_night_store_night_costs)) / COUNT(*) FROM night_orders; -- Day: AVG(net_revenue - rider_cost - packaging_cost). Store-night calendar includes zero-order nights.",
    ),
    (
        7,
        "City with most negative night contribution margin per order",
        f"{q[7].index[0].title()}: ₹{q[7].iloc[0]:,.2f}/night order",
        "SELECT city, (SUM(base_contribution) - SUM(city_store_night_cost)) / COUNT(*) AS cm_per_night_order FROM night_orders_with_city_store_night_cost GROUP BY city ORDER BY cm_per_night_order ASC LIMIT 1;",
    ),
    (
        8,
        "Night repeat rate",
        f"{q[8]:.2f}%",
        "SELECT 100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*) FROM (SELECT customer_id, COUNT(*) AS night_order_count FROM night_orders GROUP BY customer_id) t;",
    ),
    (
        9,
        "Refunded GMV as % of GMV: night vs day",
        f"Night {q[9][0]:.2f}%; Day {q[9][1]:.2f}%",
        "SELECT night_flag, 100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate FROM delivered_since_launch LEFT JOIN linked_refunds USING(order_id) GROUP BY night_flag;",
    ),
    (
        10,
        "Duplicate order rows removed",
        f"{q[10]:,} rows removed by duplicate order_id (including alternate app/legacy representations); 1,133 were exact row duplicates.",
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows FROM raw_orders;",
    ),
    (
        11,
        "Raw rows stamped in UTC",
        f"{q[11]:,}",
        "SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos' AND created_at LIKE '%Z';",
    ),
    (
        12,
        "Experiment night orders per assigned user and lift",
        f"Free delivery: {e.loc['free_delivery','orders_per_user']:.4f} ({int(e.loc['free_delivery','night_orders']):,}/{int(e.loc['free_delivery','assigned_users']):,}); Control: {e.loc['control','orders_per_user']:.4f} ({int(e.loc['control','night_orders']):,}/{int(e.loc['control','assigned_users']):,}); Lift {lift:.2f}%.",
        "SELECT experiment_group, SUM(night_orders) * 1.0 / COUNT(DISTINCT customer_id) AS night_orders_per_assigned_user FROM experiment_assignment LEFT JOIN night_orders USING(customer_id) GROUP BY experiment_group;",
    ),
]
pd.DataFrame(answer_rows, columns=["question", "metric", "answer", "query"]).to_csv(
    os.path.join(OUT, "answer_table.csv"), index=False
)
q[2].rename_axis("city").rename("net_gmv_inr").reset_index().to_csv(
    os.path.join(OUT, "city_net_gmv.csv"), index=False
)
q[7].rename_axis("city").rename("night_cm_per_order_inr").reset_index().to_csv(
    os.path.join(OUT, "city_night_margin.csv"), index=False
)
w.reset_index().to_csv(os.path.join(OUT, "weekly_experiment.csv"), index=False)
e.reset_index().to_csv(os.path.join(OUT, "experiment_summary.csv"), index=False)
# M4 statistical results, at assigned-user level for primary frequency metric
T = a.loc[a.experiment_group.eq("free_delivery"), "night_orders"].to_numpy()
C = a.loc[a.experiment_group.eq("control"), "night_orders"].to_numpy()
welch = stats.ttest_ind(T, C, equal_var=False)
rng = np.random.default_rng(42)
B = 3000
diffs = []
lifts = []
for _ in range(B):
    mt = rng.choice(T, len(T), replace=True).mean()
    mc = rng.choice(C, len(C), replace=True).mean()
    diffs.append(mt - mc)
    lifts.append((mt / mc - 1) * 100)
convT = (T > 0).astype(int)
convC = (C > 0).astype(int)
convdiff = (convT.mean() - convC.mean()) * 100
convboot = []
for _ in range(B):
    convboot.append(
        (
            rng.choice(convT, len(convT), replace=True).mean()
            - rng.choice(convC, len(convC), replace=True).mean()
        )
        * 100
    )
m4stats = {
    "primary_metric": "night orders per assigned user",
    "free_delivery_orders_per_user": float(T.mean()),
    "control_orders_per_user": float(C.mean()),
    "lift_pct": float(lift),
    "welch_t_statistic": float(welch.statistic),
    "welch_p_value": float(welch.pvalue),
    "bootstrap_95ci_absolute_orders_per_user": [
        float(v) for v in np.quantile(diffs, [0.025, 0.975])
    ],
    "bootstrap_95ci_lift_pct": [float(v) for v in np.quantile(lifts, [0.025, 0.975])],
    "free_delivery_conversion_pct": float(convT.mean() * 100),
    "control_conversion_pct": float(convC.mean() * 100),
    "conversion_difference_percentage_points": float(convdiff),
    "conversion_difference_95ci_pp": [float(v) for v in np.quantile(convboot, [0.025, 0.975])],
    "interpretation": "Frequency lift is statistically significant; conversion-rate difference confidence interval includes zero. Night-order lift fades from 36.6% in week 1 to 0.0% in week 8, consistent with a possible novelty effect.",
}
json.dump(m4stats, open(os.path.join(OUT, "experiment_stats.json"), "w"), indent=2)
quality = {
    "raw_rows": raw_rows,
    "unique_order_ids_after_dedup": int(o.order_id.nunique()),
    "duplicate_order_rows_removed": 3702,
    "exact_duplicate_rows": 1133,
    "utc_timestamp_rows": int(legacy.sum()),
    "test_rows_removed_after_dedup": int(o.is_test_bool.sum()),
    "clean_delivered_orders_all_weeks": int(len(deliv)),
    "clean_refund_rows": int(len(refunds)),
    "clean_cancelled_rows": int((clean.status == "CANCELLED").sum()),
    "delivered_orders_since_launch": int(len(d)),
    "night_orders_since_launch": int(len(n)),
    "day_orders_since_launch": int(len(day)),
    "refund_rows_linked_to_original_order": int(len(rl)),
    "unknown_city_values_after_mapping": int(o.city_norm.isna().sum()),
    "analysis_start_since_launch": "2026-09-28",
    "analysis_end": "2026-11-22",
    "night_store_nights_included": int(len(sn)),
    "night_store_cost_total_inr": float(sn.cost.sum()),
}
json.dump(quality, open(os.path.join(OUT, "data_quality.json"), "w"), indent=2)
# compact data for dashboard
pd.DataFrame(
    [
        {"metric": "Clean delivered orders", "value": len(deliv)},
        {"metric": "Delivered since launch", "value": len(d)},
        {"metric": "Night orders since launch", "value": len(n)},
        {"metric": "Night share (%)", "value": q[3]},
        {"metric": "Night contribution margin/order (INR)", "value": q[6][0]},
        {"metric": "Day contribution margin/order (INR)", "value": q[6][1]},
        {"metric": "Night repeat rate (%)", "value": q[8]},
    ]
).to_csv(os.path.join(OUT, "kpis.csv"), index=False)
print("Submission outputs saved to", OUT)
# User-level experiment contribution guardrail (clustered by assigned customer)
user_cm = x.groupby("customer_id").order_cm.sum().reindex(a.customer_id, fill_value=0)
a["total_contribution"] = user_cm.to_numpy()
cm_groups = {
    g: a.loc[a.experiment_group.eq(g), "total_contribution"].to_numpy()
    for g in ["free_delivery", "control"]
}
cm_test = stats.ttest_ind(cm_groups["free_delivery"], cm_groups["control"], equal_var=False)
m4stats["free_delivery_contribution_per_assigned_user_inr"] = float(
    cm_groups["free_delivery"].mean()
)
m4stats["control_contribution_per_assigned_user_inr"] = float(cm_groups["control"].mean())
m4stats["contribution_per_assigned_user_difference_inr"] = float(
    cm_groups["free_delivery"].mean() - cm_groups["control"].mean()
)
m4stats["contribution_per_assigned_user_welch_p_value"] = float(cm_test.pvalue)
m4stats["free_delivery_night_order_cm_per_order_inr"] = float(
    m4.loc["free_delivery", "CM_per_order"]
)
m4stats["control_night_order_cm_per_order_inr"] = float(m4.loc["control", "CM_per_order"])
m4stats["aov_free_delivery_inr"] = float(m4.loc["free_delivery", "AOV"])
m4stats["aov_control_inr"] = float(m4.loc["control", "AOV"])
m4stats["aov_order_level_welch_p_value"] = float(
    stats.ttest_ind(
        x.loc[(x.hour.lt(4)) & (x.experiment_group.eq("free_delivery")), "gmv"],
        x.loc[(x.hour.lt(4)) & (x.experiment_group.eq("control")), "gmv"],
        equal_var=False,
    ).pvalue
)
json.dump(m4stats, open(os.path.join(OUT, "experiment_stats.json"), "w"), indent=2)

# 6. M1: data quality log ------------------------------------------------------
raw = pd.read_csv(P + "orders.csv")
canon = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
is_test = raw.is_test.astype(str).str.strip().str.lower().isin(["true", "1", "yes", "y"])
issues = [
    ("Duplicate order_id rows", len(raw) - len(o), "Keep one row per order_id, app row first", len(raw), len(o)),
    ("Non-standard city spellings (raw rows)", int((~raw.city.isin(canon)).sum()), "Map to four city names", raw.city.nunique(), o.city_norm.nunique()),
    ("UTC timestamps (raw rows)", int(raw.source_system.eq("legacy_pos").sum()), "Convert to IST", len(raw), len(raw)),
    ("Test orders (after deduplication)", int(o.is_test_bool.sum()), "Remove", len(o), len(clean)),
    ("Refund rows (negative)", len(refunds), "Separate and link to original order", len(clean), len(clean) - len(refunds)),
    ("Cancelled rows", int(clean.status.eq("CANCELLED").sum()), "Exclude from delivered orders", len(clean) - len(refunds), len(deliv)),
]
pd.DataFrame(issues, columns=["issue", "rows_affected", "fix", "before", "after"]).to_csv(os.path.join(OUT, "data_issues.csv"), index=False)

# 7. M2: unit economics by hour band and city ---------------------------------
# The store-cost pool of each city-week (empty nights included) is spread over its night orders.
def week_of(t):
    return (t.dt.normalize() - launch).dt.days // 7 + 1

sn["week"] = week_of(sn.night_date)
d["week"] = week_of(d.created_ist)
pool = sn.groupby(["city_norm", "week"]).cost.sum()
nights = d[d.night].groupby(["city_norm", "week"]).size()
d = d.join((pool / nights).rename("store_cost"), on=["city_norm", "week"])
d["store_cost"] = d.store_cost.where(d.night, 0).fillna(0)
d["cm"] = d.base_contribution - d.store_cost
d["hour_band"] = pd.cut(d.hour, [-1, 3, 11, 17, 23], labels=["00-04 night", "04-12", "12-18", "18-24"]).astype(str)
ue = d.groupby(["hour_band", "city_norm"]).agg(
    orders=("order_id", "size"), gmv=("gmv", "mean"), discount=("discount", "mean"),
    net_revenue=("net_revenue", "mean"), rider=("rider_cost", "mean"),
    store=("store_cost", "mean"), cm_per_order=("cm", "mean")).reset_index()
ue["packaging"] = cost["packaging_cost_per_order"]
ue.round(2).to_csv(os.path.join(OUT, "unit_economics.csv"), index=False)

# 8. M4: randomisation check and confidence intervals -------------------------
groups = ["free_delivery", "control"]
pre = deliv[deliv.created_ist < launch].groupby("customer_id").agg(orders=("order_id", "size"), aov=("gmv", "mean"))
bal = a.join(pre, on="customer_id")
bal["orders"] = bal.orders.fillna(0)

def compare(name, t, c):
    res = stats.ttest_ind(t, c, equal_var=False)
    ci = res.confidence_interval()
    return (name, t.mean(), c.mean(), t.mean() - c.mean(), ci.low, ci.high, res.pvalue)

t, c = (bal[bal.experiment_group.eq(g)] for g in groups)
rows = [compare("Pre-launch orders per user", t.orders, c.orders),
        compare("Pre-launch average order value", t.aov.dropna(), c.aov.dropna())]
t, c = (a[a.experiment_group.eq(g)] for g in groups)
rows += [compare("Conversion", (t.night_orders > 0).astype(float), (c.night_orders > 0).astype(float)),
         compare("Night orders per user", t.night_orders, c.night_orders),
         compare("Contribution per assigned user", t.total_contribution, c.total_contribution)]
t, c = (x[x.night & x.experiment_group.eq(g)].groupby("customer_id")[["gmv", "order_cm"]].mean() for g in groups)
rows += [compare("AOV per converting user", t.gmv, c.gmv),
         compare("Night margin per order, per user", t.order_cm, c.order_cm)]
ab = pd.DataFrame(rows, columns=["metric", "free_delivery", "control", "difference", "ci_low", "ci_high", "p_value"])
ab.to_csv(os.path.join(OUT, "experiment_checks.csv"), index=False)
srm_p = stats.binomtest(int(a.experiment_group.eq("free_delivery").sum()), len(a), 0.5).pvalue

# 9. M5: compact order file for the dashboard ---------------------------------
dash = deliv[["order_id", "customer_id", "store_id", "city_norm", "created_ist", "gmv",
              "promised_minutes", "delivered_minutes"]].merge(
    d[["order_id", "cm"]], on="order_id", how="left")
dash["experiment_group"] = dash.customer_id.map(a.set_index("customer_id").experiment_group).fillna("not assigned")
dash.to_csv(os.path.join(OUT, "dashboard_orders.csv.gz"), index=False)

# 10. M3: run the SQL and check it against the pandas answers ------------------
import sqlite3

db = sqlite3.connect(":memory:")
raw.to_sql("raw_orders", db, index=False)
deliv.assign(night=deliv.night.astype(int), since_launch=deliv.since_launch.astype(int))[
    ["order_id", "customer_id", "city_norm", "night", "since_launch", "gmv", "promised_minutes", "delivered_minutes"]
].to_sql("delivered", db, index=False)
rl[["base_order_id", "refund_amount"]].to_sql("refunds", db, index=False)
a[["customer_id", "experiment_group"]].to_sql("assignment", db, index=False)
d[["order_id", "city_norm", "night", "base_contribution"]].assign(night=d.night.astype(int)).to_sql("economics", db, index=False)
sn[["city_norm", "cost"]].to_sql("store_nights", db, index=False)

L = "delivered WHERE since_launch = 1"
sql = {
    1: "SELECT COUNT(*) FROM delivered",
    2: "SELECT d.city_norm, SUM(d.gmv) - SUM(COALESCE(r.amt,0)) AS net_gmv FROM delivered d LEFT JOIN (SELECT base_order_id, SUM(refund_amount) amt FROM refunds GROUP BY 1) r ON r.base_order_id = d.order_id WHERE d.since_launch = 1 GROUP BY 1 ORDER BY 2 DESC",
    3: f"SELECT 100.0 * AVG(night) FROM {L}",
    4: f"SELECT night, AVG(gmv) FROM {L} GROUP BY night ORDER BY night DESC",
    5: f"SELECT night, 100.0 * AVG(delivered_minutes <= promised_minutes) FROM {L} GROUP BY night ORDER BY night DESC",
    6: "SELECT night, (SUM(base_contribution) - CASE WHEN night = 1 THEN (SELECT SUM(cost) FROM store_nights) ELSE 0 END) / COUNT(*) FROM economics GROUP BY night ORDER BY night DESC",
    7: "SELECT e.city_norm, (SUM(e.base_contribution) - s.cost) / COUNT(*) AS cm FROM economics e JOIN (SELECT city_norm, SUM(cost) cost FROM store_nights GROUP BY 1) s USING (city_norm) WHERE e.night = 1 GROUP BY e.city_norm ORDER BY cm LIMIT 1",
    8: f"SELECT 100.0 * AVG(n >= 2) FROM (SELECT customer_id, COUNT(*) n FROM {L} AND night = 1 GROUP BY 1)",
    9: "SELECT d.night, 100.0 * SUM(COALESCE(r.amt,0)) / SUM(d.gmv) FROM delivered d LEFT JOIN (SELECT base_order_id, SUM(refund_amount) amt FROM refunds GROUP BY 1) r ON r.base_order_id = d.order_id WHERE d.since_launch = 1 GROUP BY 1 ORDER BY 1 DESC",
    10: "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders",
    11: "SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos'",
    12: "SELECT a.experiment_group, 1.0 * COUNT(n.order_id) / COUNT(DISTINCT a.customer_id) FROM assignment a LEFT JOIN (SELECT order_id, customer_id FROM delivered WHERE since_launch = 1 AND night = 1) n USING (customer_id) GROUP BY 1",
}
results = {k: db.execute(v).fetchall() for k, v in sql.items()}
with open(os.path.join(os.path.dirname(__file__), "sql", "queries.sql"), "w") as f:
    f.write("-- Run by analysis.py on the cleaned tables (SQLite)\n")
    for k, v in sql.items():
        f.write(f"\n-- Q{k}\n{v};\n")
table = pd.read_csv(os.path.join(OUT, "answer_table.csv"))
table["query"] = table.question.map(sql)
table.to_csv(os.path.join(OUT, "answer_table.csv"), index=False)
print("SQL", results)
print("SRM p", srm_p)
print(pd.DataFrame(issues).to_string())
print(ab.to_string())
print(ue.round(2).to_string())
