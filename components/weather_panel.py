import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from api_service import get_weather_data
from utils import geocode_location
import plotly.express as px
import plotly.graph_objects as go

def display_weather_panel(pickup_location, dropoff_location):
    """
    Display weather information for the route
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
    """
    st.subheader("Weather Conditions")
    
    # Get coordinates for pickup and dropoff
    pickup_coords = geocode_location(pickup_location)
    dropoff_coords = geocode_location(dropoff_location)
    
    if not pickup_coords or not dropoff_coords:
        st.error("Could not retrieve location coordinates for weather data.")
        return
    
    # Get weather data for pickup location
    pickup_weather = get_weather_data(pickup_coords[0], pickup_coords[1])
    
    # Get weather data for dropoff location
    dropoff_weather = get_weather_data(dropoff_coords[0], dropoff_coords[1])
    
    if not pickup_weather or not dropoff_weather:
        st.warning("Weather data unavailable. Using default conditions.")
        pickup_weather = {
            "temperature": 25,
            "conditions": "Clear sky",
            "precipitation_mm": 0,
            "wind_speed": 5
        }
        dropoff_weather = {
            "temperature": 25,
            "conditions": "Clear sky",
            "precipitation_mm": 0,
            "wind_speed": 5
        }
    
    # Create two columns for pickup and dropoff weather
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Origin**")
        st.write(f"🌡️ {pickup_weather.get('temperature', 'N/A')}°C")
        st.write(f"☁️ {pickup_weather.get('conditions', 'N/A')}")
        
        # Show precipitation if any
        precip = pickup_weather.get('precipitation_mm', 0)
        if precip > 0:
            st.write(f"🌧️ {precip:.1f} mm")
            
            # Show when precipitation is expected if available
            if pickup_weather.get('next_precipitation_time'):
                st.write(f"⏱️ Expected at {pickup_weather['next_precipitation_time']}")
    
    with col2:
        st.write("**Destination**")
        st.write(f"🌡️ {dropoff_weather.get('temperature', 'N/A')}°C")
        st.write(f"☁️ {dropoff_weather.get('conditions', 'N/A')}")
        
        # Show precipitation if any
        precip = dropoff_weather.get('precipitation_mm', 0)
        if precip > 0:
            st.write(f"🌧️ {precip:.1f} mm")
            
            # Show when precipitation is expected if available
            if dropoff_weather.get('next_precipitation_time'):
                st.write(f"⏱️ Expected at {dropoff_weather['next_precipitation_time']}")
    
    # Show weather impact on travel
    weather_impact = "Low"
    impact_color = "green"
    
    # Check for conditions that might impact travel
    pickup_precip = pickup_weather.get('precipitation_mm', 0)
    dropoff_precip = dropoff_weather.get('precipitation_mm', 0)
    pickup_wind = pickup_weather.get('wind_speed', 0)
    dropoff_wind = dropoff_weather.get('wind_speed', 0)
    
    # Determine weather impact
    if (pickup_precip > 5 or dropoff_precip > 5 or 
        pickup_wind > 30 or dropoff_wind > 30 or
        "storm" in pickup_weather.get('conditions', '').lower() or 
        "storm" in dropoff_weather.get('conditions', '').lower()):up_precip > 5 or dropoff_precip > 5 or 
        pickup_wind > 30 or dropoff_wind > 30 or
        "storm" in pickup_weather.get('conditions', '').lower() or 
        "storm" in dropoff_weather.get('conditions', '').lower()):
        weather_impact = "High"
        impact_color = "red"
    elif (pickup_precip > 1 or dropoff_precip > 1 or 
          pickup_wind > 15 or dropoff_wind > 15 or
          "rain" in pickup_weather.get('conditions', '').lower() or 
          "rain" in dropoff_weather.get('conditions', '').lower()):
        weather_impact = "Medium"
        impact_color = "orange"
    
    # Display weather impact
    st.write(f"**Weather Impact on Travel:** <span style='color:{impact_color};'>{weather_impact}</span>", unsafe_allow_html=True)
    
    # Add weather comparison chart with Plotly
    with st.expander("Weather Comparison"):
        # Create data for the chart
        weather_data = {
            'Location': ['Origin', 'Destination'],
            'Temperature (°C)': [pickup_weather.get('temperature', 0), dropoff_weather.get('temperature', 0)],
            'Precipitation (mm)': [pickup_weather.get('precipitation_mm', 0), dropoff_weather.get('precipitation_mm', 0)],
            'Wind Speed (km/h)': [pickup_weather.get('wind_speed', 0), dropoff_weather.get('wind_speed', 0)]
        }
        
        # Create a DataFrame
        df = pd.DataFrame(weather_data)
        
        # Create tabs for different visualizations
        tab1, tab2, tab3 = st.tabs(["Temperature", "Precipitation", "Wind"])
        
        with tab1:
            fig = px.bar(
                df, 
                x='Location', 
                y='Temperature (°C)',
                color='Temperature (°C)',
                color_continuous_scale=px.colors.sequential.Reds,
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with tab2:
            fig = px.bar(
                df, 
                x='Location', 
                y='Precipitation (mm)',
                color='Precipitation (mm)',
                color_continuous_scale=px.colors.sequential.Blues,
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            fig = px.bar(
                df, 
                x='Location', 
                y='Wind Speed (km/h)',
                color='Wind Speed (km/h)',
                color_continuous_scale=px.colors.sequential.Greens,
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)
