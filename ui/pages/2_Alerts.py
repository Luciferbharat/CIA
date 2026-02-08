import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from ui.components.cards import render_alert_card

st.set_page_config(page_title="Alerts | Pharma Intel", page_icon="🚨", layout="wide")

st.title("Market Alerts & Analytics 🚨")
st.markdown("Real-time monitoring and financial analysis of pharmaceutical market events.")

backend_url = st.session_state.get("backend_url", "http://localhost:8005")

@st.cache_data(ttl=300) # 5m cache
def fetch_alerts():
    try:
        resp = requests.get(f"{backend_url}/query/alerts", timeout=3)
        return resp.json() if resp.status_code == 200 else []
    except: return []

@st.cache_data(ttl=300)
def fetch_analytics():
    try:
        resp = requests.get(f"{backend_url}/query/analytics", timeout=3)
        return resp.json() if resp.status_code == 200 else {}
    except: return {}

@st.cache_data(ttl=600)
def get_ai_narrative(topic):
    try:
        query = f"Provide a brief 3-sentence executive summary of the {topic} shown in the dashboard. focus on strategic impact."
        resp = requests.post(f"{backend_url}/query/", json={"query": query}, timeout=10)
        return resp.json().get("insight", "AI Strategic analysis is currently being updated...")
    except: return "Strategic engine is warming up..."

# --- 1. Fetch Data ---
with st.spinner("Analyzing Market Signals..."):
    alerts = fetch_alerts()
    analytics = fetch_analytics()

# --- 2. Alerts Section ---
st.subheader("Recent Market Alerts")
if not alerts:
    st.info("No active alerts. Monitoring for new market signals...")
else:
    col_a, col_b = st.columns(2)
    for i, alert in enumerate(alerts[:6]): # Show top 6 alerts
        with (col_a if i % 2 == 0 else col_b):
            render_alert_card(alert)

st.markdown("---")

# --- 3. Analytics Dashboard ---
st.subheader("📈 Market Intelligence Dashboard")

if not analytics or not analytics.get("competitive_edge"):
    st.info("Insufficient data for deep analysis. Categorized signals are required for charts.")
else:
    # --- AI Strategic Narrative ---
    st.info(f"🧠 **AI Strategic Analysis**: {get_ai_narrative('current market alerts and pricing trends')}")

    tab1, tab2, tab3 = st.tabs(["💰 Price Trends", "⚔️ Competitive Advantage", "📊 Profit/Loss Table"])
    
    with tab1:
        st.write("Tracking drug price fluctuations over time.")
        price_data = analytics.get("price_trends", [])
        if price_data:
            df_price = pd.DataFrame(price_data)
            fig_price = px.line(df_price, x="date", y="price", color="brand", 
                                markers=True, title="Unit Price Trends ($)",
                                template="plotly_dark")
            st.plotly_chart(fig_price, use_container_width=True)
        else:
            st.warning("No price metrics extracted yet.")

    with tab2:
        st.write("Market positioning based on Clinical & Regulatory milestones.")
        comp_data = analytics.get("competitive_edge", [])
        if comp_data:
            df_comp = pd.DataFrame(comp_data)
            fig_comp = px.bar(df_comp, x="brand", y=["advantage", "disadvantage"],
                              barmode="group", title="Advantage vs Disadvantage Score",
                              template="plotly_dark",
                              color_discrete_map={"advantage": "#34a853", "disadvantage": "#ea4335"})
            st.plotly_chart(fig_comp, use_container_width=True)
        else:
            st.warning("No competitive metrics found.")

    with tab3:
        st.write("Estimated Profitability based on Launch Intensity.")
        if comp_data:
            df_table = pd.DataFrame(comp_data)
            df_table["Status"] = df_table.apply(lambda x: "High Margin" if x["advantage"] > x["disadvantage"] else "Under Pressure", axis=1)
            st.table(df_table[["brand", "launches", "advantage", "disadvantage", "Status"]])

if st.button("Back to Dashboard"):
    st.switch_page("app.py")
