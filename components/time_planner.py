import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random

def display_time_planner(pickup_location, dropoff_location, route_data=None):
    """
    Display a time planner with recommended departure times and ETA
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        route_data (dict): Route data including distance and duration
    """
    st.subheader("🕒 Smart Travel Time Planner")
    
    # Show quick time slots
    st.write("Recommended Time Slots:")
    quick_slots = st.columns(4)
    with quick_slots[0]:
        if st.button("🌅 Early Morning (4-7 AM)"):
            st.session_state.selected_time_slot = "early_morning"
    with quick_slots[1]:
        if st.button("🌞 Mid Morning (9-11 AM)"):
            st.session_state.selected_time_slot = "mid_morning"
    with quick_slots[2]:
        if st.button("🌆 Early Evening (4-6 PM)"):
            st.session_state.selected_time_slot = "early_evening"
    with quick_slots[3]:
        if st.button("🌙 Night (10 PM-12 AM)"):
            st.session_state.selected_time_slot = "night"
    
    # Create a default route data if none provided (for demo)
    if not route_data:
        distance_km = random.uniform(150, 350)
        base_duration_min = distance_km * 1.1  # approx 55 km/h average speed
        route_data = {
            "distance_km": distance_km,
            "duration_min": base_duration_min
        }
    
    # Current date and time
    now = datetime.now()
    today_date = now.strftime("%Y-%m-%d")
    
    # Create a columnar layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Date selection
        travel_date = st.date_input(
            "Travel Date",
            value=now.date(),
            min_value=now.date(),
            max_value=now.date() + timedelta(days=30)
        )
        
        # Format the date for display
        formatted_date = travel_date.strftime("%A, %B %d, %Y")
        
    with col2:
        # Time selection
        travel_time = st.time_input(
            "Departure Time",
            value=now.replace(microsecond=0, second=0, minute=0) + timedelta(hours=1)
        )
    
    # Calculate the base travel duration in hours and minutes
    base_duration_hr = int(route_data["duration_min"] // 60)
    base_duration_min = int(route_data["duration_min"] % 60)
    
    # Format the base duration for display
    if base_duration_hr > 0:
        base_duration_str = f"{base_duration_hr}h {base_duration_min}m"
    else:
        base_duration_str = f"{base_duration_min}m"
    
    # Calculate the estimated number of traffic signals based on distance and region
    estimated_signals = int(route_data["distance_km"] / 5)  # Approx 1 signal every 5 km on average
    
    # Calculate estimated tollgates based on distance and road type
    if route_data["distance_km"] > 100:
        estimated_tollgates = int(route_data["distance_km"] / 80)  # Approx 1 tollgate every 80 km on highways
    else:
        estimated_tollgates = 0
    
    # Estimate toll costs
    if estimated_tollgates > 0:
        avg_toll_rate = 45  # Average toll rate in INR per tollgate
        total_toll_cost = estimated_tollgates * avg_toll_rate
    else:
        total_toll_cost = 0
    
    # Display the basic trip information
    st.markdown(f"""
    <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <h4 style="margin-top: 0;">Trip Details</h4>
        <div style="display: flex; flex-wrap: wrap; gap: 20px;">
            <div>
                <strong>Date:</strong> {formatted_date}
            </div>
            <div>
                <strong>Distance:</strong> {route_data["distance_km"]:.1f} km
            </div>
            <div>
                <strong>Base Time:</strong> {base_duration_str}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Create time-of-day traffic multipliers (multiplier for travel time based on time of day)
    hourly_multipliers = {}
    for hour in range(24):
        if 0 <= hour < 5:  # Night (very light traffic)
            hourly_multipliers[hour] = 0.8
        elif 5 <= hour < 7:  # Early morning (light traffic)
            hourly_multipliers[hour] = 0.9
        elif 7 <= hour < 10:  # Morning rush (heavy traffic)
            hourly_multipliers[hour] = 1.5
        elif 10 <= hour < 16:  # Midday (moderate traffic)
            hourly_multipliers[hour] = 1.1
        elif 16 <= hour < 20:  # Evening rush (heavy traffic)
            hourly_multipliers[hour] = 1.6
        elif 20 <= hour < 22:  # Evening (moderate traffic)
            hourly_multipliers[hour] = 1.2
        else:  # Late night (light traffic)
            hourly_multipliers[hour] = 0.9
    
    # Calculate the estimated travel time based on selected departure time
    departure_hour = travel_time.hour
    multiplier = hourly_multipliers[departure_hour]
    
    # Adjust travel time based on the day of week
    day_of_week = travel_date.weekday()
    if day_of_week == 5:  # Saturday
        day_multiplier = 0.9  # Generally less traffic on Saturdays
    elif day_of_week == 6:  # Sunday
        day_multiplier = 0.8  # Even less traffic on Sundays
    else:
        day_multiplier = 1.0  # Regular weekday traffic
    
    # Calculate the adjusted travel time
    adjusted_duration_min = route_data["duration_min"] * multiplier * day_multiplier
    adjusted_duration_hr = int(adjusted_duration_min // 60)
    adjusted_duration_min_remainder = int(adjusted_duration_min % 60)
    
    # Format the adjusted duration for display
    if adjusted_duration_hr > 0:
        adjusted_duration_str = f"{adjusted_duration_hr}h {adjusted_duration_min_remainder}m"
    else:
        adjusted_duration_str = f"{adjusted_duration_min_remainder}m"
    
    # Calculate ETA
    departure_datetime = datetime.combine(travel_date, travel_time)
    eta_datetime = departure_datetime + timedelta(minutes=adjusted_duration_min)
    eta_str = eta_datetime.strftime("%I:%M %p on %A, %B %d")
    
    # Display departure and ETA information in an attractive box
    st.markdown(f"""
    <div style="background-color: #E0EAFF; padding: 15px; border-radius: 5px; margin: 15px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h5 style="margin: 0;">Departure</h5>
                <p style="font-size: 1.5em; margin: 0;">{travel_time.strftime("%I:%M %p")}</p>
            </div>
            <div style="text-align: center;">
                <p style="margin: 0;">→</p>
                <p style="margin: 0; color: #666;">{adjusted_duration_str}</p>
            </div>
            <div style="text-align: right;">
                <h5 style="margin: 0;">ETA</h5>
                <p style="font-size: 1.5em; margin: 0;">{eta_datetime.strftime("%I:%M %p")}</p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Traffic signals and tollgates information
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
        <div style="background-color: #FFE8E0; padding: 15px; border-radius: 5px; height: 100%;">
            <div style="display: flex; align-items: center; margin-bottom: 10px;">
                <div style="background-color: #FF6347; width: 20px; height: 20px; border-radius: 50%; margin-right: 10px;"></div>
                <h5 style="margin: 0;">Traffic Signals</h5>
            </div>
            <p style="font-size: 2em; margin: 0;">{estimated_signals}</p>
            <p style="color: #666; margin: 0;">Estimated signals on route</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style="background-color: #E0FFE8; padding: 15px; border-radius: 5px; height: 100%;">
            <div style="display: flex; align-items: center; margin-bottom: 10px;">
                <div style="background-color: #4CAF50; width: 20px; height: 20px; border-radius: 50%; margin-right: 10px;"></div>
                <h5 style="margin: 0;">Tollgates</h5>
            </div>
            <p style="font-size: 2em; margin: 0;">{estimated_tollgates}</p>
            <p style="color: #666; margin: 0;">Estimated cost: ₹{total_toll_cost}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Display optimal departure time recommendations
    st.subheader("Recommended Departure Times")
    
    # Calculate the relative traffic levels for each hour of the day
    hours = list(range(24))
    traffic_levels = [hourly_multipliers[hour] for hour in hours]
    
    # Find the best departure times (lowest traffic multipliers)
    sorted_hours = sorted(hours, key=lambda h: hourly_multipliers[h])
    optimal_hours = sorted_hours[:4]  # Top 4 optimal hours
    
    # Create a bar chart of traffic levels by hour
    hour_labels = [f"{h:02d}:00" for h in hours]
    
    # Create color scheme - red for busy times, green for optimal times
    colors = ['lightgreen' if hour in optimal_hours else '#FF9999' for hour in hours]
    
    fig = px.bar(
        x=hour_labels,
        y=traffic_levels,
        title="Traffic Levels Throughout the Day",
        labels={"x": "Time of Day", "y": "Traffic Level"},
        color_discrete_sequence=['#6C63FF']
    )
    
    # Customize the figure
    fig.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(
            tickmode='array',
            tickvals=hour_labels[::2],  # Show every other hour for readability
            ticktext=hour_labels[::2],
            showgrid=False
        ),
        yaxis=dict(
            title="Traffic Multiplier",
            showgrid=True,
            gridcolor='rgba(230, 230, 230, 0.5)'
        )
    )
    
    # Color bars based on traffic level
    fig.update_traces(
        marker_color=['rgba(108, 99, 255, 0.3)' if hour in optimal_hours else 'rgba(255, 99, 132, 0.3)' for hour in hours],
        marker_line_color=['#6C63FF' if hour in optimal_hours else '#FF6384' for hour in hours],
        marker_line_width=1.5
    )
    
    # Add annotations for optimal departure times
    for hour in optimal_hours:
        fig.add_annotation(
            x=hour_labels[hour],
            y=hourly_multipliers[hour] + 0.05,
            text="Optimal",
            showarrow=False,
            font=dict(color="#4CAF50", size=10),
            bgcolor="rgba(255, 255, 255, 0.7)",
            bordercolor="#4CAF50",
            borderwidth=1,
            borderpad=3,
            opacity=0.8
        )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Display optimal departure time suggestions
    st.markdown("### Best Times to Travel")
    
    for hour in optimal_hours:
        # Calculate the ETA if departing at this optimal hour
        optimal_departure = datetime.combine(travel_date, datetime.min.time().replace(hour=hour))
        optimal_duration = route_data["duration_min"] * hourly_multipliers[hour] * day_multiplier
        optimal_eta = optimal_departure + timedelta(minutes=optimal_duration)
        
        # Format the strings
        departure_str = optimal_departure.strftime("%I:%M %p")
        eta_str = optimal_eta.strftime("%I:%M %p")
        duration_hr = int(optimal_duration // 60)
        duration_min = int(optimal_duration % 60)
        
        if duration_hr > 0:
            duration_str = f"{duration_hr}h {duration_min}m"
        else:
            duration_str = f"{duration_min}m"
        
        st.markdown(f"""
        <div style="background-color: #F0FFF7; padding: 10px; border-radius: 5px; margin-bottom: 10px; border-left: 4px solid #4CAF50;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <strong style="font-size: 1.1em;">{departure_str}</strong> → {eta_str}
                </div>
                <div>
                    <span style="color: #666;">Est. travel time: {duration_str}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Display travel tips based on the route
    st.subheader("Travel Tips")
    
    tips = []
    
    # Add tips based on various conditions
    if estimated_signals > 10:
        tips.append("This route has many traffic signals. Consider using signal-free corridors where available.")
    
    if estimated_tollgates > 0:
        tips.append(f"Prepare {total_toll_cost} rupees for tolls or use a FASTag for faster passage.")
    
    # Add time-based tips
    if 7 <= departure_hour <= 10 or 16 <= departure_hour <= 19:
        tips.append("You're traveling during peak hours. Consider adjusting your schedule to avoid traffic.")
    
    if route_data["distance_km"] > 200:
        tips.append("For long journeys, plan for a 15-minute break every 2 hours to stay alert.")
    
    # Add weather-based tip
    tips.append("Check the weather tab for conditions that might affect your journey.")
    
    # Display the tips
    for tip in tips:
        st.markdown(f"""
        <div style="display: flex; align-items: start; margin-bottom: 10px;">
            <div style="color: #6C63FF; margin-right: 10px;">💡</div>
            <div>{tip}</div>
        </div>
        """, unsafe_allow_html=True)


def display_signal_tollgate_analysis(pickup_location, dropoff_location, route_data=None):
    """
    Display detailed analysis of traffic signals and tollgates
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        route_data (dict): Route data including distance and duration
    """
    st.subheader("Traffic Signals & Tollgates Analysis")
    
    # Create default route data if none provided (for demo)
    if not route_data:
        distance_km = random.uniform(150, 350)
        base_duration_min = distance_km * 1.1
        route_data = {
            "distance_km": distance_km,
            "duration_min": base_duration_min
        }
    
    # Estimate the total number of signals based on the route distance
    base_signals = int(route_data["distance_km"] / 5)  # Approx 1 signal every 5 km on average
    
    # Create a breakdown of signal types
    signal_types = {
        "Traffic Lights": int(base_signals * 0.65),
        "Pedestrian Crossings": int(base_signals * 0.15),
        "Railway Crossings": min(2, int(route_data["distance_km"] / 100)),
        "Stop Signs": int(base_signals * 0.2)
    }
    
    # Calculate estimated waiting time at signals
    avg_wait_time_sec = 30  # Average wait time in seconds per signal
    total_signal_wait_time_min = sum(signal_types.values()) * avg_wait_time_sec / 60
    
    # Estimate toll gates and breakdown by type
    total_tollgates = max(0, int(route_data["distance_km"] / 80))
    
    tollgate_types = {}
    if total_tollgates > 0:
        tollgate_types = {
            "National Highway": min(total_tollgates, max(1, int(total_tollgates * 0.7))),
            "State Highway": max(0, int(total_tollgates * 0.2)),
            "Bridge/Tunnel": max(0, int(total_tollgates * 0.1))
        }
    
    # Estimate toll costs by type
    toll_rates = {
        "National Highway": 55,
        "State Highway": 35,
        "Bridge/Tunnel": 75
    }
    
    total_toll_cost = sum(count * toll_rates[gate_type] for gate_type, count in tollgate_types.items())
    
    # Create columnar layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Create a Plotly pie chart for signal types
        signal_df = pd.DataFrame({
            "Type": list(signal_types.keys()),
            "Count": list(signal_types.values())
        })
        
        fig_signals = px.pie(
            signal_df, 
            values="Count", 
            names="Type", 
            title=f"Traffic Signal Types ({sum(signal_types.values())} total)",
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        
        fig_signals.update_layout(
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        
        st.plotly_chart(fig_signals, use_container_width=True)
        
        # Display traffic signal impact analysis
        st.markdown(f"""
        <div style="background-color: #FFE8E0; padding: 15px; border-radius: 5px;">
            <h5 style="margin-top: 0;">Signal Impact Analysis</h5>
            <div style="margin-bottom: 10px;">
                <strong>Total Waiting Time:</strong> {int(total_signal_wait_time_min)} minutes
            </div>
            <div style="margin-bottom: 10px;">
                <strong>Time Impact:</strong> {int(total_signal_wait_time_min / route_data["duration_min"] * 100)}% of total journey time
            </div>
            <div>
                <strong>Signal Density:</strong> {(sum(signal_types.values()) / route_data["distance_km"]):.1f} signals per km
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        if total_tollgates > 0:
            # Create a Plotly bar chart for tollgate types
            tollgate_df = pd.DataFrame({
                "Type": list(tollgate_types.keys()),
                "Count": list(tollgate_types.values()),
                "Cost": [count * toll_rates[gate_type] for gate_type, count in tollgate_types.items()]
            })
            
            fig_tollgates = px.bar(
                tollgate_df, 
                x="Type", 
                y="Count", 
                title=f"Tollgate Distribution ({sum(tollgate_types.values())} total)",
                color="Cost",
                color_continuous_scale=px.colors.sequential.Greens,
                text="Count"
            )
            
            fig_tollgates.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(230, 230, 230, 0.5)')
            )
            
            fig_tollgates.update_traces(textposition='outside')
            
            st.plotly_chart(fig_tollgates, use_container_width=True)
            
            # Display tollgate impact analysis
            st.markdown(f"""
            <div style="background-color: #E0FFE8; padding: 15px; border-radius: 5px;">
                <h5 style="margin-top: 0;">Tollgate Impact Analysis</h5>
                <div style="margin-bottom: 10px;">
                    <strong>Total Toll Cost:</strong> ₹{total_toll_cost}
                </div>
                <div style="margin-bottom: 10px;">
                    <strong>Cost per KM:</strong> ₹{(total_toll_cost / route_data["distance_km"]):.2f} per km
                </div>
                <div>
                    <strong>Estimated Transaction Time:</strong> {total_tollgates * 2} minutes
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("No tollgates detected on this route.")
            
            # Show a map placeholder for toll-free routes
            st.markdown(f"""
            <div style="background-color: #E0FFE8; padding: 15px; border-radius: 5px; height: 200px; display: flex; justify-content: center; align-items: center;">
                <div style="text-align: center;">
                    <span style="font-size: 48px;">🌿</span>
                    <h4 style="margin: 10px 0 0 0;">Toll-Free Route</h4>
                    <p>This route does not have any tollgates, saving you money.</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    # Display recommendations for avoiding signals and reducing toll costs
    st.subheader("Tips & Recommendations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px;">
            <h5>Avoiding Traffic Signals</h5>
            <ul style="margin-bottom: 0; padding-left: 20px;">
                <li>Travel during off-peak hours (10 PM - 6 AM)</li>
                <li>Use ring roads or bypasses around cities</li>
                <li>Consider alternative local routes through less congested areas</li>
                <li>Use navigation apps with "fewer traffic lights" options</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px;">
            <h5>Reducing Toll Costs</h5>
            <ul style="margin-bottom: 0; padding-left: 20px;">
                <li>Use a FASTag for automatic payments and discounts</li>
                <li>Consider monthly pass options for frequent travel</li>
                <li>Explore toll-free state highways as alternatives</li>
                <li>Carpool to share toll expenses with others</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    # Display a map of key traffic signals and tollgates (placeholder)
    st.subheader("Major Signal Points & Tollgates")
    
    # Generate a few sample key points along the route
    total_distance = route_data["distance_km"]
    key_points = []
    
    # Add starting point
    key_points.append({
        "distance_km": 0,
        "type": "Start",
        "description": f"Starting point: {pickup_location}"
    })
    
    # Add traffic signals at various points
    signal_points = [
        total_distance * 0.15,
        total_distance * 0.3,
        total_distance * 0.5,
        total_distance * 0.7,
        total_distance * 0.85
    ]
    
    for i, distance in enumerate(signal_points):
        key_points.append({
            "distance_km": distance,
            "type": "Signal",
            "description": f"Major intersection #{i+1}" if i % 2 == 0 else f"Pedestrian crossing #{i+1}"
        })
    
    # Add tollgates if any
    if total_tollgates > 0:
        tollgate_points = [
            total_distance * 0.2,
            total_distance * 0.6
        ][:total_tollgates]
        
        for i, distance in enumerate(tollgate_points):
            key_points.append({
                "distance_km": distance,
                "type": "Tollgate",
                "description": f"{'National Highway' if i == 0 else 'State Highway'} Toll Plaza"
            })
    
    # Add ending point
    key_points.append({
        "distance_km": total_distance,
        "type": "End",
        "description": f"Destination: {dropoff_location}"
    })
    
    # Sort key points by distance
    key_points.sort(key=lambda x: x["distance_km"])
    
    # Create a visual timeline
    st.markdown("""
    <style>
    .timeline {
        position: relative;
        max-width: 100%;
        margin: 0 auto;
    }
    .timeline::after {
        content: '';
        position: absolute;
        width: 6px;
        background-color: #6C63FF;
        top: 0;
        bottom: 0;
        left: 50%;
        margin-left: -3px;
        border-radius: 3px;
    }
    .container {
        padding: 10px 40px;
        position: relative;
        width: 50%;
    }
    .container::after {
        content: '';
        position: absolute;
        width: 25px;
        height: 25px;
        right: -13px;
        background-color: white;
        border: 4px solid #6C63FF;
        top: 15px;
        border-radius: 50%;
        z-index: 1;
    }
    .left {
        left: 0;
    }
    .right {
        left: 50%;
    }
    .left::after {
        right: -13px;
    }
    .right::after {
        left: -13px;
    }
    .content {
        padding: 10px 15px;
        background-color: white;
        position: relative;
        border-radius: 6px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.24);
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="timeline">', unsafe_allow_html=True)
    
    for i, point in enumerate(key_points):
        position_class = "left" if i % 2 == 0 else "right"
        
        # Choose icon and color based on point type
        if point["type"] == "Start":
            icon = "🚗"
            color = "#4CAF50"
        elif point["type"] == "End":
            icon = "🏁"
            color = "#F44336"
        elif point["type"] == "Signal":
            icon = "🚦"
            color = "#FF9800"
        elif point["type"] == "Tollgate":
            icon = "💵"
            color = "#2196F3"
        else:
            icon = "📍"
            color = "#9C27B0"
        
        st.markdown(f"""
        <div class="container {position_class}">
            <div class="content" style="border-left: 4px solid {color}">
                <div style="display: flex; align-items: center;">
                    <span style="font-size: 1.5em; margin-right: 10px;">{icon}</span>
                    <div>
                        <h4 style="margin: 0; color: {color};">{point["type"]}</h4>
                        <p style="margin: 0;">{point["description"]}</p>
                        <p style="margin: 0; color: #666; font-size: 0.9em;">{point["distance_km"]:.1f} km</p>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)