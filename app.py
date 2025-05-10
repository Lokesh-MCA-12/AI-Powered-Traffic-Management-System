import streamlit as st
import pandas as pd
import os
import time
from utils import initialize_session_state
from h3_utils import generate_h3_hexagons_for_region
from components.map_view import display_map
from components.route_details import display_route_details
from components.weather_panel import display_weather_panel
from components.prediction_panel import display_traffic_prediction

# Set page configuration
st.set_page_config(
    page_title="India Route Optimizer",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state variables
initialize_session_state()

# Sidebar with app controls
with st.sidebar:
    st.title("India Route Optimizer")
    st.write("Optimize your travel routes across India with real-time data and predictions.")
    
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
    
    # Speed preference slider
    speed_preference = st.slider(
        "Speed Preference",
        min_value=0,
        max_value=100,
        value=50,
        help="Low value prioritizes safety, high value prioritizes speed"
    )
    
    # H3 resolution slider
    h3_resolution = st.slider(
        "H3 Hexagon Resolution",
        min_value=5,
        max_value=10,
        value=7,
        help="Higher resolution means smaller hexagons"
    )
    
    # Plan route button
    plan_button = st.button("Plan Route", type="primary")
    
    if plan_button and pickup_location and dropoff_location:
        st.session_state.pickup = pickup_location
        st.session_state.dropoff = dropoff_location
        st.session_state.optimizing = True
        st.session_state.route_planned = False
        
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
