import streamlit as st
import requests
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Trends | Pharma Intel", page_icon="📊", layout="wide")

st.title("Sentiment Analysis & Brand Comparison 📊")
st.markdown("Visualizing market perception, brand momentum shifts, and head-to-head differences.")

backend_url = st.session_state.get("backend_url", "http://localhost:8005")

@st.cache_data(ttl=300)
def fetch_momentum():
    try:
        resp = requests.get(f"{backend_url}/query/momentum", timeout=3)
        return resp.json() if resp.status_code == 200 else []
    except: return []

@st.cache_data(ttl=300)
def fetch_analytics():
    try:
        resp = requests.get(f"{backend_url}/query/analytics", timeout=3)
        return resp.json() if resp.status_code == 200 else {}
    except: return {}

@st.cache_data(ttl=600)
def get_ai_trend_analysis(brands):
    try:
        query = f"Compare the market momentum and competitive edge of {', '.join(brands)}. Identify the strategic leader and why."
        resp = requests.post(f"{backend_url}/query/", json={"query": query}, timeout=10)
        return resp.json().get("insight", "Deep analysis is being prepared...")
    except: return "AI analysis offline."

# --- 1. Fetch Data ---
with st.spinner("Synthesizing Brand Intelligence..."):
    momentum_data = fetch_momentum()
    analytics = fetch_analytics()

# --- 2. Brand Comparison Selection ---
st.sidebar.title("Compare Brands")
all_brands = sorted(list(set(item['brand'] for item in momentum_data))) if momentum_data else []

if not all_brands:
    st.info("Ingest more data to enable Brand Comparison.")
