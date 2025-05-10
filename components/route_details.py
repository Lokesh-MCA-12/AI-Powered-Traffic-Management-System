import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from utils import geocode_location, get_route_between_points, format_time, format_distance
from api_service import get_route
from database import get_route_history, save_route_to_db

def display_route_details(pickup_location, dropoff_location, optimization_criterion="Fastest Route", avoid_options=None):
    """
    Display details about the calculated route
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        optimization_criterion (str): Optimization criterion
        avoid_options (list): Options to avoid
    """
    # Get the route data
    route_data = get_route(pickup_location, dropoff_location, optimization_criterion, avoid_options)
    
    if not route_data:
        st.error("Could not retrieve route details. Please try again.")
        return
    
    # Display route summary
    st.subheader("Route Summary")
    
    # Create two columns for distance and duration
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric(
            label="Total Distance", 
            value=format_distance(route_data["distance_km"] * 1000)
        )
    
    with col2:
        st.metric(
            label="Estimated Time", 
            value=format_time(route_data["duration_sec"])
        )
    
    # Display optimization method
    st.write(f"**Optimization Method:** {optimization_criterion}")
    
    if avoid_options and len(avoid_options) > 0:
        st.write(f"**Avoiding:** {', '.join(avoid_options)}")
    
    # Show departure and arrival times
    st.subheader("Travel Times")
    
    departure_time = datetime.now()
    arrival_time = departure_time + timedelta(seconds=route_data["duration_sec"])
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Departure:**")
        st.write(departure_time.strftime("%I:%M %p"))
        st.write(departure_time.strftime("%d %b %Y"))
    
    with col2:
        st.write("**Arrival:**")
        st.write(arrival_time.strftime("%I:%M %p"))
        st.write(arrival_time.strftime("%d %b %Y"))
    
    # Display route steps summary
    if "steps" in route_data and route_data["steps"]:
        st.subheader("Route Steps")
        
        # Create a DataFrame for the steps
        steps_data = []
        
        for i, step in enumerate(route_data["steps"], 1):
            # Extract relevant information
            name = step.get("name", f"Step {i}")
            distance = format_distance(step.get("distance", 0))
            duration = format_time(step.get("duration", 0))
            road_type = step.get("type", "road")
            
            steps_data.append({
                "Step": i,
                "Road": name,
                "Type": road_type,
                "Distance": distance,
                "Time": duration
            })
        
        # Convert to DataFrame
        steps_df = pd.DataFrame(steps_data)
        
        # Display the steps table
        st.dataframe(steps_df, use_container_width=True, hide_index=True)
        
        # Option to show detailed steps
        with st.expander("Show More Details"):
            # Display a more detailed version of the steps
            for i, step in enumerate(route_data["steps"], 1):
                name = step.get("name", f"Step {i}")
                distance = format_distance(step.get("distance", 0))
                duration = format_time(step.get("duration", 0))
                road_type = step.get("type", "road")
                
                st.write(f"**{i}. {name}** ({road_type})")
                st.write(f"Distance: {distance} | Time: {duration}")
                
                # Add speed recommendation for this segment if available
                if "speed_recommendations" in route_data:
                    for rec in route_data["speed_recommendations"]:
                        if rec["segment"] == name or (name == f"Step {i}" and rec["segment"] == f"Step {i}"):
                            st.write(f"💨 Recommended speed: **{rec['recommended_speed_kmh']} km/h** ({rec['reason']})")
                            break
                
                st.divider()
    
    # Show traffic signal information
    if "traffic_signals" in route_data:
        st.subheader("Traffic Signal Analysis")
        signals = route_data["traffic_signals"]
        
        # Create columns for signal metrics
        sig_col1, sig_col2 = st.columns(2)
        
        with sig_col1:
            st.metric("Total Traffic Signals", signals["count"])
        
        with sig_col2:
            density = signals["density_per_km"]
            st.metric("Signals per km", f"{density:.1f}")
        
        # Signal density indicator
        if density > 0.5:
            st.warning("⚠️ High density of traffic signals - expect frequent stops")
        elif density > 0.2:
            st.info("ℹ️ Moderate traffic signal frequency")
        else:
            st.success("✓ Low traffic signal density - good for smooth driving")
    
    # Show speed recommendations
    if "speed_recommendations" in route_data and route_data["speed_recommendations"]:
        st.subheader("Speed Recommendations")
        
        speed_data = []
        for rec in route_data["speed_recommendations"]:
            speed_data.append({
                "Segment": rec["segment"],
                "Distance": f"{rec['distance_km']:.1f} km",
                "Max Speed": f"{rec['max_speed_kmh']} km/h",
                "Recommended": f"{rec['recommended_speed_kmh']} km/h",
                "Reason": rec["reason"]
            })
        
        # Convert to DataFrame for display
        speed_df = pd.DataFrame(speed_data)
        st.dataframe(speed_df, use_container_width=True, hide_index=True)

    # Display route history
    with st.expander("Recent Route History"):
        route_history = get_route_history(limit=5)
        
        if not route_history.empty:
            # Format the DataFrame for display
            display_df = route_history[['pickup_location', 'dropoff_location', 'distance_km', 'created_at']]
            display_df.columns = ['From', 'To', 'Distance (km)', 'Date']
            
            # Format distance to 1 decimal place
            display_df['Distance (km)'] = display_df['Distance (km)'].round(1)
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            st.info("No route history available yet.")
