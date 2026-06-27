import requests
import json
import os
import streamlit as st
from datetime import datetime, timedelta
import pandas as pd
import osmnx as ox
import networkx as nx
from utils import geocode_location, get_route_between_points
from ml_models import get_traffic_prediction_for_route

# Base URL for FastAPI service (when deployed locally or in the cloud)
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")

# OpenMeteo free weather API
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

def get_route(pickup_location, dropoff_location, optimization_criterion="Fastest Route", avoid_options=None):
    """
    Get optimized route between two locations
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        optimization_criterion (str): Optimization criterion
        avoid_options (list): Options to avoid
        
    Returns:
        dict: Route information including traffic signals count and speed recommendations
    """
    try:
        # Geocode pickup and dropoff locations
        pickup_coords = geocode_location(pickup_location)
        dropoff_coords = geocode_location(dropoff_location)
        
        if not pickup_coords or not dropoff_coords:
            st.error("Could not geocode locations. Please check the address and try again.")
            return None
        
        # Get route from OSRM
        route = get_route_between_points(pickup_coords, dropoff_coords, avoid_options)
        
        if not route:
            st.error("Could not calculate route. Please try again later.")
            return None
        
        # Count traffic signals along the route
        traffic_signals_count = count_traffic_signals_on_route(route["geometry"])
        
        # Calculate optimal speeds for segments
        speed_recommendations = calculate_speed_recommendations(route["steps"], traffic_signals_count)
        
        # Add geocoded locations to route data
        route_data = {
            "pickup_location": pickup_location,
            "dropoff_location": dropoff_location,
            "pickup_lat": pickup_coords[0],
            "pickup_lng": pickup_coords[1],
            "dropoff_lat": dropoff_coords[0],
            "dropoff_lng": dropoff_coords[1],
            "distance_km": route["distance"] / 1000,  # meters to km
            "duration_sec": route["duration"],  # seconds
            "route_geometry": route["geometry"],
            "steps": route["steps"],
            "optimization_criterion": optimization_criterion,
            "avoid_options": avoid_options or [],
            "traffic_signals": {
                "count": traffic_signals_count,
                "density_per_km": traffic_signals_count / (route["distance"] / 1000) if route["distance"] > 0 else 0
            },
            "speed_recommendations": speed_recommendations
        }
        
        return route_data
    
    except Exception as e:
        st.error(f"Error getting route: {str(e)}")
        return None

def get_weather_data(lat, lon):
    """
    Get weather data for a location using Open-Meteo API
    
    Args:
        lat (float): Latitude
        lon (float): Longitude
        
    Returns:
        dict: Weather data
    """
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "hourly": "temperature_2m,precipitation,windspeed_10m",
            "timezone": "auto"
        }
        
        response = requests.get(WEATHER_API_URL, params=params)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract current weather
            current = data.get("current_weather", {})
            
            # Get hourly data
            hourly = data.get("hourly", {})
            hourly_time = hourly.get("time", [])
            hourly_precipitation = hourly.get("precipitation", [])
            
            # Find next precipitation within 12 hours
            next_precipitation = 0
            next_precipitation_time = None
            
            for i, time_str in enumerate(hourly_time):
                time = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                if time > datetime.now() and hourly_precipitation[i] > 0:
                    next_precipitation = hourly_precipitation[i]
                    next_precipitation_time = time
                    break
            
            weather_data = {
                "location": f"Location near ({lat:.2f}, {lon:.2f})",
                "lat": lat,
                "lng": lon,
                "temperature": current.get("temperature", None),
                "conditions": get_weather_condition_from_code(current.get("weathercode", 0)),
                "precipitation_mm": next_precipitation,
                "wind_speed": current.get("windspeed", 0),
                "next_precipitation_time": next_precipitation_time.strftime("%H:%M") if next_precipitation_time else None
            }
            
            return weather_data
        
        return None
    
    except Exception as e:
        st.error(f"Error getting weather data: {str(e)}")
        return None

def get_weather_condition_from_code(code):
    """
    Convert Open-Meteo weather code to description
    
    Args:
        code (int): Weather code
        
    Returns:
        str: Weather condition description
    """
    weather_codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snow fall",
        73: "Moderate snow fall",
        75: "Heavy snow fall",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail"
    }
    
    return weather_codes.get(code, "Unknown")

