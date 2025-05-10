import h3
import pandas as pd
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
import json
import streamlit as st
import os
from database import get_traffic_data_for_region

def coords_to_h3(lat, lng, resolution=7):
    """Convert latitude/longitude to H3 index at the given resolution"""
    return h3.latlng_to_cell(lat, lng, resolution)

def h3_to_polygon(h3_index):
    """Convert H3 index to shapely Polygon"""
    boundary = h3.cell_to_boundary(h3_index)
    # Convert to the format expected by Shapely Polygon
    coords = [(lng, lat) for lat, lng in boundary]
    # Close the polygon by repeating the first vertex
    coords.append(coords[0])
    return Polygon(coords)

def generate_h3_hexagons_for_region(resolution=7, region="india"):
    """
    Generate H3 hexagons covering India or specified region
    
    Args:
        resolution (int): H3 resolution (0-15, higher is more detailed)
        region (str): Region name or "india" for all of India
        
    Returns:
        list: List of H3 indices covering the region
    """
    # India's approximate bounding box
    india_bbox = {
        "north": 37.0,  # Northern-most latitude
        "south": 6.5,   # Southern-most latitude
        "east": 97.5,   # Eastern-most longitude
        "west": 68.0    # Western-most longitude
    }
    
    # Major cities in India as seed points
    major_cities = [
        {"name": "Delhi", "lat": 28.6139, "lng": 77.2090},
        {"name": "Mumbai", "lat": 19.0760, "lng": 72.8777},
        {"name": "Kolkata", "lat": 22.5726, "lng": 88.3639},
        {"name": "Chennai", "lat": 13.0827, "lng": 80.2707},
        {"name": "Bangalore", "lat": 12.9716, "lng": 77.5946},
        {"name": "Hyderabad", "lat": 17.3850, "lng": 78.4867},
        {"name": "Ahmedabad", "lat": 23.0225, "lng": 72.5714},
        {"name": "Pune", "lat": 18.5204, "lng": 73.8567},
        {"name": "Surat", "lat": 21.1702, "lng": 72.8311},
        {"name": "Jaipur", "lat": 26.9124, "lng": 75.7873}
    ]
    
    # If using local mode or for testing, use a smaller set of hexagons
    if st.session_state.mode == "Local Testing":
        # Generate H3 indices for major cities
        h3_indices = []
        for city in major_cities:
            # Get the H3 index for the city
            h3_index = coords_to_h3(city["lat"], city["lng"], resolution)
            
            # Get grid_disk of hexagons around the city (neighbors)
            neighbors = h3.grid_disk(h3_index, 3)  # 3-ring neighbors
            h3_indices.extend(list(neighbors))
        
        # Remove duplicates
        h3_indices = list(set(h3_indices))
        
    else:
        # For cloud mode, generate a more comprehensive coverage
        h3_indices = []
        
        # Generate a grid of points across India
        lat_range = np.arange(india_bbox["south"], india_bbox["north"], 1.0)
        lng_range = np.arange(india_bbox["west"], india_bbox["east"], 1.0)
        
        for lat in lat_range:
            for lng in lng_range:
                h3_index = coords_to_h3(lat, lng, resolution)
                neighbors = h3.grid_disk(h3_index, 1)  # 1-ring neighbors
                h3_indices.extend(list(neighbors))
        
        # Remove duplicates
        h3_indices = list(set(h3_indices))
    
    return h3_indices

def get_h3_indices_for_route(route_geometry, resolution=7):
    """
    Get H3 indices covering a route
    
    Args:
        route_geometry (dict): GeoJSON geometry of the route
        resolution (int): H3 resolution
        
    Returns:
        list: List of H3 indices along the route
    """
    if not route_geometry or "coordinates" not in route_geometry:
        return []
    
    coordinates = route_geometry["coordinates"]
    h3_indices = []
    
    for coord in coordinates:
        # Note that coordinates in GeoJSON are [lng, lat]
        lng, lat = coord
        h3_index = coords_to_h3(lat, lng, resolution)
        h3_indices.append(h3_index)
    
    # Remove duplicates while maintaining order
    seen = set()
    h3_indices_unique = []
    for h3_index in h3_indices:
        if h3_index not in seen:
            seen.add(h3_index)
            h3_indices_unique.append(h3_index)
    
    return h3_indices_unique

def calculate_h3_traffic_indices(h3_indices):
    """
    Calculate traffic indices for H3 hexagons
    
    Args:
        h3_indices (list): List of H3 indices
        
    Returns:
        dict: Dictionary mapping H3 indices to traffic values (0.0-1.0)
    """
    # Get traffic data from database
    traffic_data = get_traffic_data_for_region(h3_indices)
    
    # If no data in database or in local mode, generate synthetic data
    if not traffic_data or st.session_state.mode == "Local Testing":
        traffic_data = {}
        
        # Current hour (0-23) to simulate time-of-day effects
        current_hour = pd.Timestamp.now().hour
        
        # More traffic during rush hours (7-10 AM and 4-7 PM in India)
        is_rush_hour = (7 <= current_hour <= 10) or (16 <= current_hour <= 19)
        
        for h3_index in h3_indices:
            # Base random traffic level (0.2-0.7)
            base_traffic = 0.2 + (np.random.random() * 0.5)
            
            # Increase traffic during rush hours
            if is_rush_hour:
                base_traffic = min(1.0, base_traffic * 1.5)
            
            traffic_data[h3_index] = base_traffic
    
    return traffic_data

def generate_h3_geojson(h3_indices, traffic_data=None):
    """
    Generate GeoJSON for H3 hexagons with traffic data
    
    Args:
        h3_indices (list): List of H3 indices
        traffic_data (dict): Dictionary mapping H3 indices to traffic values
        
    Returns:
        dict: GeoJSON FeatureCollection with H3 hexagons
    """
    features = []
    
    for h3_index in h3_indices:
        # Convert H3 index to polygon coordinates
        boundary = h3.cell_to_boundary(h3_index)
        # Format as geojson compatible
        polygon_coords = [[lng, lat] for lat, lng in boundary]
        
        # Get traffic value (default to 0 if not available)
        traffic_value = 0
        if traffic_data and h3_index in traffic_data:
            traffic_value = traffic_data[h3_index]
        
        # Create GeoJSON feature
        feature = {
            "type": "Feature",
            "properties": {
                "h3_index": h3_index,
                "traffic": traffic_value
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [polygon_coords]
            }
        }
        
        features.append(feature)
    
    # Create GeoJSON feature collection
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }
    
    return geojson
