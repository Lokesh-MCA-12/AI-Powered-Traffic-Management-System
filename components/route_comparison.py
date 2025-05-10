import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
import json

def display_route_comparison(pickup_location, dropoff_location, optimization_criterion="Fastest Route"):
    """
    Display a comparison of different route options
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        optimization_criterion (str): Selected optimization criterion
    """
    st.subheader("Route Comparison")
    
    # Generate comparison data for different route options
    route_options = ["Fastest Route", "Shortest Distance", "Least Traffic", "Weather-Aware", "Avoid Traffic Signals"]
    
    # Base values for comparison
    base_distance = random.uniform(180, 350)  # km
    base_duration = base_distance * 1.2  # minutes (roughly 60 km/h average)
    base_signals = random.randint(12, 25)
    base_toll = random.randint(1, 4) * 50  # INR
    
    # Create data for each route option with different tradeoffs
    routes_data = []
    
    # Fastest route - good duration but may have more tolls
    routes_data.append({
        "option": "Fastest Route",
        "distance_km": base_distance * 1.05,
        "duration_min": base_duration * 0.85,
        "traffic_signals": base_signals * 0.9,
        "toll_cost": base_toll * 1.5,
        "congestion": "Low",
        "recommended": optimization_criterion == "Fastest Route"
    })
    
    # Shortest route - shorter distance but might take longer
    routes_data.append({
        "option": "Shortest Distance",
        "distance_km": base_distance * 0.9,
        "duration_min": base_duration * 1.1,
        "traffic_signals": base_signals * 1.2,
        "toll_cost": base_toll * 0.8,
        "congestion": "Medium",
        "recommended": optimization_criterion == "Shortest Distance"
    })
    
    # Least traffic - avoids congestion but may be longer
    routes_data.append({
        "option": "Least Traffic",
        "distance_km": base_distance * 1.15,
        "duration_min": base_duration * 0.95,
        "traffic_signals": base_signals * 0.7,
        "toll_cost": base_toll * 1.2,
        "congestion": "Very Low",
        "recommended": optimization_criterion == "Least Traffic"
    })
    
    # Weather-aware - safer but possibly longer route
    routes_data.append({
        "option": "Weather-Aware",
        "distance_km": base_distance * 1.08,
        "duration_min": base_duration * 1.05,
        "traffic_signals": base_signals * 0.85,
        "toll_cost": base_toll * 1.0,
        "congestion": "Low",
        "recommended": optimization_criterion == "Weather-Aware"
    })
    
    # Avoid signals - fewer interruptions but may be longer
    routes_data.append({
        "option": "Avoid Traffic Signals",
        "distance_km": base_distance * 1.12,
        "duration_min": base_duration * 0.92,
        "traffic_signals": base_signals * 0.5,
        "toll_cost": base_toll * 1.3,
        "congestion": "Medium",
        "recommended": optimization_criterion == "Avoid Traffic Signals"
    })
    
    # Convert to DataFrame
    df = pd.DataFrame(routes_data)
    
    # Format numeric columns for display
    df["distance_km"] = df["distance_km"].round(1)
    df["duration_min"] = df["duration_min"].round(0).astype(int)
    df["traffic_signals"] = df["traffic_signals"].round(0).astype(int)
    df["toll_cost"] = df["toll_cost"].round(0).astype(int)
    
    # Add formatted duration for display
    df["duration_formatted"] = df["duration_min"].apply(lambda x: f"{int(x/60)}h {int(x%60)}m")
    
    # Highlight the recommended route
    st.markdown(f"### Comparing routes from {pickup_location} to {dropoff_location}")
    
    # Create a visual comparison
    df_display = df[["option", "distance_km", "duration_formatted", "traffic_signals", "toll_cost", "congestion"]]
    df_display = df_display.rename(columns={
        "option": "Route Option",
        "distance_km": "Distance (km)",
        "duration_formatted": "Travel Time",
        "traffic_signals": "Traffic Signals",
        "toll_cost": "Toll Cost (₹)",
        "congestion": "Congestion"
    })
    
    # Create interactive cards for each route option
    for _, row in df.iterrows():
        is_recommended = row["recommended"]
        card_style = "background-color: #F0FFF7; border-left: 5px solid #63FF8C;" if is_recommended else "background-color: #F5F7FF;"
        
        st.markdown(f"""
        <div style="{card_style} padding: 15px; border-radius: 5px; margin-bottom: 10px;">
            <h4 style="margin-top: 0;">{row['option']} {' ✓ RECOMMENDED' if is_recommended else ''}</h4>
            <div style="display: flex; flex-wrap: wrap; gap: 15px;">
                <div>
                    <strong>Distance:</strong> {row['distance_km']} km
                </div>
                <div>
                    <strong>Time:</strong> {row['duration_formatted']}
                </div>
                <div>
                    <strong>Traffic Signals:</strong> {row['traffic_signals']}
                </div>
                <div>
                    <strong>Toll Cost:</strong> ₹{row['toll_cost']}
                </div>
                <div>
                    <strong>Congestion:</strong> {row['congestion']}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Add a bar chart comparing key metrics
    st.markdown("### Route Comparison Chart")
    
    # Create tabs for different comparison metrics
    tab1, tab2, tab3, tab4 = st.tabs(["Distance", "Time", "Traffic Signals", "Toll Cost"])
    
    with tab1:
        fig_distance = px.bar(
            df,
            x="option",
            y="distance_km",
            color="option",
            title="Distance Comparison (km)",
            color_discrete_sequence=px.colors.qualitative.Pastel,
            text="distance_km"
        )
        fig_distance.update_layout(
            xaxis_title="Route Option",
            yaxis_title="Distance (km)",
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
        )
        fig_distance.update_traces(texttemplate='%{text} km', textposition='outside')
        
        st.plotly_chart(fig_distance, use_container_width=True)
    
    with tab2:
        fig_time = px.bar(
            df,
            x="option",
            y="duration_min",
            color="option",
            title="Travel Time Comparison (minutes)",
            color_discrete_sequence=px.colors.qualitative.Pastel,
            text="duration_formatted"
        )
        fig_time.update_layout(
            xaxis_title="Route Option",
            yaxis_title="Time (minutes)",
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
        )
        fig_time.update_traces(textposition='outside')
        
        st.plotly_chart(fig_time, use_container_width=True)
    
    with tab3:
        fig_signals = px.bar(
            df,
            x="option",
            y="traffic_signals",
            color="option",
            title="Traffic Signals Comparison",
            color_discrete_sequence=px.colors.qualitative.Pastel,
            text="traffic_signals"
        )
        fig_signals.update_layout(
            xaxis_title="Route Option",
            yaxis_title="Number of Traffic Signals",
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
        )
        fig_signals.update_traces(textposition='outside')
        
        st.plotly_chart(fig_signals, use_container_width=True)
    
    with tab4:
        fig_toll = px.bar(
            df,
            x="option",
            y="toll_cost",
            color="option",
            title="Toll Cost Comparison (₹)",
            color_discrete_sequence=px.colors.qualitative.Pastel,
            text="toll_cost"
        )
        fig_toll.update_layout(
            xaxis_title="Route Option",
            yaxis_title="Toll Cost (₹)",
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
        )
        fig_toll.update_traces(texttemplate='₹%{text}', textposition='outside')
        
        st.plotly_chart(fig_toll, use_container_width=True)
    
    # Add a helpful tip
    st.info(f"💡 **Tip:** The {optimization_criterion} is recommended based on your preferences, but you can select any other option that better suits your needs.")