def count_traffic_signals_on_route(route_geometry):
    """
    Count the number of traffic signals along a route
    
    Args:
        route_geometry (dict): GeoJSON geometry of the route
        
    Returns:
        int: Number of traffic signals
    """
    try:
        # In a production system, this would query an OpenStreetMap database
        # or use a traffic signals API to get real data
        
        # For demonstration, we'll use a synthetic approach
        # that estimates traffic signal density based on route length
        # and urban vs rural segments
        
        if not route_geometry or "coordinates" not in route_geometry:
            return 0
            
        coordinates = route_geometry["coordinates"]
        
        # Estimate traffic signal count:
        # 1. Shorter segments have more traffic signals per km (urban areas)
        # 2. Longer segments have fewer traffic signals per km (highways/rural)
        
        total_signals = 0
        urban_threshold = 0.1  # km between points to consider urban
        
        for i in range(len(coordinates) - 1):
            # Calculate distance between consecutive points
            lon1, lat1 = coordinates[i]
            lon2, lat2 = coordinates[i + 1]
            
            # Simple distance calculation (more accurate would use haversine)
            distance_km = (((lon2 - lon1) ** 2 + (lat2 - lat1) ** 2) ** 0.5) * 111  # Rough conversion to km
            
            # Estimate signal density
            if distance_km < urban_threshold:
                # Urban area - higher signal density (1 per 0.3 km on average)
                segment_signals = int(distance_km / 0.3 + 0.5)  # Round to nearest int
            else:
                # Rural/highway - lower signal density (1 per 2 km on average)
                segment_signals = int(distance_km / 2 + 0.5)  # Round to nearest int
            
            total_signals += segment_signals
            
        return total_signals
        
    except Exception as e:
        st.error(f"Error counting traffic signals: {str(e)}")
        return 0
        
def calculate_speed_recommendations(route_steps, traffic_signals_count):
    """
    Calculate recommended speeds for different segments of the route
    
    Args:
        route_steps (list): Steps in the route
        traffic_signals_count (int): Number of traffic signals
        
    Returns:
        list: Speed recommendations for each segment
    """
    try:
        if not route_steps:
            return []
            
        recommendations = []
        
        # Get maximum allowed speeds, if available in the step data
        # Otherwise, estimate based on road type
        
        for step in route_steps:
            step_name = step.get("name", "")
            step_distance = step.get("distance", 0) / 1000  # meters to km
            
            # Extract or estimate speed limit based on road type
            if "highway" in step_name.lower() or "expressway" in step_name.lower():
                max_speed = 100  # km/h for highways
                road_type = "highway"
            elif "arterial" in step_name.lower() or "major" in step_name.lower():
                max_speed = 60  # km/h for arterial roads
                road_type = "arterial"
            else:
                max_speed = 40  # km/h for local roads
                road_type = "local"
                
            # Adjust for traffic signals (if more signals, lower recommended speed)
            signal_density = traffic_signals_count / sum(s.get("distance", 0) / 1000 for s in route_steps) if route_steps else 0
            
            # Apply adjustments
            if signal_density > 0.5:  # More than 1 signal per 2 km
                # High signal density - significantly reduce speed
                adjusted_speed = max(20, max_speed * 0.7)
            elif signal_density > 0.2:  # More than 1 signal per 5 km
                # Medium signal density - moderately reduce speed
                adjusted_speed = max(30, max_speed * 0.8)
            else:
                # Low signal density - slight reduction
                adjusted_speed = max(30, max_speed * 0.9)
                
            # Round to nearest 5 km/h
            adjusted_speed = int(round(adjusted_speed / 5) * 5)
            
            recommendations.append({
                "segment": step_name or f"Step {len(recommendations)+1}",
                "distance_km": round(step_distance, 1),
                "road_type": road_type,
                "max_speed_kmh": max_speed,
                "recommended_speed_kmh": adjusted_speed,
                "reason": get_speed_recommendation_reason(max_speed, adjusted_speed, road_type, signal_density)
            })
            
        return recommendations
        
    except Exception as e:
        st.error(f"Error calculating speed recommendations: {str(e)}")
        return []
        
def get_speed_recommendation_reason(max_speed, recommended_speed, road_type, signal_density):
    """
    Get a human-readable reason for the speed recommendation
    
    Args:
        max_speed (int): Maximum allowed speed
        recommended_speed (int): Recommended speed
        road_type (str): Type of road
        signal_density (float): Density of traffic signals
        
    Returns:
        str: Reason for the recommendation
    """
    if signal_density > 0.5:
        return "High density of traffic signals"
    elif signal_density > 0.2:
        return "Moderate traffic signal frequency"
    elif road_type == "highway":
        return "Highway conditions good for consistent speed"
    elif road_type == "arterial":
        return "Major road with periodic intersections"
    else:
        return "Local road conditions"

def get_traffic_prediction(route_data, weather_data=None):
    """
    Get traffic prediction for a route
    
    Args:
        route_data (dict): Route information
        weather_data (dict): Weather information
        
    Returns:
        dict: Traffic prediction
    """
    if st.session_state.get('use_advanced_ai', False):
        try:
            from ml_models import get_advanced_traffic_prediction_for_route
            res = st.session_state.get('h3_resolution', 7)
            return get_advanced_traffic_prediction_for_route(route_data, weather_data, h3_resolution=res)
        except ImportError:
            pass
            
    return get_traffic_prediction_for_route(route_data, weather_data)
