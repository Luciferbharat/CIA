import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Strategic Briefs | Pharma Intel", page_icon="📝", layout="wide")

st.title("Strategic Marketing Briefs 📝")
st.markdown("Autonomous intelligence aggregated into strategy-ready briefs with visual analysis.")

backend_url = st.session_state.get("backend_url", "http://localhost:8005")

@st.cache_data(ttl=600)
def fetch_latest_brief():
    try:
        resp = requests.get(f"{backend_url}/briefs/latest", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except: pass
    return None

def render_action_block(action):
    with st.expander(f"📍 {action.get('agent', 'Agent')} Recommendation: {action.get('brand', action.get('target_brand', 'Market'))}"):
        st.subheader("Reasoning")
        for r in action.get("reasoning", []):
            st.write(f"- {r}")
        
        st.subheader("Recommended Actions")
        actions = action.get("recommendations", action.get("recommended_actions", []))
        for a in actions:
            st.info(a)

# --- 1. Fetch Data ---
with st.spinner("Generating Strategic Brief..."):
    brief = fetch_latest_brief()

if not brief:
    st.warning("No strategic brief available. Ensure news is ingested and classified.")
elif "status" in brief and brief["status"] == "error":
    st.error(brief["message"])
else:
    # Layout Header
    col_h1, col_h2 = st.columns([3, 1])
    with col_h1:
        st.header(brief.get("title", "Market Brief"))
        st.caption(f"Generated at: {brief.get('generated_at')}")
    with col_h2:
        st.markdown(f'<a href="{backend_url}/briefs/download" target="_blank"><button style="width:100%; height: 50px; background-color: #ea4335; color: white; border-radius: 10px; border: none; font-weight: bold; cursor: pointer;">📥 Download PDF Report</button></a>', unsafe_allow_html=True)

    st.markdown("---")
    
    # --- 1. Visual Analysis ---
    st.subheader("📊 Market Visual Intelligence")
    tab_m, tab_p = st.tabs(["🚀 Momentum Activity", "💰 Price Synthesis"])
    
    with tab_m:
        momentum_data = brief.get("brand_momentum", [])
        if momentum_data:
            df_m = pd.DataFrame(momentum_data)
            fig_m = px.line(df_m, x="date", y="score", color="brand", 
                            title="Market Momentum Trends", template="plotly_dark")
            st.plotly_chart(fig_m, use_container_width=True)
            st.info("**AI Analysis**: Momentum spikes indicate aggressive market entry or significant regulatory milestones.")
        else:
            st.info("No momentum data available for this week.")

    with tab_p:
        analytics = brief.get("analytics_summary", {})
        price_data = analytics.get("price_trends", [])
        if price_data:
            df_p = pd.DataFrame(price_data)
            fig_p = px.scatter(df_p, x="date", y="price", color="brand", 
                               size="price", title="Pricing Map", template="plotly_dark")
            st.plotly_chart(fig_p, use_container_width=True)
            st.info("**AI Analysis**: Pricing concentration suggests competitive unit economics.")
        else:
            st.info("No pricing data found.")

    st.markdown("---")
    
    # --- 2. Competitive Landscape ---
    st.subheader("🏁 Competitive Landscape Summary")
    comp_data = analytics.get("competitive_edge", [])
    if comp_data:
        df_c = pd.DataFrame(comp_data)
        st.table(df_c[["brand", "launches", "advantage", "disadvantage"]])

    st.markdown("---")
    
    # --- 3. Agent Actions ---
    st.subheader("🧠 Strategy Recommendations")
    for action in brief.get("agent_actions", []):
        render_action_block(action)

if st.button("Back to Dashboard"):
    st.switch_page("app.py")