else:
    st.sidebar.markdown("### 📊 From Database")
    col1_sel, col2_sel = st.sidebar.columns(2)
    brand_a = col1_sel.selectbox("Select Brand A", all_brands, index=0)
    brand_b = col2_sel.selectbox("Select Brand B", all_brands, index=min(1, len(all_brands)-1))
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔍 Manual Company Search")
    st.sidebar.caption("Enter ANY pharma company name for live stock data")
    
    manual_company_a = st.sidebar.text_input("Company A (e.g., Pfizer, Merck)", value="")
    manual_company_b = st.sidebar.text_input("Company B (e.g., Johnson & Johnson)", value="")
    
    # Determine which brands to use for stock comparison
    stock_brand_a = manual_company_a.strip() if manual_company_a.strip() else brand_a
    stock_brand_b = manual_company_b.strip() if manual_company_b.strip() else brand_b

    # --- 3. Momentum Chart (Stock Style) ---
    st.subheader(f"📈 Momentum Index: {brand_a} vs {brand_b}")
    df_m = pd.DataFrame(momentum_data)
    
    # Filter for selected brands
    df_compare = df_m[df_m['brand'].isin([brand_a, brand_b])].sort_values('date')
    
    if not df_compare.empty:
        fig_m = px.line(df_compare, x="date", y="score", color="brand", 
                        line_shape="spline", render_mode="svg",
                        title="Market Activity Momentum (Weighted Score)",
                        template="plotly_dark",
                        labels={"score": "Momentum Score", "date": "Timeline"})
        st.plotly_chart(fig_m, use_container_width=True)
    else:
        st.warning("Insufficient time-series data for comparison.")

    st.markdown("---")

    # --- 4. Detailed Difference Table ---
    st.subheader("🏁 Head-to-Head Analysis")
    comp_data = analytics.get("competitive_edge", [])
    
    data_a = next((item for item in comp_data if item['brand'] == brand_a), {"advantage": 0, "disadvantage": 0, "launches": 0})
    data_b = next((item for item in comp_data if item['brand'] == brand_b), {"advantage": 0, "disadvantage": 0, "launches": 0})

    col_a, col_b = st.columns(2)
    
    with col_a:
        st.metric(f"{brand_a} Advantage", data_a["advantage"], delta=int(data_a["advantage"] - data_b["advantage"]))
        st.write(f"**Total Launches**: {data_a['launches']}")
        st.progress(min(1.0, data_a["advantage"] / (max(1, data_a["advantage"] + data_a["disadvantage"]))))
        
    with col_b:
        st.metric(f"{brand_b} Advantage", data_b["advantage"], delta=int(data_b["advantage"] - data_a["advantage"]))
        st.write(f"**Total Launches**: {data_b['launches']}")
        st.progress(min(1.0, data_b["advantage"] / (max(1, data_b["advantage"] + data_b["disadvantage"]))))

    # --- 5. Competitive Details ---
    st.markdown("### 🔍 Strategic Differences")
    diff_df = pd.DataFrame([
        {"Metric": "Launches", brand_a: data_a["launches"], brand_b: data_b["launches"]},
        {"Metric": "Regulatory Wins", brand_a: data_a["advantage"], brand_b: data_b["advantage"]},
        {"Metric": "Market Setbacks", brand_a: data_a["disadvantage"], brand_b: data_b["disadvantage"]}
    ])
    st.table(diff_df)

    st.markdown("---")
    
    # --- 6. LIVE STOCK MARKET DASHBOARD (NEW) ---
    st.subheader("📈 Live Stock Market Performance")
    
    # Show which companies are being compared
    if manual_company_a.strip() or manual_company_b.strip():
        st.caption(f"🔍 **Custom Search**: Comparing {stock_brand_a} vs {stock_brand_b} (Real-time intraday data)")
    else:
        st.caption(f"📊 **Database Brands**: Comparing {stock_brand_a} vs {stock_brand_b} (Real-time intraday data)")
    
    # Auto-refresh toggle
    auto_refresh = st.checkbox("Enable Auto-Refresh (30s)", value=False)
    
    if auto_refresh:
        import time
        time.sleep(30)
        st.rerun()
    
    with st.spinner("Fetching live market data..."):
        try:
            live_resp = requests.get(f"{backend_url}/query/stocks/live?brands={stock_brand_a},{stock_brand_b}", timeout=30)
            if live_resp.status_code == 200:
                live_data = live_resp.json()
                
                if live_data and len(live_data) >= 2:
                    # Display live metrics for both brands
                    col_stock_a, col_stock_b = st.columns(2)
                    
                    for idx, stock in enumerate(live_data):
                        col = col_stock_a if idx == 0 else col_stock_b
                        
                        with col:
                            # Price card with live metrics
                            change_color = "🟢" if stock["change"] >= 0 else "🔴"
                            st.markdown(f"### {stock['brand']} ({stock['ticker']})")
                            st.metric(
                                label=stock['company'],
                                value=f"${stock['current_price']}",
                                delta=f"{stock['change']} ({stock['change_percent']}%)"
                            )
                            
                            # Live metrics table
                            st.markdown(f"""
                            | Metric | Value |
                            |--------|-------|
                            | **High** | ${stock['day_high']} |
                            | **Low** | ${stock['day_low']} |
                            | **Volume** | {stock['volume']:,} |
                            | **Prev Close** | ${stock['prev_close']} |
                            | **Last Updated** | {stock['last_updated']} |
                            """)
                    
                    st.markdown("---")
                    
                    # Intraday comparison graph with Google Finance style
                    st.subheader("Intraday Price Movement")
                    
                    # Prepare data for plotting
                    all_intraday = []
                    for stock in live_data:
                        for point in stock["intraday_data"]:
                            all_intraday.append({
                                "Brand": f"{stock['brand']}",
                                "Ticker": stock['ticker'],
                                "Time": point["time"],
                                "Price (USD)": point["price"],
                                "Volume": point["volume"],
                                "Company": stock['company']
                            })
                    
                    if all_intraday:
                        df_intraday = pd.DataFrame(all_intraday)
                        
                        # Create Google Finance-style chart
                        from plotly.subplots import make_subplots
                        import plotly.graph_objects as go
                        
                        # Create subplot with 2 rows (price and volume)
                        fig = make_subplots(
                            rows=2, cols=1,
                            shared_xaxes=True,
                            vertical_spacing=0.05,
                            row_heights=[0.75, 0.25]
                        )
                        
                        # Get unique brands
                        brands = df_intraday['Brand'].unique()
                        
                        for idx, brand in enumerate(brands):
                            brand_data = df_intraday[df_intraday['Brand'] == brand]
                            ticker = brand_data['Ticker'].iloc[0]
                            
                            # Determine if stock is up or down
                            first_price = brand_data['Price (USD)'].iloc[0]
                            last_price = brand_data['Price (USD)'].iloc[-1]
                            is_up = last_price >= first_price
                            
                            # Green for up, Red for down (Google Finance style)
                            line_color = '#0f9d58' if is_up else '#db4437'
                            fill_color = 'rgba(15, 157, 88, 0.1)' if is_up else 'rgba(219, 68, 55, 0.1)'
                            
                            # Price line with area fill
                            fig.add_trace(
                                go.Scatter(
                                    x=brand_data['Time'],
                                    y=brand_data['Price (USD)'],
                                    name=f"{brand} ({ticker})",
                                    mode='lines',
                                    line=dict(color=line_color, width=2.5),
                                    fill='tozeroy',
                                    fillcolor=fill_color,
                                    hovertemplate='<b>%{y:.2f} USD</b><br>%{x}<extra></extra>'
                                ),
                                row=1, col=1
                            )
                            
                            # Volume bars (gray color like Google Finance)
                            fig.add_trace(
                                go.Bar(
                                    x=brand_data['Time'],
                                    y=brand_data['Volume'],
                                    name=f"Volume",
                                    marker_color='rgba(128, 128, 128, 0.3)',
                                    showlegend=False,
                                    hovertemplate='<b>Vol:</b> %{y:,}<extra></extra>'
                                ),
                                row=2, col=1
                            )
                        
                        # Update layout for Google Finance white theme
                        fig.update_layout(
                            template="plotly_white",
                            height=550,
                            hovermode='x unified',
                            showlegend=True,
                            legend=dict(
                                orientation="h",
                                yanchor="top",
                                y=-0.15,
                                xanchor="center",
                                x=0.5
                            ),
                            margin=dict(l=60, r=30, t=30, b=60),
                            plot_bgcolor='white',
                            paper_bgcolor='white'
                        )
                        
                        # Update axes for clean look
                        fig.update_xaxes(
                            row=2, col=1,
                            tickangle=0,
                            nticks=12,
                            showgrid=False,
                            showline=True,
                            linewidth=1,
                            linecolor='lightgray'
                        )
                        
                        fig.update_yaxes(
                            row=1, col=1,
                            showgrid=True,
                            gridcolor='rgba(0, 0, 0, 0.05)',
                            showline=False,
                            tickformat=',.2f'
                        )
                        
                        fig.update_yaxes(
                            row=2, col=1,
                            showgrid=False,
                            showline=False,
                            tickformat='.2s'
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                    
                    st.caption(f"**LLM Mapping**: {live_data[0]['brand']} → {live_data[0]['company']} | {live_data[1]['brand']} → {live_data[1]['company']}")
                    
                elif live_data and len(live_data) == 1:
                    st.info(f"Only found live data for {live_data[0]['brand']}. The other brand may not be publicly traded.")
                else:
                    st.info("LLM could not map these brands to stock tickers. Try major pharma brands like Pfizer, Merck, or Novo Nordisk.")
            else:
                st.warning("Live stock API is offline.")
        except requests.exceptions.Timeout:
            st.error("Live data fetch timed out. Please try again.")
        except Exception as e:
            st.error(f"Live stock fetch failed: {str(e)}")
    
    st.markdown("---")
    
    # --- AI Strategic Insight (Moved to Bottom) ---
    st.info(f"🧠 **AI Strategic Comparison**: {get_ai_trend_analysis([brand_a, brand_b])}")

if st.button("Back to Dashboard"):
    st.switch_page("app.py")
