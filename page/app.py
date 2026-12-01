"""One page: this week's forecast with its range, how past forecasts scored, and the staff planned from it.

    streamlit run page/app.py

It reads the files the weekly run commits every Monday, so it is current without a run of its own.
"""
import altair as alt
import pandas as pd
import streamlit as st

import view

INK, BLUE = "#1f2937", "#2563eb"

st.set_page_config(page_title="Complaint Volume Forecast", page_icon=None, layout="centered")
s = view.settings()
model = s["staffing_model"]
frame, wide = view.log(), view.weekly()
last = view.newest(frame, model)
origin, made_on = last.origin.max(), last.made_on.max()
ahead = view.plan_week(frame, model, s)
target = ahead.target.iloc[0]
level = int(100 * s["service_level"])

st.title("Complaint Volume Forecast")
st.caption(f"Weekly consumer complaints by product line, from the CFPB's public Consumer Complaint Database. "
           f"Last weekly run: {made_on}. Counts are trusted through the week of {origin:%B} {origin.day}, {origin.year}: "
           "newer weeks are still filling in.")

people = view.staff(frame, model, s)
a, b, c = st.columns(3)
a.metric(f"Forecast, week of {target:%b} {target.day}", f"{ahead['mean'].sum():,.0f}", help="All nine lines together, six weeks after the last trusted week.")
b.metric(f"Agents planned ({level}% level)", f"{sum(people['agents'].values()) + people['generalists']:,}")
c.metric("Planned cost for the week", f"${people['cost']:,.0f}")

st.subheader("One line, with its range")
order = ahead["mean"].sort_values(ascending=False).index.tolist()
line = st.selectbox("Product line", order)
past = view.history(wide, line, origin)
mine = last[last.line == line]
came = view.scored(frame, model)
came = came[came.line == line]

tip_week = alt.Tooltip("week:T", title="Week of", format="%b %d, %Y")
base = alt.Chart(past).mark_line(color=INK, strokeWidth=2).encode(
    x=alt.X("week:T", title=None), y=alt.Y("complaints:Q", title="Complaints a week", scale=alt.Scale(zero=False)),
    tooltip=[tip_week, alt.Tooltip("complaints:Q", title="Complaints", format=",")])
tips = [alt.Tooltip("target:T", title="Week of", format="%b %d, %Y"), alt.Tooltip("h:Q", title="Weeks ahead"),
        alt.Tooltip("mean:Q", title="Forecast", format=",.0f"), alt.Tooltip("low:Q", title="Low", format=",.0f"),
        alt.Tooltip("high:Q", title="High", format=",.0f")]
band = alt.Chart(mine).mark_area(color=BLUE, opacity=0.18).encode(x="target:T", y="low:Q", y2="high:Q", tooltip=tips)
dots = alt.Chart(mine).mark_point(color=BLUE, filled=True, size=70, stroke="white", strokeWidth=2).encode(x="target:T", y="mean:Q", tooltip=tips)
layers = [band, base, dots]
if len(came):
    layers.append(alt.Chart(came).mark_point(color=INK, shape="diamond", filled=True, size=80, stroke="white", strokeWidth=2).encode(
        x="target:T", y="actual:Q", tooltip=[alt.Tooltip("target:T", title="Week of", format="%b %d, %Y"),
                                             alt.Tooltip("actual:Q", title="Real count", format=",.0f"),
                                             alt.Tooltip("mean:Q", title="Was forecast", format=",.0f")]))
st.altair_chart(alt.layer(*layers).properties(height=340).configure_axis(grid=True, gridColor="#e5e7eb", domain=False, labelColor="#4b5563", titleColor="#4b5563"),
                width="stretch")
st.caption(f"Dark line: the counts trusted so far. Blue dots: the forecast for 1, 2, 4, 6 and 8 weeks ahead ({view.NAMES[model].lower()}), "
           "with the band its range from past errors. Diamonds: real counts that have arrived for forecasts logged earlier.")

st.subheader(f"Every line, week of {target:%B} {target.day}")
table = ahead.reset_index()[["line", "mean", "low", "high", "level"]].round(0)
table.columns = ["Line", "Forecast", "Low", "High", f"Plan to ({level}%)"]
st.dataframe(table.style.format({c: "{:,.0f}" for c in table.columns[1:]}), hide_index=True, width="stretch")

st.subheader("How the logged forecasts scored")
board = view.scoreboard(frame, model)
if board.empty:
    st.write("None yet. A forecast is scored once its week is old enough to trust.")
else:
    st.dataframe(board, hide_index=True, width="stretch")
    st.caption("Every forecast is logged the day it is made and scored when the real count arrives. Nothing is scored after the fact.")

st.subheader("Staff for that week")
teams = pd.DataFrame([{"Team": t, "Agents": n} for t, n in people["agents"].items()] + [{"Team": "Generalists", "Agents": people["generalists"]}])
st.dataframe(teams, hide_index=True, width="stretch")

st.subheader("What this is, and is not")
st.markdown(
    "- An independent project on public data: counts only, no complaint text and no personal data.\n"
    "- The staffing numbers use handling times and costs set in the project's settings. They are assumptions, not a real team's.\n"
    "- No service level covers a spike. In one week of January 2025 one line received about a hundred times its usual volume.\n"
    "- The page shows what the weekly run produced. It fits no model of its own.")
st.markdown("Code, method and results: [github.com/Shrikant-Sharma/complaint-volume-forecast](https://github.com/Shrikant-Sharma/complaint-volume-forecast)")
