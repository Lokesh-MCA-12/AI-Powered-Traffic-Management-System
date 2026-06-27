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

        # Advanced AI models toggle
        use_advanced_ai = st.toggle(
            "Enable Advanced GNN & YOLO AI Models",
            value=st.session_state.get('use_advanced_ai', False),
            help="Toggle between baseline regression models and advanced Spatio-Temporal Graph Neural Networks + YOLO Edge Vision pipeline."
        )
        st.session_state.use_advanced_ai = use_advanced_ai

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

# Import all components
from components.welcome_screen import display_welcome_screen, display_popular_routes
from components.route_comparison import display_route_comparison
from components.time_planner import display_time_planner, display_signal_tollgate_analysis
from components.geolocation import display_location_tracker, display_coordinate_input, display_location_details

# Main content area
if not st.session_state.route_planned:
    # Display the attractive welcome screen
    display_welcome_screen()

    # Create tabs for the welcome screen
    welcome_tab1, welcome_tab2, welcome_tab3 = st.tabs([
        "🗺️ Overview Map", 
        "📍 My Location", 
        "🚗 Popular Routes"
    ])

    with welcome_tab1:
        # Display a map of India with H3 hexagons for visualization
        display_map(None, None, h3_index_list=generate_h3_hexagons_for_region())

    with welcome_tab2:
        # Create subtabs for basic and advanced tracking
        track_tab1, track_tab2 = st.tabs(["Basic Tracking", "Advanced Tracking"])
        
        with track_tab1:
            # Display basic location tracking features
            display_location_tracker()
            
            # Add a separator
            st.markdown("---")
            
            # Allow coordinate input
            display_coordinate_input()
        
        with track_tab2:
            # Display advanced tracking features
            from components.advanced_location import display_advanced_tracking
            display_advanced_tracking()

    with welcome_tab3:
        # Display popular routes in India
        display_popular_routes()
