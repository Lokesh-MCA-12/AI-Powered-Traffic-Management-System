
import streamlit as st
from utils import geocode_location
import folium
from streamlit_folium import folium_static

def display_stopover_planner():
    """Display interface for planning routes with stopovers"""
    st.subheader("🛑 Smart Stopover Planner")
    
    # Initialize state
    if 'stopovers' not in st.session_state:
        st.session_state.stopovers = []
    
    # Quick filters
    st.write("Quick Add Stops:")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("⛽ Gas Stations"):
            st.session_state.stopover_filter = "gas"
    with col2:
        if st.button("🍽️ Restaurants"):
            st.session_state.stopover_filter = "food"
    with col3:
        if st.button("🏨 Hotels"):
            st.session_state.stopover_filter = "lodging"
    
    # Add stopover form
    with st.form("add_stopover"):
        stopover = st.text_input("Add a stopover location")
        duration = st.number_input("Duration of stop (minutes)", min_value=5, value=30)
        
        if st.form_submit_button("Add Stopover"):
            coords = geocode_location(stopover)
            if coords:
                st.session_state.stopovers.append({
                    'location': stopover,
                    'coords': coords,
                    'duration': duration
                })
                st.success(f"Added stopover at {stopover}")
            else:
                st.error("Could not find location")
    
    # Display stopovers
    if st.session_state.stopovers:
        st.write("Planned Stopovers:")
        for i, stop in enumerate(st.session_state.stopovers):
            col1, col2, col3 = st.columns([3,1,1])
            with col1:
                st.write(f"📍 {stop['location']}")
            with col2:
                st.write(f"⏱️ {stop['duration']} min")
            with col3:
                if st.button("Remove", key=f"remove_{i}"):
                    st.session_state.stopovers.pop(i)
                    st.rerun()
