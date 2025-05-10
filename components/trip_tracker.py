
import streamlit as st
import time
from datetime import datetime

def display_trip_tracker():
    """Display real-time trip tracking with traffic signals and speed recommendations"""
    
    if 'trip_active' not in st.session_state:
        st.session_state.trip_active = False
        st.session_state.trip_start_time = None
    
    col1, col2 = st.columns(2)
    
    with col1:
        if not st.session_state.trip_active:
            if st.button("🚦 Start Trip", type="primary"):
                st.session_state.trip_active = True
                st.session_state.trip_start_time = datetime.now()
                st.rerun()
        else:
            if st.button("🛑 Stop Trip", type="secondary"):
                st.session_state.trip_active = False
                st.session_state.trip_start_time = None
                st.rerun()
    
    if st.session_state.trip_active:
        # Display active trip information
        elapsed_time = datetime.now() - st.session_state.trip_start_time
        elapsed_minutes = int(elapsed_time.total_seconds() / 60)
        
        st.markdown("### 🚗 Active Trip Status")
        
        # Show elapsed time
        st.metric("Trip Duration", f"{elapsed_minutes} minutes")
        
        # Get next traffic signal info (simulated)
        next_signal_distance = 0.5  # km
        signal_status = "🟢 Green"  # Simulated - would come from real-time data
        recommended_speed = 45  # km/h
        
        # Display real-time information
        st.markdown(f"""
        **Next Traffic Signal:** {next_signal_distance:.1f} km ahead
        
        **Signal Status:** {signal_status}
        
        **Recommended Speed:** {recommended_speed} km/h
        
        > Drive at {recommended_speed} km/h to catch the green wave 🌊
        """)
        
        # Display progress bar
        progress = st.progress(0)
        current_progress = (elapsed_minutes % 120) / 120  # Cycles every 2 hours
        progress.progress(current_progress)
        
        # Auto-refresh
        time.sleep(1)
        st.rerun()
