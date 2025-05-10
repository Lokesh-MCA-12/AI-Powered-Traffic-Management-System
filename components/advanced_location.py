
import streamlit as st
import folium
from streamlit_folium import folium_static
import time
from datetime import datetime
import json
from geopy.distance import geodesic

def calculate_trip_stats(location_history):
    """Calculate trip statistics from location history"""
    if not location_history:
        return {"distance": 0, "avg_speed": 0, "duration": 0}
    
    total_distance = 0
    for i in range(len(location_history) - 1):
        point1 = (location_history[i]["latitude"], location_history[i]["longitude"])
        point2 = (location_history[i + 1]["latitude"], location_history[i + 1]["longitude"])
        total_distance += geodesic(point1, point2).kilometers
    
    duration = (location_history[-1]["timestamp"] - location_history[0]["timestamp"]).total_seconds() / 3600
    avg_speed = total_distance / duration if duration > 0 else 0
    
    return {
        "distance": round(total_distance, 2),
        "avg_speed": round(avg_speed, 2),
        "duration": round(duration, 2)
    }

def display_advanced_tracking():
    """Display advanced location tracking with real-time updates and sharing"""
    st.subheader("📍 Advanced Location Tracking")
    
    # Initialize location history in session state
    if "location_history" not in st.session_state:
        st.session_state.location_history = []
    
    # Location tracking controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        tracking_active = st.toggle("Enable Live Tracking", value=False)
    
    with col2:
        update_interval = st.slider("Update Interval (sec)", 5, 60, 10)
    
    with col3:
        if st.button("Clear History"):
            st.session_state.location_history = []
            st.rerun()
    
    # Create map for tracking
    if st.session_state.location_history:
        latest = st.session_state.location_history[-1]
        m = folium.Map(location=[latest["latitude"], latest["longitude"]], zoom_start=15)
    else:
        m = folium.Map(location=[20.5937, 78.9629], zoom_start=5)  # Center of India
    
    # Plot location history
    if st.session_state.location_history:
        # Plot path
        coordinates = [[loc["latitude"], loc["longitude"]] for loc in st.session_state.location_history]
        folium.PolyLine(coordinates, color="#6C63FF", weight=3, opacity=0.8).add_to(m)
        
        # Plot markers
        for i, loc in enumerate(st.session_state.location_history):
            color = "red" if i == len(st.session_state.location_history) - 1 else "blue"
            folium.CircleMarker(
                location=[loc["latitude"], loc["longitude"]],
                radius=6,
                color=color,
                fill=True,
                popup=f"Time: {datetime.fromtimestamp(loc['timestamp']).strftime('%H:%M:%S')}"
            ).add_to(m)
    
    # Display the map
    folium_static(m, width=800)
    
    # Display trip statistics
    if st.session_state.location_history:
        stats = calculate_trip_stats(st.session_state.location_history)
        
        st.markdown("### 📊 Trip Statistics")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Distance", f"{stats['distance']} km")
        
        with col2:
            st.metric("Average Speed", f"{stats['avg_speed']} km/h")
        
        with col3:
            st.metric("Duration", f"{stats['duration']} hours")
    
    # Location sharing
    st.markdown("### 🔗 Share Location")
    if st.session_state.location_history:
        latest = st.session_state.location_history[-1]
        share_url = f"https://www.google.com/maps?q={latest['latitude']},{latest['longitude']}"
        st.code(share_url, language="text")
        
        if st.button("Copy Link"):
            st.toast("Link copied to clipboard!")
    
    # Auto-update when tracking is active
    if tracking_active:
        time.sleep(update_interval)
        st.rerun()
