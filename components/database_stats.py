import streamlit as st
import pandas as pd
import sqlite3
import os
import plotly.express as px
import plotly.graph_objects as go
from database import get_db_connection, DB_MODE

def display_database_statistics():
    """
    Display statistics and information about the database
    """
    st.subheader("Database Statistics")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get database type and table counts
        if DB_MODE == "postgres":
            db_type = "PostgreSQL (Cloud Mode)"
            # Count tables in PostgreSQL
            cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_schema = 'public'
            """)
            table_count = cursor.fetchone()[0]
        else:
            db_type = "SQLite (Local Mode)"
            # Count tables in SQLite
            cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table'")
            table_count = cursor.fetchone()[0]
        
        # Create a top-level metrics row
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Database Type", db_type)
        
        # Count routes
        cursor.execute("SELECT COUNT(*) FROM routes")
        route_count = cursor.fetchone()[0]
        
        with col2:
            st.metric("Saved Routes", route_count)
        
        # Count traffic signals
        cursor.execute("SELECT COUNT(*) FROM traffic_signals")
        signal_count = cursor.fetchone()[0]
        
        with col3:
            st.metric("Traffic Signals", signal_count)
        
        # Display route statistics
        with st.expander("Route Statistics"):
            if route_count > 0:
                # Get route length distribution
                cursor.execute("""
                SELECT 
                    CASE 
                        WHEN distance_km < 5 THEN 'Under 5 km'
                        WHEN distance_km < 10 THEN '5-10 km'
                        WHEN distance_km < 20 THEN '10-20 km'
                        WHEN distance_km < 50 THEN '20-50 km'
                        ELSE 'Over 50 km'
                    END as distance_range,
                    COUNT(*) as count
                FROM routes
                GROUP BY distance_range
                ORDER BY MIN(distance_km)
                """)
                
                distance_data = cursor.fetchall()
                if distance_data:
                    df_distance = pd.DataFrame(distance_data, columns=["Distance Range", "Count"])
                    
                    fig = px.bar(
                        df_distance, 
                        x="Distance Range", 
                        y="Count", 
                        title="Route Distance Distribution",
                        color="Count",
                        color_continuous_scale=px.colors.sequential.Blues
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Get optimization criteria distribution
                cursor.execute("""
                SELECT optimization_criterion, COUNT(*) as count
                FROM routes
                GROUP BY optimization_criterion
                ORDER BY count DESC
                """)
                
                criteria_data = cursor.fetchall()
                if criteria_data:
                    df_criteria = pd.DataFrame(criteria_data, columns=["Optimization Criterion", "Count"])
                    
                    fig = px.pie(
                        df_criteria, 
                        values="Count", 
                        names="Optimization Criterion", 
                        title="Route Optimization Methods Used",
                        color_discrete_sequence=px.colors.qualitative.Set3
                    )
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No route data available yet. Plan some routes to see statistics.")
        
        # Display traffic signal statistics
        with st.expander("Traffic Signal Statistics"):
            if signal_count > 0:
                # Get signal types distribution
                cursor.execute("""
                SELECT signal_type, COUNT(*) as count
                FROM traffic_signals
                GROUP BY signal_type
                ORDER BY count DESC
                """)
                
                signal_type_data = cursor.fetchall()
                if signal_type_data:
                    df_signals = pd.DataFrame(signal_type_data, columns=["Signal Type", "Count"])
                    
                    fig = px.bar(
                        df_signals, 
                        x="Signal Type", 
                        y="Count", 
                        title="Traffic Signal Types",
                        color="Count",
                        color_continuous_scale=px.colors.sequential.Reds
                    )
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No traffic signal data available yet.")
        
        # Display database management options
        with st.expander("Database Management"):
            st.write("Manage your database settings and data")
            
            if st.button("Clear Route History", type="secondary"):
                cursor.execute("DELETE FROM routes")
                conn.commit()
                st.success("Route history cleared successfully!")
                st.rerun()
            
            # Data export option
            if route_count > 0:
                if st.button("Export Routes as CSV"):
                    cursor.execute("""
                    SELECT pickup_location, dropoff_location, distance_km, 
                           duration_sec, optimization_criterion, created_at
                    FROM routes
                    ORDER BY created_at DESC
                    """)
                    
                    route_data = cursor.fetchall()
                    df_export = pd.DataFrame(route_data, columns=[
                        "Pickup Location", "Dropoff Location", "Distance (km)", 
                        "Duration (sec)", "Optimization Method", "Date Created"
                    ])
                    
                    # Convert to CSV
                    csv = df_export.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv,
                        file_name="route_history.csv",
                        mime="text/csv"
                    )
        
        conn.close()
        
    except Exception as e:
        st.error(f"Error retrieving database statistics: {str(e)}")

def display_user_preferences():
    """Display and manage user preferences stored in the database"""
    st.subheader("User Preferences")
    
    # Get user ID from session state
    user_id = st.session_state.get('user_id', '')
    
    if not user_id:
        st.warning("User ID not found. Please refresh the page.")
        return
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get all preferences for this user
        cursor.execute("""
        SELECT preference_key, preference_value, updated_at
        FROM user_preferences
        WHERE user_id = ?
        ORDER BY updated_at DESC
        """, (user_id,))
        
        preferences = cursor.fetchall()
        
        if preferences:
            # Create a DataFrame for display
            df_prefs = pd.DataFrame(preferences, columns=["Setting", "Value", "Last Updated"])
            st.dataframe(df_prefs, use_container_width=True, hide_index=True)
            
            # Option to clear preferences
            if st.button("Reset All Preferences"):
                cursor.execute("DELETE FROM user_preferences WHERE user_id = ?", (user_id,))
                conn.commit()
                st.success("Preferences reset successfully!")
                st.rerun()
        else:
            st.info("No saved preferences found. Your settings will appear here once saved.")
        
        conn.close()
        
    except Exception as e:
        st.error(f"Error retrieving user preferences: {str(e)}")