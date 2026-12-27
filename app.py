"""Dashboard: one recommendation first, then the evidence behind it."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

OUT = Path(__file__).parent / "outputs"
RED, GREEN, BLUE = "#d1495b", "#2a9d8f", "#3a6ea5"

st.set_page_config(page_title="Zippto: is night delivery worth it?", page_icon="🌙", layout="wide")


def load(name):
    return pd.read_csv(OUT / name)


answers, weekly = load("answer_table.csv"), load("weekly_experiment.csv")
kpi = load("kpis.csv").set_index("metric")["value"]
exp = json.loads((OUT / "experiment_stats.json").read_text())
night_cm = kpi["Night contribution margin/order (INR)"]
day_cm = kpi["Day contribution margin/order (INR)"]

st.title("Is night delivery worth it?")
st.markdown(
    "**Not yet.** Don’t roll out free delivery to everyone. Fix the cost to serve first, "
    "starting with Hyderabad and Gurugram."
)
a, b, c = st.columns(3)
a.metric("Margin per night order", f"-₹{abs(night_cm):,.2f}")
b.metric("Margin per day order", f"₹{day_cm:,.2f}")
c.metric("Night share of orders", f"{kpi['Night share (%)']:.2f}%")

explore, where, test, detail = st.tabs(["Explore", "Where we lose money", "Free-delivery test", "All 12 answers"])

@st.cache_data
def load_orders():
    df = pd.read_csv(OUT / "dashboard_orders.csv.gz", parse_dates=["created_ist"])
    df["city"] = df.city_norm.str.title()
    df["week"] = (df.created_ist.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    df["hour_band"] = pd.cut(df.created_ist.dt.hour, [-1, 3, 11, 17, 23],
                             labels=["00-04 night", "04-12", "12-18", "18-24"]).astype(str)
    df["on_time"] = df.delivered_minutes <= df.promised_minutes
    return df


def summarise(df, by):
    g = df.groupby(by)
    out = g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("cm", "mean"), on_time_pct=("on_time", "mean"))
    out["on_time_pct"] *= 100
    per_customer = df.groupby([by, "customer_id"]).size()
    out["repeat_rate_pct"] = per_customer.ge(2).groupby(level=0).mean() * 100
    return out.reset_index().round(2)


with explore:
    orders = load_orders()
    for column, label, key in zip(st.columns(4), ["City", "Hour band", "Week", "Experiment group"],
                                  ["city", "hour_band", "week", "experiment_group"]):
        picked = column.multiselect(label, sorted(orders[key].unique()), placeholder="All")
        if picked:
            orders = orders[orders[key].isin(picked)]
    st.caption("Week 9 starts on 28 September (launch). Margin covers orders since launch only; "
               "night store costs include empty store-nights, spread over each city-week’s night orders.")
    if orders.empty:
        st.info("No orders match these filters.")
    else:
        cm = orders.cm.mean()
        repeat = orders.groupby("customer_id").size().ge(2).mean() * 100
        values = [("Orders", f"{len(orders):,}"), ("GMV", f"₹{orders.gmv.sum():,.0f}"),
                  ("AOV", f"₹{orders.gmv.mean():,.2f}"),
                  ("Margin / order", "n/a" if pd.isna(cm) else f"₹{cm:,.2f}"),
                  ("Repeat rate", f"{repeat:.1f}%"), ("On time", f"{orders.on_time.mean() * 100:.1f}%")]
        for column, (label, value) in zip(st.columns(6), values):
            column.metric(label, value)
        weekly_view = summarise(orders, "week")
        choice = st.selectbox("Weekly trend of", list(weekly_view.columns[1:]))
        st.plotly_chart(px.line(weekly_view, x="week", y=choice, markers=True), width="stretch")
        st.subheader("Drill down: city, then store, then orders")
        st.dataframe(summarise(orders, "city"), hide_index=True, width="stretch")
        city = st.selectbox("City", sorted(orders.city.unique()))
        in_city = orders[orders.city == city]
        st.dataframe(summarise(in_city, "store_id"), hide_index=True, width="stretch")
        store = st.selectbox("Store", sorted(in_city.store_id.unique()))
        st.dataframe(in_city[in_city.store_id == store].sort_values("created_ist", ascending=False)
                     [["order_id", "created_ist", "gmv", "cm", "on_time", "experiment_group"]].head(500),
                     hide_index=True, width="stretch")

with where:
    st.dataframe(load("unit_economics.csv"), hide_index=True, width="stretch")
    margins = load("city_night_margin.csv")
    margins["city"] = margins.city.str.title()
    fig = px.bar(margins, x="city", y="night_cm_per_order_inr", text_auto=".2f",
                 title="Margin per night order (₹)",
                 labels={"city": "", "night_cm_per_order_inr": "₹ per order"})
    fig.update_traces(marker_color=[RED if v < -20 else BLUE for v in margins.night_cm_per_order_inr])
    st.plotly_chart(fig, width="stretch")
    gmv = load("city_net_gmv.csv")
    gmv["city"] = gmv.city.str.title()
    st.plotly_chart(px.bar(gmv, x="city", y="net_gmv_inr", title="Net GMV since launch (₹)",
                           labels={"city": "", "net_gmv_inr": "₹"},
                           color_discrete_sequence=[BLUE]), width="stretch")

with test:
    x, y, z = st.columns(3)
    x.metric("Lift over 8 weeks", f"+{exp['lift_pct']:.2f}%")
    y.metric("Lift in week 1", f"{weekly.lift_pct.iloc[0]:+.1f}%")
    z.metric("Lift in week 8", f"{weekly.lift_pct.iloc[-1]:+.1f}%")
    fig = px.line(weekly, x="week", y="lift_pct", markers=True, title="The night-order lift fades",
                  labels={"week": "Week since launch", "lift_pct": "Lift (%)"},
                  color_discrete_sequence=[GREEN])
    fig.add_hline(y=0, line_dash="dot")
    st.plotly_chart(fig, width="stretch")
    lo, hi = exp["bootstrap_95ci_lift_pct"]
    st.caption(f"95% CI for the overall lift: {lo:.2f}% to {hi:.2f}%. "
               f"Contribution per assigned user changed by ₹{exp['contribution_per_assigned_user_difference_inr']:.2f}.")

    st.subheader("Randomisation check and effects (95% CI)")
    st.dataframe(load("experiment_checks.csv"), hide_index=True, width="stretch")

with detail:
    st.dataframe(answers[["question", "metric", "answer"]], hide_index=True, width="stretch")
    with st.expander("Queries and data quality"):
        st.dataframe(answers[["question", "query"]], hide_index=True, width="stretch")
        st.json(json.loads((OUT / "data_quality.json").read_text()))
