import sqlite3
import pandas as pd
import json
import os
import sys
import numpy as np
from datetime import datetime
import streamlit as st

# Try to import PostgreSQL driver for cloud mode
try:
    import psycopg2
    from psycopg2 import sql
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    psycopg2 = None  # Define psycopg2 as None to avoid UnboundLocalError

# Database configuration
DB_FILE = "india_routes.db"
DB_MODE = "sqlite"  # Default mode

# Check for environment variables for PostgreSQL connection
DB_URL = os.environ.get("DATABASE_URL")
if DB_URL and POSTGRES_AVAILABLE:
    DB_MODE = "postgres"
    st.sidebar.success("Using PostgreSQL database for cloud mode!")
else:
    st.sidebar.info("Using SQLite database for local mode")

def get_db_connection():
    """Get database connection based on current mode"""
    if DB_MODE == "postgres" and POSTGRES_AVAILABLE and DB_URL:
        return psycopg2.connect(DB_URL)
    else:
        return sqlite3.connect(DB_FILE)

def init_db():
    """Initialize the database with required tables"""
    if DB_MODE == "postgres" and POSTGRES_AVAILABLE and DB_URL:
        init_postgres_db()
    else:
        init_sqlite_db()

def init_sqlite_db():
    """Initialize SQLite database with required tables"""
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
    
    # Create traffic signals data table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS traffic_signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lat REAL NOT NULL,
        lng REAL NOT NULL,
        signal_type TEXT,
        road_name TEXT,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(lat, lng)
    )
    ''')
    
    # Create user preferences table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_preferences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        preference_key TEXT NOT NULL,
        preference_value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, preference_key)
    )
    ''')
    
    # Create route statistics table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS route_statistics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        route_id INTEGER NOT NULL,
        traffic_signals_count INTEGER,
        avg_speed_kmh REAL,
        congestion_level REAL,
        weather_impact TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (route_id) REFERENCES routes(id)
    )
    ''')
    
    conn.commit()
    conn.close()

def init_postgres_db():
    """Initialize PostgreSQL database with required tables"""
    if not POSTGRES_AVAILABLE or not DB_URL:
        st.error("PostgreSQL driver not available or DATABASE_URL not set")
        return
        
    conn = psycopg2.connect(DB_URL)
    cursor = conn.cursor()
    
    # Create routes table to store route history
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS routes (
        id SERIAL PRIMARY KEY,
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
        id SERIAL PRIMARY KEY,
        h3_index TEXT NOT NULL,
        traffic_value REAL NOT NULL,  
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(h3_index, timestamp)
    )
    ''')
    
    # Create weather data table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS weather_data (
        id SERIAL PRIMARY KEY,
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
    
    # Create traffic signals data table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS traffic_signals (
        id SERIAL PRIMARY KEY,
        lat REAL NOT NULL,
        lng REAL NOT NULL,
        signal_type TEXT,
        road_name TEXT,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(lat, lng)
    )
    ''')
    
    # Create user preferences table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_preferences (
        id SERIAL PRIMARY KEY,
        user_id TEXT NOT NULL,
        preference_key TEXT NOT NULL,
        preference_value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, preference_key)
    )
    ''')
    
    # Create route statistics table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS route_statistics (
        id SERIAL PRIMARY KEY,
        route_id INTEGER NOT NULL,
        traffic_signals_count INTEGER,
        avg_speed_kmh REAL,
        congestion_level REAL,
        weather_impact TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (route_id) REFERENCES routes(id)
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

