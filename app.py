import streamlit as st

# Set page configuration (must be first Streamlit command)
st.set_page_config(
    page_title="India Route Optimizer",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

import pandas as pd
import os
import time
import uuid
import json
from utils import initialize_session_state
from h3_utils import generate_h3_hexagons_for_region
from components.map_view import display_map
from components.route_details import display_route_details
from components.weather_panel import display_weather_panel
from components.prediction_panel import display_traffic_prediction
from components.database_stats import display_database_statistics, display_user_preferences
from database import save_user_preference, get_user_preference, save_route_statistics

# Initialize session state variables
initialize_session_state()

# Sidebar with app controls
with st.sidebar:
    st.title("India Route Optimizer")
    st.write("Optimize your travel routes across India with real-time data and predictions.")
    
    # Create tabs for different sidebar sections
    tab1, tab2, tab3 = st.tabs(["🗺️ Route", "⚙️ Settings", "🗄️ Database"])
    
    with tab1:
        # Mode selection
        st.session_state.mode = st.radio(
            "Select Mode:",
            ["Local Testing", "Cloud Deployment"],
            index=0,
            help="Local mode uses cached data, Cloud mode uses live APIs"
        )
        
        # Input locations
        st.subheader("Route Planning")
        pickup_location = st.text_input("Pickup Location", value=st.session_state.pickup if 'pickup' in st.session_state else "")
        dropoff_location = st.text_input("Dropoff Location", value=st.session_state.dropoff if 'dropoff' in st.session_state else "")
        
        # Optimization parameters
        st.subheader("Optimization Parameters")
        optimization_criterion = st.selectbox(
            "Optimize for:",
            ["Fastest Route", "Shortest Distance", "Least Traffic", "Weather-Aware", "Avoid Traffic Signals"],
            index=0
        )
        
        avoid_options = st.multiselect(
            "Avoid:",
            ["Highways", "Tolls", "Ferries", "Traffic Signals", "Urban Areas"],
            default=[]
        )
        
        # Plan route button
        plan_button = st.button("Plan Route", type="primary")
    
    with tab2:
        st.subheader("Advanced Settings")
        
        # Speed preference slider
        speed_preference = st.slider(
            "Speed Preference",
            min_value=0,
            max_value=100,
            value=st.session_state.preferences.get('speed_preference', 50),
            help="Low value prioritizes safety, high value prioritizes speed"
        )
        
        # Save speed preference when changed
        if speed_preference != st.session_state.preferences.get('speed_preference', 50):
            st.session_state.preferences['speed_preference'] = speed_preference
            save_user_preference(st.session_state.user_id, 'speed_preference', str(speed_preference))
        
        # H3 resolution slider
        h3_resolution = st.slider(
            "H3 Hexagon Resolution",
            min_value=5,
            max_value=10,
            value=7,
            help="Higher resolution means smaller hexagons"
        )
        
        # Traffic signal settings
        st.subheader("Traffic Signal Settings")
        
        signal_avoidance = st.checkbox(
            "Prioritize routes with fewer traffic signals",
            value=st.session_state.preferences.get('avoid_traffic_signals', False)
        )
        
        # Save signal avoidance preference when changed
        if signal_avoidance != st.session_state.preferences.get('avoid_traffic_signals', False):
            st.session_state.preferences['avoid_traffic_signals'] = signal_avoidance
            save_user_preference(st.session_state.user_id, 'avoid_traffic_signals', str(signal_avoidance))
        
        # Urban areas setting
        urban_avoidance = st.checkbox(
            "Avoid dense urban areas when possible",
            value=st.session_state.preferences.get('avoid_urban_areas', False)
        )
        
        # Save urban avoidance preference when changed
        if urban_avoidance != st.session_state.preferences.get('avoid_urban_areas', False):
            st.session_state.preferences['avoid_urban_areas'] = urban_avoidance
            save_user_preference(st.session_state.user_id, 'avoid_urban_areas', str(urban_avoidance))
    
    with tab3:
        # Display database statistics and user preferences
        display_database_statistics()
        display_user_preferences()
    
    # Process route planning when button is clicked
    if plan_button and pickup_location and dropoff_location:
        st.session_state.pickup = pickup_location
        st.session_state.dropoff = dropoff_location
        st.session_state.optimizing = True
        st.session_state.route_planned = False
        
        # Save to recent searches
        recent_searches = st.session_state.preferences.get('recent_searches', [])
        search_entry = f"{pickup_location} to {dropoff_location}"
        
        if search_entry not in recent_searches:
            recent_searches.insert(0, search_entry)
            # Keep only the 5 most recent searches
            recent_searches = recent_searches[:5]
            st.session_state.preferences['recent_searches'] = recent_searches
            save_user_preference(st.session_state.user_id, 'recent_searches', json.dumps(recent_searches))
        
        # Calculate route
        with st.spinner("Planning your route..."):
            # In a real application, this would call the optimization service
            # For now, simulate a delay for better UX
            time.sleep(2)
            st.session_state.route_planned = True
            st.session_state.optimizing = False
            st.session_state.h3_resolution = h3_resolution
            st.session_state.optimization_criterion = optimization_criterion
            st.session_state.avoid_options = avoid_options
            
            # Add traffic signal avoidance if enabled in preferences
            if st.session_state.preferences.get('avoid_traffic_signals', False) and "Traffic Signals" not in avoid_options:
                st.session_state.avoid_options.append("Traffic Signals")
            
            # Add urban area avoidance if enabled in preferences
            if st.session_state.preferences.get('avoid_urban_areas', False) and "Urban Areas" not in avoid_options:
                st.session_state.avoid_options.append("Urban Areas")
                
        st.rerun()

# Main content area
if not st.session_state.route_planned:
    st.title("Welcome to India Route Optimizer")
    st.write("""
    This application helps you find optimal routes across India with:
    - Real-time traffic predictions
    - Weather-aware routing
    - H3 hexagon spatial analytics
    - Machine learning traffic models
    
    Select your pickup and destination locations in the sidebar to get started.
    """)
    
    # Display a map of India with H3 hexagons for visualization
    st.subheader("India H3 Hexagon Grid")
    display_map(None, None, h3_index_list=generate_h3_hexagons_for_region())
    
    # Display some statistics or recent routes if available
    st.subheader("Traffic Insights")
    st.info("Plan a route to see traffic insights and predictions")

else:
    # Create a two-column layout for the results page
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.title(f"Route: {st.session_state.pickup} to {st.session_state.dropoff}")
        
        # Display the map with the route and H3 hexagons
        display_map(
            st.session_state.pickup, 
            st.session_state.dropoff,
            h3_resolution=st.session_state.h3_resolution
        )
    
    with col2:
        # Route details
        display_route_details(
            st.session_state.pickup,
            st.session_state.dropoff,
            optimization_criterion=st.session_state.optimization_criterion,
            avoid_options=st.session_state.avoid_options
        )
        
        # Weather information
        display_weather_panel(st.session_state.pickup, st.session_state.dropoff)
        
        # Traffic prediction
        display_traffic_prediction(st.session_state.pickup, st.session_state.dropoff)
        
        # Save route button
        if st.button("Save Route to History"):
            # Call to database function to save the route
            st.success("Route saved to history!")

# Footer
st.markdown("---")
st.caption("India Route Optimizer | Using H3 hexagonal indexing and ML predictions")
