import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from api_service import get_route, get_traffic_prediction
from utils import geocode_location, get_route_between_points, format_time, format_distance

def display_traffic_prediction(pickup_location, dropoff_location):
    """
    Display traffic prediction information for the route
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
    """
    st.subheader("Traffic Prediction")
    
    # Get the route data
    route_data = get_route(pickup_location, dropoff_location)
    
    if not route_data:
        st.error("Could not retrieve route data for prediction.")
        return
    
    # Get traffic prediction
    prediction = get_traffic_prediction(route_data)
    
    if not prediction:
        st.error("Could not generate traffic prediction.")
        return
    
    # Display current traffic level
    traffic_level = prediction.get('traffic_level', 0.5)
    traffic_percentage = int(traffic_level * 100)
    
    # Create a color representation based on traffic level
    if traffic_level < 0.3:
        color = "green"
        traffic_text = "Low Traffic"
    elif traffic_level < 0.6:
        color = "orange"
        traffic_text = "Moderate Traffic"
    elif traffic_level < 0.8:
        color = "red"
        traffic_text = "Heavy Traffic"
    else:
        color = "darkred"
        traffic_text = "Severe Congestion"
    
    # Display traffic level gauge
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = traffic_percentage,
        title = {'text': "Current Traffic Level"},
        gauge = {
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
            'bar': {'color': color},
            'bgcolor': "white",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, 30], 'color': 'green'},
                {'range': [30, 60], 'color': 'orange'},
                {'range': [60, 80], 'color': 'red'},
                {'range': [80, 100], 'color': 'darkred'}
            ],
        }
    ))
    
    fig.update_layout(
        height=200,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.write(f"**Traffic Conditions:** {traffic_text}")
    
    # Show estimated travel time
    travel_time_min = prediction.get('travel_time_min', route_data['duration_sec'] / 60)
    
    # Calculate travel time with and without traffic
    no_traffic_time = route_data['distance_km'] / 60 * 60  # Assuming 60 km/h average speed without traffic
    
    st.write(f"**Estimated Travel Time:** {format_time(travel_time_min * 60)}")
    
    # Show traffic delay if significant
    if travel_time_min > no_traffic_time * 1.1:  # More than 10% delay
        delay = travel_time_min - no_traffic_time
        st.write(f"**Traffic Delay:** + {format_time(delay * 60)}")
    
    # Show congestion description
    st.write(f"**Prediction:** {prediction.get('congestion_description', 'No prediction available')}")
    
    # Display hourly prediction chart
    with st.expander("Hourly Traffic Forecast"):
        # Generate synthetic hourly predictions
        current_hour = datetime.now().hour
        hours = list(range(current_hour, current_hour + 12))
        hours = [h % 24 for h in hours]  # Wrap around to 0-23
        
        # Traffic patterns: morning peak (7-10), evening peak (16-19)
        traffic_levels = []
        
        for h in hours:
            # Base level from current prediction
            base = traffic_level
            
            # Adjust for time of day
            if 7 <= h <= 10:  # Morning peak
                adjustment = 0.2
            elif 16 <= h <= 19:  # Evening peak
                adjustment = 0.3
            elif 22 <= h or h <= 5:  # Night
                adjustment = -0.2
            else:
                adjustment = 0
            
            # Add some randomness
            noise = np.random.normal(0, 0.05)
            
            # Calculate final level with limits
            level = np.clip(base + adjustment + noise, 0, 1)
            traffic_levels.append(level)
        
        # Create hour labels for x-axis
        hour_labels = [f"{h}:00" for h in hours]
        
        # Create the chart
        traffic_df = pd.DataFrame({
            'Hour': hour_labels,
            'Traffic Level': traffic_levels,
            'Hour_num': hours  # For proper ordering
        })
        
        # Sort by hour number
        traffic_df = traffic_df.sort_values('Hour_num')
        
        fig = px.line(
            traffic_df, 
            x='Hour', 
            y='Traffic Level',
            markers=True,
            color_discrete_sequence=['blue'],
            height=300
        )
        
        # Add a reference line for current traffic level
        fig.add_hline(
            y=traffic_level,
            line_dash="dash",
            line_color="red",
            annotation_text="Current Level",
            annotation_position="bottom right"
        )
        
        # Update layout
        fig.update_layout(
            xaxis_title="Time",
            yaxis_title="Traffic Level",
            yaxis=dict(range=[0, 1]),
            margin=dict(l=20, r=20, t=30, b=20),
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Show best time to travel
        min_index = traffic_df['Traffic Level'].idxmin()
        best_time = traffic_df.loc[min_index, 'Hour']
        
        st.info(f"👉 Best time to travel in the next 12 hours: **{best_time}**")
    
    # Display contributing factors
    with st.expander("Prediction Factors"):
        # Get features used in prediction
        features = prediction.get('features_used', {})
        
        if features:
            # Show the factors that contributed to the prediction
            st.write("**Factors used in this prediction:**")
            
            # Create styled factor display
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("🕒 **Time of day:** ", end="")
                hour = features.get('hour_of_day', datetime.now().hour)
                if 7 <= hour <= 10:
                    st.write("Morning rush hour (high impact)")
                elif 16 <= hour <= 19:
                    st.write("Evening rush hour (high impact)")
                elif 22 <= hour or hour <= 5:
                    st.write("Overnight (low traffic)")
                else:
                    st.write("Normal daytime hours")
                
                st.write("📅 **Day of week:** ", end="")
                day = features.get('day_of_week', datetime.now().weekday())
                weekend = features.get('is_weekend', day >= 5)
                if weekend:
                    st.write("Weekend (lower traffic)")
                else:
                    st.write("Weekday (regular traffic)")
                
                st.write("🌧️ **Precipitation:** ", end="")
                precip = features.get('precipitation_mm', 0)
                if precip > 5:
                    st.write(f"{precip:.1f} mm (high impact)")
                elif precip > 0:
                    st.write(f"{precip:.1f} mm (moderate impact)")
                else:
                    st.write("None")
            
            with col2:
                st.write("🛣️ **Route distance:** ", end="")
                distance = features.get('distance_km', 10)
                st.write(f"{distance:.1f} km")
                
                st.write("🚦 **Intersections:** ", end="")
                intersections = features.get('num_intersections', 0)
                st.write(f"{intersections} crossings")
                
                st.write("🏙️ **Area density:** ", end="")
                density = features.get('region_density', 0.5)
                if density > 0.7:
                    st.write("Urban (high density)")
                elif density > 0.3:
                    st.write("Suburban (medium density)")
                else:
                    st.write("Rural (low density)")
