
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

def display_weather_alerts(weather_data):
    """Display weather alerts and warnings"""
    if not weather_data:
        return
        
    # Check for severe weather conditions
    precipitation = weather_data.get('precipitation_mm', 0)
    temperature = weather_data.get('temperature', 25)
    wind_speed = weather_data.get('wind_speed', 0)
    
    alerts = []
    
    if precipitation > 10:
        alerts.append({
            'level': 'danger',
            'icon': '🌧️',
            'message': f'Heavy rainfall ({precipitation:.1f}mm) expected along route'
        })
    elif precipitation > 5:
        alerts.append({
            'level': 'warning',
            'icon': '🌦️',
            'message': f'Moderate rainfall ({precipitation:.1f}mm) expected'
        })
        
    if temperature > 40:
        alerts.append({
            'level': 'danger',
            'icon': '🌡️',
            'message': 'Extreme heat conditions'
        })
        
    if wind_speed > 30:
        alerts.append({
            'level': 'danger',
            'icon': '💨',
            'message': f'Strong winds ({wind_speed} km/h) expected'
        })
    
    if alerts:
        st.subheader("⚠️ Weather Alerts")
        for alert in alerts:
            if alert['level'] == 'danger':
                bg_color = '#FFE0E0'
                border_color = '#FF6C6C'
            else:
                bg_color = '#FFF3E0'
                border_color = '#FFB74D'
                
            st.markdown(f"""
            <div style="background-color: {bg_color}; border-left: 4px solid {border_color}; padding: 15px; border-radius: 5px; margin-bottom: 10px;">
                <div style="display: flex; align-items: center;">
                    <span style="font-size: 1.5em; margin-right: 10px;">{alert['icon']}</span>
                    <span>{alert['message']}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
