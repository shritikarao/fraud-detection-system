"""
Streamlit dashboard - visualizes anomalies and suspicious events.
This is what humans look at to see what's happening.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
from typing import List, Dict, Any

# API endpoint (local for now, will be ECS URL in production)
API_BASE_URL = "http://localhost:8000"


@st.cache_data(ttl=30)  # Cache for 30 seconds
def fetch_latest_anomalies(limit: int = 100, severity: str = None):
    """Fetch latest anomalies from the API"""
    try:
        url = f"{API_BASE_URL}/anomalies/latest"
        params = {"limit": limit}
        if severity:
            params["severity"] = severity
        
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching anomalies: {e}")
        return []


@st.cache_data(ttl=60)
def fetch_anomaly_stats():
    """Fetch statistics about anomalies"""
    try:
        # Get all anomalies
        response = requests.get(f"{API_BASE_URL}/anomalies", params={"limit": 1000}, timeout=5)
        response.raise_for_status()
        anomalies = response.json()
        
        if not anomalies:
            return {"total": 0, "high": 0, "medium": 0, "low": 0, "avg_score": 0.0}
        
        df = pd.DataFrame(anomalies)
        
        return {
            "total": len(df),
            "high": len(df[df["severity"] == "HIGH"]),
            "medium": len(df[df["severity"] == "MEDIUM"]),
            "low": len(df[df["severity"] == "LOW"]),
            "avg_score": df["score"].mean()
        }
    except Exception as e:
        st.error(f"Error fetching stats: {e}")
        return {"total": 0, "high": 0, "medium": 0, "low": 0, "avg_score": 0.0}


def format_anomaly_row(anomaly_data: Dict[str, Any]) -> Dict[str, Any]:
    """Format anomaly data for display"""
    anomaly = anomaly_data["anomaly"]
    event = anomaly_data["event"]
    
    return {
        "Event ID": event["id"],
        "User ID": event["user_id"],
        "Amount": f"${event.get('amount', 0):.2f}" if event.get("amount") else "N/A",
        "Merchant": event.get("merchant", "N/A"),
        "Location": event.get("location", "N/A"),
        "Anomaly Score": f"{anomaly['score']:.3f}",
        "Severity": anomaly["severity"],
        "Reasons": anomaly.get("reasons", "N/A"),
        "Timestamp": event["timestamp"]
    }


def main():
    st.set_page_config(
        page_title="Fraud Detection Dashboard",
        page_icon="🚨",
        layout="wide"
    )
    
    st.title("🚨 Fraud Detection Dashboard")
    st.markdown("Real-time monitoring of suspicious transactions and events")
    
    # Sidebar filters
    st.sidebar.header("Filters")
    
    severity_filter = st.sidebar.selectbox(
        "Severity",
        ["All", "HIGH", "MEDIUM", "LOW"],
        index=0
    )
    
    limit = st.sidebar.slider("Number of results", 10, 500, 100)
    
    # Fetch data
    with st.spinner("Loading anomalies..."):
        stats = fetch_anomaly_stats()
        anomalies = fetch_latest_anomalies(
            limit=limit,
            severity=severity_filter if severity_filter != "All" else None
        )
    
    # Stats cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Anomalies", stats["total"])
    
    with col2:
        st.metric("High Severity", stats["high"], delta=None, delta_color="inverse")
    
    with col3:
        st.metric("Medium Severity", stats["medium"])
    
    with col4:
        st.metric("Avg Score", f"{stats['avg_score']:.3f}")
    
    st.divider()
    
    # Main content
    if not anomalies:
        st.info("No anomalies found. Generate some test data to see results!")
        return
    
    # Convert to DataFrame for easier manipulation
    df_data = [format_anomaly_row(a) for a in anomalies]
    df = pd.DataFrame(df_data)
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["📊 Overview", "🔍 Anomaly Details", "📈 Trends"])
    
    with tab1:
        st.subheader("Latest Anomalies")
        
        # Color code by severity
        def color_severity(val):
            if val == "HIGH":
                return "background-color: #ffcccc"
            elif val == "MEDIUM":
                return "background-color: #fff4cc"
            else:
                return "background-color: #ccffcc"
        
        display_df = df[["Event ID", "User ID", "Amount", "Merchant", "Anomaly Score", "Severity", "Timestamp"]]
        st.dataframe(
            display_df.style.applymap(color_severity, subset=["Severity"]),
            use_container_width=True,
            hide_index=True
        )
    
    with tab2:
        st.subheader("Detailed Anomaly Information")
        
        if len(anomalies) > 0:
            selected_idx = st.selectbox(
                "Select an anomaly to view details",
                range(len(anomalies)),
                format_func=lambda i: f"Event {anomalies[i]['event']['id']} - {anomalies[i]['anomaly']['severity']} (Score: {anomalies[i]['anomaly']['score']:.3f})"
            )
            
            selected = anomalies[selected_idx]
            anomaly = selected["anomaly"]
            event = selected["event"]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Event Details")
                st.json({
                    "Event ID": event["id"],
                    "Type": event["event_type"],
                    "User ID": event["user_id"],
                    "Amount": event.get("amount"),
                    "Merchant": event.get("merchant"),
                    "Location": event.get("location"),
                    "Timestamp": event["timestamp"]
                })
            
            with col2:
                st.markdown("### Anomaly Analysis")
                st.json({
                    "Anomaly Score": f"{anomaly['score']:.3f}",
                    "Severity": anomaly["severity"],
                    "Rule Score": anomaly.get("rule_score"),
                    "Model Score": anomaly.get("model_score"),
                    "Reasons": anomaly.get("reasons")
                })
                
                # Visual score
                st.markdown("#### Score Breakdown")
                score_fig = go.Figure()
                score_fig.add_trace(go.Bar(
                    x=["Rule Score", "Model Score", "Final Score"],
                    y=[
                        anomaly.get("rule_score", 0),
                        anomaly.get("model_score", 0),
                        anomaly["score"]
                    ],
                    marker_color=["#ff9999", "#99ccff", "#ff6666"]
                ))
                score_fig.update_layout(
                    yaxis_range=[0, 1],
                    height=300,
                    showlegend=False
                )
                st.plotly_chart(score_fig, use_container_width=True)
    
    with tab3:
        st.subheader("Anomaly Trends")
        
        # Parse timestamps
        df["Timestamp"] = pd.to_datetime(df["Timestamp"])
        df["Hour"] = df["Timestamp"].dt.floor("H")
        
        # Group by hour
        # Convert anomaly score to numeric (it's stored as string like "0.750")
        df["Score_Numeric"] = pd.to_numeric(df["Anomaly Score"], errors="coerce")
        
        hourly = df.groupby("Hour").agg({
            "Severity": "count",
            "Score_Numeric": "mean"
        }).reset_index()
        hourly.columns = ["Hour", "Count", "Avg Score"]
        
        # Plot
        fig = px.line(
            hourly,
            x="Hour",
            y="Count",
            title="Anomalies Over Time",
            labels={"Count": "Number of Anomalies", "Hour": "Time"}
        )
        fig.update_traces(line_color="#ff6666", line_width=2)
        st.plotly_chart(fig, use_container_width=True)
        
        # Severity breakdown
        severity_counts = df["Severity"].value_counts()
        fig2 = px.pie(
            values=severity_counts.values,
            names=severity_counts.index,
            title="Severity Distribution",
            color_discrete_map={
                "HIGH": "#ff6666",
                "MEDIUM": "#ffcc66",
                "LOW": "#66ff66"
            }
        )
        st.plotly_chart(fig2, use_container_width=True)
    
    # Refresh button
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()


if __name__ == "__main__":
    main()

