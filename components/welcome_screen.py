import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import time
from datetime import datetime, timedelta

def display_welcome_screen():
    """Display an attractive welcome screen with animations and information"""
    
    # Stylish title with emoji
    st.markdown("""
    <h1 style='text-align: center; color: #6C63FF;'>
        🚗 India Route Optimizer 🛣️
    </h1>
    <p style='text-align: center; font-size: 1.2em; color: #666;'>
        Intelligent route planning with spatial analytics and ML predictions
    </p>
    """, unsafe_allow_html=True)
    
    # Create three columns for key features
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div style='background-color: #F0F7FF; padding: 20px; border-radius: 10px; height: 200px;'>
            <h3 style='color: #6C63FF; text-align: center;'>🌦️ Weather-Aware</h3>
            <p style='text-align: center;'>Automatically adjusts routes based on current and forecasted weather conditions</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='background-color: #FFF0F7; padding: 20px; border-radius: 10px; height: 200px;'>
            <h3 style='color: #FF6C8C; text-align: center;'>🚥 Traffic Signal Analysis</h3>
            <p style='text-align: center;'>Optimizes routes to minimize traffic signals and congestion points</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='background-color: #F0FFF7; padding: 20px; border-radius: 10px; height: 200px;'>
            <h3 style='color: #63FF8C; text-align: center;'>🧠 ML Predictions</h3>
            <p style='text-align: center;'>Uses machine learning to predict traffic patterns and travel times</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Add a "Getting Started" section
    st.markdown("""
    <h2 style='margin-top: 40px; color: #555;'>Getting Started</h2>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    1. Enter your **pickup** and **dropoff** locations in the sidebar
    2. Select your preferred **optimization criteria**
    3. Choose any areas or features to **avoid**
    4. Click the **Plan Route** button to generate your optimized route
    5. View detailed analytics and save your preferred routes
    """)
    
    # Create animated traffic visualization
    st.subheader("Live Traffic Simulation")
    
    # Create simulated traffic data
    now = datetime.now()
    hours = [(now - timedelta(hours=i)).strftime("%H:%M") for i in range(24, 0, -1)]
    
    # Simulate different traffic patterns
    morning_peak = [40, 65, 85, 95, 90, 75, 60, 55, 50, 45, 40, 35]
    evening_peak = [30, 35, 40, 45, 55, 70, 90, 95, 80, 65, 50, 40]
    
    # Combine the patterns for a full day
    traffic_values = morning_peak + evening_peak
    
    # Create DataFrame
    df = pd.DataFrame({
        'Time': hours,
        'Congestion Level': traffic_values
    })
    
    # Create an animated line chart
    fig = px.line(
        df, 
        x='Time', 
        y='Congestion Level',
        title='Traffic Congestion Patterns',
        labels={'Congestion Level': 'Congestion (%)'},
        color_discrete_sequence=['#6C63FF'],
    )
    
    # Customize the chart
    fig.update_layout(
        title_font=dict(size=20),
        title_x=0.5,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor='rgba(230, 230, 230, 0.5)'),
        plot_bgcolor='rgba(0,0,0,0)',
        height=400,
        margin=dict(l=0, r=0, t=50, b=0),
    )
    
    # Add a marker for current time
    current_hour = now.hour
    current_position = 24 - current_hour if current_hour < 12 else 36 - current_hour
    if 0 <= current_position < len(traffic_values):
        current_congestion = traffic_values[current_position]
        
        fig.add_trace(go.Scatter(
            x=[hours[current_position]],
            y=[current_congestion],
            mode='markers',
            marker=dict(size=12, color='#FF6C8C'),
            name='Current Traffic'
        ))
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add a call to action
    st.markdown("""
    <div style='background-color: #F5F7FF; padding: 20px; border-radius: 10px; margin-top: 20px; text-align: center;'>
        <h3 style='color: #6C63FF;'>Ready to optimize your route?</h3>
        <p>Enter your locations in the sidebar and click "Plan Route" to get started!</p>
    </div>
    """, unsafe_allow_html=True)

def display_popular_routes():
    """Display popular routes in India with traffic insights"""
    
    st.subheader("Popular Routes in India")
    
    # Sample popular routes data
    popular_routes = [
        {"from": "Delhi", "to": "Jaipur", "distance": 281, "avg_time": 5.2, "congestion": 65},
        {"from": "Mumbai", "to": "Pune", "distance": 148, "avg_time": 3.5, "congestion": 70},
        {"from": "Bangalore", "to": "Chennai", "distance": 346, "avg_time": 6.8, "congestion": 55},
        {"from": "Kolkata", "to": "Siliguri", "distance": 595, "avg_time": 11.5, "congestion": 40},
        {"from": "Hyderabad", "to": "Vijayawada", "distance": 275, "avg_time": 5.5, "congestion": 50},
    ]
    
    # Create a DataFrame
    df = pd.DataFrame(popular_routes)
    
    # Create a 2-column layout
    col1, col2 = st.columns([3, 2])
    
    with col1:
        # Create a bar chart of distances
        fig_distance = px.bar(
            df,
            x=[f"{r['from']} to {r['to']}" for r in popular_routes],
            y="distance",
            title="Route Distances (km)",
            color="congestion",
            color_continuous_scale=px.colors.sequential.Reds,
            text="distance"
        )
        
        fig_distance.update_layout(
            xaxis_title="Route",
            yaxis_title="Distance (km)",
            plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='rgba(230, 230, 230, 0.5)'),
        )
        
        fig_distance.update_traces(
            texttemplate='%{text} km',
            textposition='outside'
        )
        
        st.plotly_chart(fig_distance, use_container_width=True)
    
    with col2:
        # Create a pie chart of average travel times
        fig_time = px.pie(
            df,
            values="avg_time",
            names=[f"{r['from']} to {r['to']}" for r in popular_routes],
            title="Average Travel Time (hours)",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        
        fig_time.update_layout(
            legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5),
        )
        
        st.plotly_chart(fig_time, use_container_width=True)
    
    # Tips for these routes
    st.info("💡 **Pro Tip:** The Mumbai to Pune route has the highest congestion level. Consider traveling during early morning or late evening for a smoother journey.")