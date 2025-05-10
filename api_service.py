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
        dict: Route information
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
            "avoid_options": avoid_options or []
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

def get_traffic_prediction(route_data, weather_data=None):
    """
    Get traffic prediction for a route
    
    Args:
        route_data (dict): Route information
        weather_data (dict): Weather information
        
    Returns:
        dict: Traffic prediction
    """
    return get_traffic_prediction_for_route(route_data, weather_data)