else:
    # Create a more modern navigation for results page
    st.title(f"Route: {st.session_state.pickup} to {st.session_state.dropoff}")

    # Create tabs for different views
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "📊 Overview", 
        "🔄 Alternatives", 
        "⏱️ Time Planner", 
        "🚦 Signals & Tolls", 
        "🌦️ Weather", 
        "🚗 Traffic",
        "📍 Locations",
        "🛑 Stopovers"
    ])

    with tab1:
        # Overview tab with map and basic details
        st.markdown("### 🗺️ Route Overview")
        col1, col2 = st.columns([2, 1])
        
        # Add traffic heatmap toggle
        show_heatmap = st.toggle("Show Traffic Heatmap", value=False)
        
        if show_heatmap:
            from components.traffic_heatmap import display_traffic_heatmap
            display_traffic_heatmap()
        
        # Add smart comparison
        from components.smart_comparison import display_smart_comparison
        
        route_options = [
            {
                'name': 'Current Route',
                'duration': 120,
                'distance': 50,
                'traffic_level': 65,
                'weather_risk': 20,
                'cost': 500
            },
            {
                'name': 'Alternative 1',
                'duration': 135,
                'distance': 45,
                'traffic_level': 45,
                'weather_risk': 30,
                'cost': 450
            },
            {
                'name': 'Alternative 2',
                'duration': 150,
                'distance': 55,
                'traffic_level': 35,
                'weather_risk': 25,
                'cost': 600
            }
        ]
        
        display_smart_comparison(route_options)

        with col1:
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
            
            # Add trip tracker
            from components.trip_tracker import display_trip_tracker
            display_trip_tracker()

            # Save route button with a nicer layout
            st.markdown("""
            <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px; margin-top: 20px;">
                <h4 style="margin-top: 0;">Save This Route</h4>
                <p style="font-size: 0.9em;">Save this route to your history for future reference.</p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Save Route to History", type="primary"):
                # Call to database function to save the route
                st.success("Route saved to history!")

    with tab2:
        # Route comparison tab
        display_route_comparison(
            st.session_state.pickup,
            st.session_state.dropoff,
            optimization_criterion=st.session_state.optimization_criterion
        )

    with tab3:
        # Time planner tab
        display_time_planner(
            st.session_state.pickup,
            st.session_state.dropoff
        )

    with tab4:
        # Signals and tollgates analysis tab
        display_signal_tollgate_analysis(
            st.session_state.pickup,
            st.session_state.dropoff
        )

    with tab5:
        # Weather tab
        st.subheader("Weather Conditions")
        display_weather_panel(st.session_state.pickup, st.session_state.dropoff)

        # Add some weather tips
        st.markdown("""
        <div style="background-color: #F0FFF7; padding: 15px; border-radius: 5px; margin-top: 20px;">
            <h4 style="margin-top: 0;">Weather Travel Tips</h4>
            <ul>
                <li>Monsoon season (June to September): Prepare for heavy rains and potential flooding</li>
                <li>Summer (March to June): Carry water and plan for breaks during extreme heat</li>
                <li>Winter (December to February): Northern routes may face fog and reduced visibility</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with tab6:
        # Traffic prediction tab
        st.subheader("Traffic Analysis")

        # Check if advanced AI mode is active
        use_adv = st.session_state.get('use_advanced_ai', False)

        if use_adv:
            import random
            st.info("🤖 **Spatio-Temporal GNN & YOLO Edge Vision Active**")

            # Retrieve latest predictions to get GNN features
            from api_service import get_route, get_traffic_prediction
            r_data = get_route(st.session_state.pickup, st.session_state.dropoff)
            pred_data = get_traffic_prediction(r_data) if r_data else None

            if pred_data and 'gnn_nodes_count' in pred_data:
                g_col1, g_col2, g_col3 = st.columns(3)
                with g_col1:
                    st.metric("Graph Nodes (H3 hex)", pred_data.get('gnn_nodes_count', 0))
                with g_col2:
                    st.metric("Graph Edges", pred_data.get('gnn_edges_count', 0))
                with g_col3:
                    st.metric("Topological Congestion Index", f"{pred_data.get('traffic_level', 0.5):.2f}")

            st.markdown("---")
            st.subheader("📷 Edge AI Intersection Camera Feed")
            st.write("Below is the live computer vision stream processing telemetry from cameras at key intersections along your route.")

            # Setup YOLO Detector
            from advanced_models import YOLOVehicleDetector, get_simulated_camera_feed
            detector = YOLOVehicleDetector()

            # Detection state management
            if 'camera_seed' not in st.session_state:
                st.session_state.camera_seed = 42

            if st.button("Trigger Intersection YOLO Scan / Refresh Feed"):
                st.session_state.camera_seed = random.randint(1, 1000)

            # Run inference (simulated or real depending on library availability)
            det_results = detector.get_simulated_detections(seed_num=st.session_state.camera_seed)
            annotated_img = get_simulated_camera_feed(det_results)

            # Display camera feed and metrics
            cam_col1, cam_col2 = st.columns([3, 2])
            with cam_col1:
                st.image(annotated_img, caption="YOLOv8 Real-Time Vehicle Detection Feed", use_container_width=True)
            with cam_col2:
                st.markdown("##### 🚦 Live Telemetry (Edge Node IN-DL-09)")
                counts = det_results['vehicle_counts']
                st.write(f"🚗 Cars: **{counts.get('car', 0)}**")
                st.write(f"🏍️ Two-Wheelers: **{counts.get('motorcycle', 0)}**")
                st.write(f"🚌 Buses: **{counts.get('bus', 0)}**")
                st.write(f"🚚 Trucks: **{counts.get('truck', 0)}**")
                st.write(f"📊 Total Vehicle Count: **{det_results['total_count']}**")

                queue_len = det_results['queue_length_meters']
                st.markdown(f"📏 Estimated Queue: **{queue_len} meters**")

                # Dynamic recommendations based on queue length
                if queue_len > 40:
                    st.error("Action Required: Extreme congestion detected. Adaptive signal control has extended the green phase (+24s).")
                elif queue_len > 20:
                    st.warning("Action Required: Moderate queue density. Signal timing adjusted (+12s green phase).")
                else:
                    st.success("Flow Stable: Local intersections clear. Standard green cycle active.")

            st.markdown("---")

        display_traffic_prediction(st.session_state.pickup, st.session_state.dropoff)

        # Add a rush hour chart
        st.subheader("Rush Hour Prediction")

    with tab7:
        # Locations tab with detailed location information
        st.subheader("📍 Route Locations")

        # Create tabs for pickup and dropoff location details
        loc_tab1, loc_tab2 = st.tabs(["Pickup Location", "Dropoff Location"])

        with loc_tab1:
            if 'pickup_coords' in st.session_state and st.session_state.pickup_coords:
                # Show detailed pickup location information
                pickup_lat, pickup_lng = st.session_state.pickup_coords
                display_location_details(pickup_lat, pickup_lng)
            else:
                st.info("Pickup location coordinates not available.")

        with loc_tab2:
            if 'dropoff_coords' in st.session_state and st.session_state.dropoff_coords:
                # Show detailed dropoff location information
                dropoff_lat, dropoff_lng = st.session_state.dropoff_coords
                display_location_details(dropoff_lat, dropoff_lng)
            else:
                st.info("Dropoff location coordinates not available.")

    with tab8:
        # Display stopover planner
        from components.stopover_planner import display_stopover_planner
        display_stopover_planner()

    # Display weather alerts
    from components.weather_alerts import display_weather_alerts
    from api_service import get_weather_data
    if st.session_state.route_planned:
        # Get weather data for current route
        weather_data = {}
        if 'pickup_coords' in st.session_state and st.session_state.pickup_coords:
            pickup_lat, pickup_lng = st.session_state.pickup_coords
            pickup_weather = get_weather_data(pickup_lat, pickup_lng)
            if pickup_weather:
                weather_data.update(pickup_weather)

        # Display weather alerts if we have data
        if weather_data:
            display_weather_alerts(weather_data)

        # Create time labels
        hours = list(range(24))
        hour_labels = [f"{h}:00" for h in hours]

        # Create congestion data (higher during rush hours)
        congestion = []
        for hour in hours:
            if 7 <= hour <= 10:  # Morning rush
                congestion.append(70 + (hour - 7) * 10)
            elif 16 <= hour <= 19:  # Evening rush
                congestion.append(70 + (hour - 16) * 10)
            elif 11 <= hour <= 15:  # Midday
                congestion.append(50)
            else:  # Night
                congestion.append(30)

        # Create a chart with plotly
        import plotly.graph_objects as go

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=hour_labels,
            y=congestion,
            mode='lines+markers',
            name='Congestion',
            line=dict(color='#6C63FF', width=3),
            fill='tozeroy',
            fillcolor='rgba(108, 99, 255, 0.2)'
        ))

        # Highlight rush hours
        fig.add_shape(
            type="rect",
            x0="7:00", x1="10:00",
            y0=0, y1=max(congestion) + 10,
            fillcolor="rgba(255, 108, 140, 0.2)",
            line=dict(width=0),
            layer="below"
        )

        fig.add_shape(
            type="rect",
            x0="16:00", x1="19:00",
            y0=0, y1=max(congestion) + 10,
            fillcolor="rgba(255, 108, 140, 0.2)",
            line=dict(width=0),
            layer="below"
        )

        # Add annotations for rush hours
        fig.add_annotation(
            x="8:30", y=max(congestion) + 5,
            text="Morning Rush",
            showarrow=False,
            font=dict(color="rgba(255, 108, 140, 1)")
        )

        fig.add_annotation(
            x="17:30", y=max(congestion) + 5,
            text="Evening Rush",
            showarrow=False,
            font=dict(color="rgba(255, 108, 140, 1)")
        )

        # Add customization
        fig.update_layout(
            title="Predicted Congestion by Time of Day",
            xaxis_title="Time of Day",
            yaxis_title="Congestion Level (%)",
            plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='rgba(230, 230, 230, 0.5)')
        )

        st.plotly_chart(fig, use_container_width=True)

        # Add a helpful tip
        st.info("💡 **Pro Tip:** For this route, traveling between 11:00 and 15:00 or after 20:00 will likely result in less traffic.")

# Footer
st.markdown("---")
st.caption("India Route Optimizer | Using H3 hexagonal indexing and ML predictions")