def save_traffic_signals(signals_data):
    """
    Save traffic signals data to the database
    
    Args:
        signals_data (list): List of dictionaries with signal information
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        for signal in signals_data:
            if DB_MODE == "postgres":
                cursor.execute('''
                INSERT INTO traffic_signals (lat, lng, signal_type, road_name)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (lat, lng) DO UPDATE SET 
                    signal_type = EXCLUDED.signal_type,
                    road_name = EXCLUDED.road_name,
                    last_updated = CURRENT_TIMESTAMP
                ''', (
                    signal["lat"],
                    signal["lng"],
                    signal.get("signal_type", "traffic_light"),
                    signal.get("road_name", "")
                ))
            else:
                cursor.execute('''
                INSERT OR REPLACE INTO traffic_signals (lat, lng, signal_type, road_name, last_updated)
                VALUES (?, ?, ?, ?, datetime('now'))
                ''', (
                    signal["lat"],
                    signal["lng"],
                    signal.get("signal_type", "traffic_light"),
                    signal.get("road_name", "")
                ))
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        st.error(f"Error saving traffic signals data: {str(e)}")
        return False

def get_traffic_signals_in_radius(lat, lng, radius_km=1.0):
    """
    Get traffic signals within a radius of a location
    
    Args:
        lat (float): Latitude of center point
        lng (float): Longitude of center point
        radius_km (float): Radius in kilometers
        
    Returns:
        list: List of traffic signals within the radius
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Approximate conversion from km to latitude/longitude degrees
        # This is a simplification that works for small distances
        lat_radius = radius_km / 111.0  # 1 degree latitude is about 111 km
        lng_radius = radius_km / (111.0 * abs(np.cos(np.radians(lat))))  # Longitude degrees vary with latitude
        
        query = '''
        SELECT lat, lng, signal_type, road_name
        FROM traffic_signals
        WHERE lat BETWEEN ? AND ?
          AND lng BETWEEN ? AND ?
        '''
        
        cursor.execute(query, (
            lat - lat_radius, lat + lat_radius,
            lng - lng_radius, lng + lng_radius
        ))
        
        results = cursor.fetchall()
        conn.close()
        
        signals = []
        for row in results:
            # For more accurate filtering, calculate the actual distance
            distance = (((row[0] - lat) ** 2 + (row[1] - lng) ** 2) ** 0.5) * 111.0
            if distance <= radius_km:
                signals.append({
                    "lat": row[0],
                    "lng": row[1],
                    "signal_type": row[2],
                    "road_name": row[3],
                    "distance_km": round(distance, 2)
                })
        
        return signals
    except Exception as e:
        st.error(f"Error retrieving traffic signals: {str(e)}")
        return []

def save_user_preference(user_id, key, value):
    """
    Save a user preference to the database
    
    Args:
        user_id (str): Identifier for the user
        key (str): Preference key
        value (str): Preference value
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if DB_MODE == "postgres":
            cursor.execute('''
            INSERT INTO user_preferences (user_id, preference_key, preference_value, updated_at)
            VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (user_id, preference_key) DO UPDATE SET 
                preference_value = EXCLUDED.preference_value,
                updated_at = CURRENT_TIMESTAMP
            ''', (user_id, key, value))
        else:
            cursor.execute('''
            INSERT OR REPLACE INTO user_preferences (user_id, preference_key, preference_value, updated_at)
            VALUES (?, ?, ?, datetime('now'))
            ''', (user_id, key, value))
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        st.error(f"Error saving user preference: {str(e)}")
        return False

def get_user_preference(user_id, key, default=None):
    """
    Get a user preference from the database
    
    Args:
        user_id (str): Identifier for the user
        key (str): Preference key
        default: Default value if preference not found
        
    Returns:
        str: Preference value or default if not found
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT preference_value FROM user_preferences
        WHERE user_id = ? AND preference_key = ?
        ''', (user_id, key))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return result[0]
        return default
    except Exception as e:
        st.error(f"Error retrieving user preference: {str(e)}")
        return default

def save_route_statistics(route_id, stats_data):
    """
    Save route statistics to the database
    
    Args:
        route_id (int): ID of the route
        stats_data (dict): Dictionary with route statistics
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = '''
        INSERT INTO route_statistics (
            route_id, traffic_signals_count, avg_speed_kmh, 
            congestion_level, weather_impact
        ) VALUES (?, ?, ?, ?, ?)
        '''
        
        cursor.execute(query, (
            route_id,
            stats_data.get("traffic_signals_count", 0),
            stats_data.get("avg_speed_kmh", 0),
            stats_data.get("congestion_level", 0),
            stats_data.get("weather_impact", "")
        ))
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        st.error(f"Error saving route statistics: {str(e)}")
        return False

# Initialize database when this module is imported
init_db()
