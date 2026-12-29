import streamlit as st
from engine import assets, estimate

st.set_page_config(page_title="BuildMind • Model lab", page_icon="🏗️", layout="wide")
st.markdown("[← BuildMind AI](/)")
st.title("Model lab")
st.caption("Synthetic evaluation only  /  Reproducible seed 42")
r = assets()
a, b, c = st.columns(3)
a.metric("Cost error · MAPE", f"{r['metrics']['cost_mape_pct']}%")
b.metric("Floor group gap", f"{r['metrics']['floor_group_gap_pp']} pp")
c.metric(
    "Text accuracy · 8 examples", f"{r['metrics']['document_accuracy'] * 100:.0f}%"
)
st.subheader("Cost error by number of floors")
st.bar_chart(
    {"Floors": list(r["groups"]), "Error (%)": list(r["groups"].values())},
    x="Floors",
    y="Error (%)",
    color="#078571",
)
st.write(
    "Fairlearn compares percentage errors across floor counts. This checks consistency across building types. It does not establish demographic fairness or field accuracy."
)
st.subheader("Try a change in material prices")
price = st.slider("Cement per bag (₹)", 280, 580, 400)
steel = st.slider("Steel per kg (₹)", 45, 95, 65)
st.metric(
    "Example budget • 1,200 sq ft, 2 floors",
    f"₹{estimate(dict(area=1200, floors=2, cement=price, steel=steel, labor=400, finish=500))['total']:,}",
)
st.caption(
    "XGBoost • 5,000 synthetic training rows, 1,000 holdout. Naive Bayes • 96 training phrases, 8 held-out examples."
)
st.code("MLflow run " + r["run"])
