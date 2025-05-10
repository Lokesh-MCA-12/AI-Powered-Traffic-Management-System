import sqlite3
import pandas as pd
import json
import os
from datetime import datetime
import streamlit as st

# Database file path
DB_FILE = "india_routes.db"

def init_db():
    """Initialize the SQLite database with required tables"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Create routes table to store route history
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS routes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pickup_location TEXT NOT NULL,
        dropoff_location TEXT NOT NULL,
        pickup_lat REAL NOT NULL,
        pickup_lng REAL NOT NULL, 
        dropoff_lat REAL NOT NULL,
        dropoff_lng REAL NOT NULL,
        distance_km REAL NOT NULL,
        duration_sec REAL NOT NULL,
        route_geometry TEXT NOT NULL,
        optimization_criterion TEXT,
        avoid_options TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create traffic data table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS traffic_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        h3_index TEXT NOT NULL,
        traffic_value REAL NOT NULL,  
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(h3_index, timestamp)
    )
    ''')
    
    # Create weather data table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS weather_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        location TEXT NOT NULL,
        lat REAL NOT NULL,
        lng REAL NOT NULL,
        temperature REAL,
        conditions TEXT,
        precipitation_mm REAL,
        wind_speed REAL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(lat, lng, timestamp)
    )
    ''')
    
    conn.commit()
    conn.close()

def save_route_to_db(route_data):
    """
    Save route data to the database
    
    Args:
        route_data (dict): Dictionary containing route information
        
    Returns:
        int: ID of the inserted route or None if failed
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Serialize route geometry and avoid options to JSON strings
        route_geometry_json = json.dumps(route_data["route_geometry"])
        avoid_options_json = json.dumps(route_data.get("avoid_options", []))
        
        cursor.execute('''
        INSERT INTO routes 
        (pickup_location, dropoff_location, pickup_lat, pickup_lng, 
         dropoff_lat, dropoff_lng, distance_km, duration_sec, 
         route_geometry, optimization_criterion, avoid_options)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            route_data["pickup_location"],
            route_data["dropoff_location"],
            route_data["pickup_lat"],
            route_data["pickup_lng"],
            route_data["dropoff_lat"],
            route_data["dropoff_lng"],
            route_data["distance_km"],
            route_data["duration_sec"],
            route_geometry_json,
            route_data.get("optimization_criterion", "Fastest Route"),
            avoid_options_json
        ))
        
        route_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return route_id
    except Exception as e:
        st.error(f"Database error: {str(e)}")
        return None

def get_route_history(limit=10):
    """
    Get recent route history from the database
    
    Args:
        limit (int): Maximum number of routes to return
        
    Returns:
        pd.DataFrame: DataFrame containing route history
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        
        query = f'''
        SELECT id, pickup_location, dropoff_location, 
               distance_km, duration_sec, created_at
        FROM routes
        ORDER BY created_at DESC
        LIMIT {limit}
        '''
        
        routes_df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Format created_at column
        if not routes_df.empty:
            routes_df['created_at'] = pd.to_datetime(routes_df['created_at'])
            routes_df['created_at'] = routes_df['created_at'].dt.strftime('%Y-%m-%d %H:%M')
        
        return routes_df
    except Exception as e:
        st.error(f"Error retrieving route history: {str(e)}")
        return pd.DataFrame()

def save_traffic_data(traffic_data):
    """
    Save traffic data to the database
    
    Args:
        traffic_data (dict): Dictionary mapping H3 indices to traffic values
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Current timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Prepare data for batch insert
        data_to_insert = [(h3_index, traffic_value, timestamp) 
                          for h3_index, traffic_value in traffic_data.items()]
        
        cursor.executemany('''
        INSERT OR REPLACE INTO traffic_data 
        (h3_index, traffic_value, timestamp)
        VALUES (?, ?, ?)
        ''', data_to_insert)
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        st.error(f"Error saving traffic data: {str(e)}")
        return False

def get_traffic_data_for_region(h3_indices):
    """
    Get traffic data for a list of H3 indices
    
    Args:
        h3_indices (list): List of H3 indices
        
    Returns:
        dict: Dictionary mapping H3 indices to traffic values
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Convert list to tuple for SQL IN clause
        h3_indices_str = ','.join(['?' for _ in h3_indices])
        
        query = f'''
        SELECT h3_index, traffic_value
        FROM traffic_data
        WHERE h3_index IN ({h3_indices_str})
        GROUP BY h3_index
        HAVING timestamp = MAX(timestamp)
        '''
        
        cursor.execute(query, h3_indices)
        results = cursor.fetchall()
        
        conn.close()
        
        # Convert results to dictionary
        traffic_data = {h3_index: traffic_value for h3_index, traffic_value in results}
        
        return traffic_data
    except Exception as e:
        st.error(f"Error retrieving traffic data: {str(e)}")
        return {}

def save_weather_data(weather_data):
    """
    Save weather data to the database
    
    Args:
        weather_data (dict): Dictionary containing weather information
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT OR REPLACE INTO weather_data 
        (location, lat, lng, temperature, conditions, 
         precipitation_mm, wind_speed)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            weather_data["location"],
            weather_data["lat"],
            weather_data["lng"],
            weather_data.get("temperature"),
            weather_data.get("conditions"),
            weather_data.get("precipitation_mm"),
            weather_data.get("wind_speed")
        ))
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        st.error(f"Error saving weather data: {str(e)}")
        return False

def get_weather_data(lat, lng, max_age_hours=3):
    """
    Get weather data for location
    
    Args:
        lat (float): Latitude
        lng (float): Longitude
        max_age_hours (int): Maximum age of weather data in hours
        
    Returns:
        dict: Weather data or None if not available
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Find weather data near the specified coordinates and not older than max_age_hours
        query = '''
        SELECT location, lat, lng, temperature, conditions, 
               precipitation_mm, wind_speed, timestamp
        FROM weather_data
        WHERE ABS(lat - ?) < 0.1 AND ABS(lng - ?) < 0.1
              AND timestamp > datetime('now', ?)
        ORDER BY (ABS(lat - ?) + ABS(lng - ?)) ASC
        LIMIT 1
        '''
        
        hours_ago = f'-{max_age_hours} hours'
        cursor.execute(query, (lat, lng, hours_ago, lat, lng))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            return {
                "location": result[0],
                "lat": result[1],
                "lng": result[2],
                "temperature": result[3],
                "conditions": result[4],
                "precipitation_mm": result[5],
                "wind_speed": result[6],
                "timestamp": result[7]
            }
        return None
    except Exception as e:
        st.error(f"Error retrieving weather data: {str(e)}")
        return None

# Initialize database when this module is imported
init_db()
