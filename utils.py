import streamlit as st
import pandas as pd
import numpy as np
import os
import json
import requests
from datetime import datetime, timedelta
import h3
import geopandas as gpd
from shapely.geometry import Point, LineString

def initialize_session_state():
    """Initialize all required session state variables"""
    if 'route_planned' not in st.session_state:
        st.session_state.route_planned = False
    
    if 'optimizing' not in st.session_state:
        st.session_state.optimizing = False
    
    if 'h3_resolution' not in st.session_state:
        st.session_state.h3_resolution = 7
        
    if 'mode' not in st.session_state:
        st.session_state.mode = "Local Testing"
    
    # Location tracking variables
    if 'pickup' not in st.session_state:
        st.session_state.pickup = None
    
    if 'dropoff' not in st.session_state:
        st.session_state.dropoff = None
    
    if 'pickup_coords' not in st.session_state:
        st.session_state.pickup_coords = None
    
    if 'dropoff_coords' not in st.session_state:
        st.session_state.dropoff_coords = None
    
    if 'current_location' not in st.session_state:
        st.session_state.current_location = None
    
    if 'route_data' not in st.session_state:
        st.session_state.route_data = None
        
    # Create a unique user ID for database operations if not already set
    if 'user_id' not in st.session_state:
        import uuid
        st.session_state.user_id = str(uuid.uuid4())
        
    # Initialize preferences
    if 'preferences' not in st.session_state:
        st.session_state.preferences = {
            'speed_preference': 50,
            'avoid_traffic_signals': False,
            'avoid_urban_areas': False,
            'favorite_locations': [],
            'recent_searches': []
        }

def geocode_location(location_name, country="India"):
    """
    Convert a location name to geographic coordinates using the Nominatim API
    
    Args:
        location_name (str): The name of the location to geocode
        country (str): Country to limit the search to
        
    Returns:
        tuple: (latitude, longitude) or None if geocoding failed
    """
    try:
        base_url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": f"{location_name}, {country}",
            "format": "json",
            "limit": 1
        }
        
        headers = {
            "User-Agent": "IndiaRouteOptimizer/1.0"
        }
        
        response = requests.get(base_url, params=params, headers=headers)
        data = response.json()
        
        if data and len(data) > 0:
            lat = float(data[0]["lat"])
            lon = float(data[0]["lon"])
            return (lat, lon)
        return None
    except Exception as e:
        st.error(f"Geocoding error: {str(e)}")
        return None

def reverse_geocode(lat, lon):
    """
    Convert coordinates to an address using the Nominatim API
    
    Args:
        lat (float): The latitude
        lon (float): The longitude
        
    Returns:
        str: The formatted address
    """
    try:
        base_url = "https://nominatim.openstreetmap.org/reverse"
        params = {
            "lat": lat,
            "lon": lon,
            "format": "json"
        }
        
        headers = {
            "User-Agent": "IndiaRouteOptimizer/1.0"
        }
        
        response = requests.get(base_url, params=params, headers=headers)
        data = response.json()
        
        if "display_name" in data:
            return data["display_name"]
        return None
    except Exception as e:
        st.error(f"Reverse geocoding error: {str(e)}")
        return None

def get_route_between_points(start_coords, end_coords, avoid_options=None):
    """
    Get a route between two coordinate points using the OSRM API
    
    Args:
        start_coords (tuple): (latitude, longitude) of the starting point
        end_coords (tuple): (latitude, longitude) of the ending point
        avoid_options (list): List of routing options to avoid
        
    Returns:
        dict: Route data including geometry, distance, and duration
    """
    try:
        # OSRM free routing API
        base_url = "http://router.project-osrm.org/route/v1/driving"
        
        # Format coordinates as lon,lat (OSRM format)
        start_lon, start_lat = start_coords[1], start_coords[0]
        end_lon, end_lat = end_coords[1], end_coords[0]
        
        url = f"{base_url}/{start_lon},{start_lat};{end_lon},{end_lat}"
        
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "true"
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        
        if data["code"] == "Ok":
            route = data["routes"][0]
            
            # Extract route details
            geometry = route["geometry"]
            distance = route["distance"]  # meters
            duration = route["duration"]  # seconds
            
            return {
                "geometry": geometry,
                "distance": distance,
                "duration": duration,
                "steps": route["legs"][0]["steps"]
            }
        
        return None
    except Exception as e:
        st.error(f"Routing error: {str(e)}")
        return None

def format_time(seconds):
    """Format seconds into hours and minutes"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    
    if hours > 0:
        return f"{hours} hr {minutes} min"
    else:
        return f"{minutes} min"

def format_distance(meters):
    """Format distance in meters to km with one decimal place"""
    km = meters / 1000
    return f"{km:.1f} km"

def simulate_traffic_levels(route_geometry, time_of_day=None):
    """
    Simulate traffic levels along a route for demonstration purposes
    
    Args:
        route_geometry (dict): GeoJSON geometry of the route
        time_of_day (datetime): The time to simulate traffic for
        
    Returns:
        list: List of traffic levels for segments of the route
    """
    if time_of_day is None:
        time_of_day = datetime.now()
    
    # Get hour of day (0-23)
    hour = time_of_day.hour
    
    # More traffic during morning and evening rush hours
    rush_hour_factor = 1.0
    if 7 <= hour <= 10:  # Morning rush
        rush_hour_factor = 1.5
    elif 16 <= hour <= 19:  # Evening rush
        rush_hour_factor = 1.8
    elif 22 <= hour or hour <= 5:  # Late night/early morning
        rush_hour_factor = 0.5
    
    # Get coordinates for route segments
    coords = route_geometry["coordinates"]
    
    # Create synthetic traffic values
    traffic_levels = []
    
    for i in range(len(coords) - 1):
        # Base traffic level (0.2 to 0.8)
        base_level = 0.2 + (0.6 * np.random.random())
        
        # Apply rush hour factor
        traffic_level = min(1.0, base_level * rush_hour_factor)
        
        traffic_levels.append(traffic_level)
    
    return traffic_levels

def get_osm_data_for_area(bbox):
    """
    Get OpenStreetMap data for a bounding box
    
    Args:
        bbox (tuple): Bounding box as (min_lon, min_lat, max_lon, max_lat)
        
    Returns:
        dict: OSM data as GeoJSON
    """
    try:
        import osmnx as ox
        
        # Extract North, South, East, West from bbox
        min_lon, min_lat, max_lon, max_lat = bbox
        
        # Get street network within the bounding box
        G = ox.graph_from_bbox(north=max_lat, south=min_lat, east=max_lon, west=min_lon, network_type='drive')
        
        # Convert to GeoJSON format for the frontend
        gdf_nodes, gdf_edges = ox.graph_to_gdfs(G)
        
        geojson_streets = gdf_edges.__geo_interface__
        
        return geojson_streets
    except Exception as e:
        st.error(f"Error fetching OSM data: {str(e)}")
        # Return a simplified response for testing
        return {"type": "FeatureCollection", "features": []}
