import numpy as np
import pandas as pd
import networkx as nx
import osmnx as ox
import h3
from h3_utils import coords_to_h3, h3_to_polygon, calculate_h3_traffic_indices
from utils import geocode_location
import streamlit as st

def optimize_route(pickup_coords, dropoff_coords, optimization_criterion="Fastest Route", avoid_options=None, traffic_data=None, weather_data=None):
    """
    Optimize route between two points
    
    Args:
        pickup_coords (tuple): (lat, lng) of pickup location
        dropoff_coords (tuple): (lat, lng) of dropoff location
        optimization_criterion (str): Optimization criterion
        avoid_options (list): Options to avoid
        traffic_data (dict): Traffic data by H3 hexagons
        weather_data (dict): Weather data
        
    Returns:
        dict: Optimized route
    """
    try:
        # Define the bounding box around the route points to create a focused graph
        # Add a buffer to ensure we capture enough of the road network
        min_lat = min(pickup_coords[0], dropoff_coords[0]) - 0.1
        max_lat = max(pickup_coords[0], dropoff_coords[0]) + 0.1
        min_lng = min(pickup_coords[1], dropoff_coords[1]) - 0.1
        max_lng = max(pickup_coords[1], dropoff_coords[1]) + 0.1
        
        # Download the street network within the bounding box
        G = ox.graph_from_bbox(max_lat, min_lat, max_lng, min_lng, network_type='drive')
        
        # Get nearest nodes to pickup and dropoff points
        pickup_node = ox.distance.nearest_nodes(G, pickup_coords[1], pickup_coords[0])
        dropoff_node = ox.distance.nearest_nodes(G, dropoff_coords[1], dropoff_coords[0])
        
        # Create edge weights based on the selected optimization criterion
        if optimization_criterion == "Fastest Route":
            # Use travel time as edge weight
            for u, v, k, data in G.edges(keys=True, data=True):
                # Get speed in km/h, default to 40 km/h if not available
                speed_kph = data.get('maxspeed', 40)
                if isinstance(speed_kph, list):
                    speed_kph = float(speed_kph[0])
                elif isinstance(speed_kph, str):
                    speed_kph = float(speed_kph.split()[0])
                else:
                    speed_kph = 40
                
                # Get length in meters
                length_m = data.get('length', 100)
                
                # Calculate travel time in seconds
                travel_time = (length_m / 1000) / (speed_kph / 3600)
                
                # Apply traffic factor if traffic data is available
                if traffic_data:
                    # Get H3 index for the edge's midpoint
                    if 'geometry' in data:
                        # Get the middle point of the geometry
                        line = data['geometry']
                        midpoint = line.interpolate(0.5, normalized=True)
                        mid_lng, mid_lat = midpoint.x, midpoint.y
                    else:
                        # Use the midpoint between the two nodes
                        u_lng, u_lat = G.nodes[u]['x'], G.nodes[u]['y']
                        v_lng, v_lat = G.nodes[v]['x'], G.nodes[v]['y']
                        mid_lng = (u_lng + v_lng) / 2
                        mid_lat = (u_lat + v_lat) / 2
                    
                    # Get the H3 index at resolution 8 (good for roads)
                    h3_index = coords_to_h3(mid_lat, mid_lng, 8)
                    
                    # Get traffic factor (1.0 = no delay, 3.0 = heavy traffic)
                    traffic_factor = 1.0
                    if h3_index in traffic_data:
                        # Convert traffic value (0-1) to a factor (1-3)
                        traffic_value = traffic_data[h3_index]
                        traffic_factor = 1.0 + (2.0 * traffic_value)
                    
                    # Apply traffic factor to travel time
                    travel_time *= traffic_factor
                
                # Apply weather factor if weather data is available
                if weather_data and weather_data.get('precipitation_mm', 0) > 0:
                    # Rainfall slows travel time
                    rain_mm = min(20, weather_data.get('precipitation_mm', 0))
                    weather_factor = 1.0 + (rain_mm / 20.0)  # Up to 2x slower in heavy rain
                    travel_time *= weather_factor
                
                # Apply road type restrictions
                if avoid_options:
                    # Check for highways
                    if 'Highways' in avoid_options and 'highway' in data and data['highway'] in ['motorway', 'trunk', 'primary']:
                        travel_time *= 10  # Penalty to avoid highways
                    
                    # Check for tolls
                    if 'Tolls' in avoid_options and data.get('toll', '') == 'yes':
                        travel_time *= 10  # Penalty to avoid toll roads
                    
                    # Check for ferries
                    if 'Ferries' in avoid_options and data.get('route', '') == 'ferry':
                        travel_time *= 10  # Penalty to avoid ferries
                
                # Set the edge weight
                data['weight'] = travel_time
        
        elif optimization_criterion == "Shortest Distance":
            # Use distance as edge weight
            for u, v, k, data in G.edges(keys=True, data=True):
                # Get length in meters
                length_m = data.get('length', 100)
                
                # Apply road type restrictions
                if avoid_options:
                    # Check for highways
                    if 'Highways' in avoid_options and 'highway' in data and data['highway'] in ['motorway', 'trunk', 'primary']:
                        length_m *= 10  # Penalty to avoid highways
                    
                    # Check for tolls
                    if 'Tolls' in avoid_options and data.get('toll', '') == 'yes':
                        length_m *= 10  # Penalty to avoid toll roads
                    
                    # Check for ferries
                    if 'Ferries' in avoid_options and data.get('route', '') == 'ferry':
                        length_m *= 10  # Penalty to avoid ferries
                
                # Set the edge weight
                data['weight'] = length_m
        
        elif optimization_criterion == "Least Traffic":
            # Use traffic level as primary factor
            for u, v, k, data in G.edges(keys=True, data=True):
                # Get length in meters
                length_m = data.get('length', 100)
                
                # Calculate basic travel time in seconds
                speed_kph = data.get('maxspeed', 40)
                if isinstance(speed_kph, list):
                    speed_kph = float(speed_kph[0])
                elif isinstance(speed_kph, str):
                    speed_kph = float(speed_kph.split()[0])
                else:
                    speed_kph = 40
                
                travel_time = (length_m / 1000) / (speed_kph / 3600)
                
                # Apply heavy traffic weighting if traffic data is available
                traffic_weight = 1.0
                if traffic_data:
                    # Get H3 index for the edge's midpoint
                    if 'geometry' in data:
                        # Get the middle point of the geometry
                        line = data['geometry']
                        midpoint = line.interpolate(0.5, normalized=True)
                        mid_lng, mid_lat = midpoint.x, midpoint.y
                    else:
                        # Use the midpoint between the two nodes
                        u_lng, u_lat = G.nodes[u]['x'], G.nodes[u]['y']
                        v_lng, v_lat = G.nodes[v]['x'], G.nodes[v]['y']
                        mid_lng = (u_lng + v_lng) / 2
                        mid_lat = (u_lat + v_lat) / 2
                    
                    # Get the H3 index at resolution 8 (good for roads)
                    h3_index = coords_to_h3(mid_lat, mid_lng, 8)
                    
                    # Get traffic factor (1.0 = no delay, 10.0 = heavy traffic)
                    if h3_index in traffic_data:
                        # Convert traffic value (0-1) to a factor (1-10)
                        traffic_value = traffic_data[h3_index]
                        traffic_weight = 1.0 + (9.0 * traffic_value)
                
                # Apply road type restrictions
                if avoid_options:
                    # Check for highways
                    if 'Highways' in avoid_options and 'highway' in data and data['highway'] in ['motorway', 'trunk', 'primary']:
                        traffic_weight *= 10  # Penalty to avoid highways
                    
                    # Check for tolls
                    if 'Tolls' in avoid_options and data.get('toll', '') == 'yes':
                        traffic_weight *= 10  # Penalty to avoid toll roads
                    
                    # Check for ferries
                    if 'Ferries' in avoid_options and data.get('route', '') == 'ferry':
                        traffic_weight *= 10  # Penalty to avoid ferries
                
                # Set the edge weight as travel time * traffic weight
                data['weight'] = travel_time * traffic_weight
        
        elif optimization_criterion == "Weather-Aware":
            # Use weather conditions as a significant factor
            for u, v, k, data in G.edges(keys=True, data=True):
                # Get length in meters
                length_m = data.get('length', 100)
                
                # Calculate basic travel time in seconds
                speed_kph = data.get('maxspeed', 40)
                if isinstance(speed_kph, list):
                    speed_kph = float(speed_kph[0])
                elif isinstance(speed_kph, str):
                    speed_kph = float(speed_kph.split()[0])
                else:
                    speed_kph = 40
                
                travel_time = (length_m / 1000) / (speed_kph / 3600)
                
                # Apply traffic factor if traffic data is available
                traffic_factor = 1.0
                if traffic_data:
                    # Get H3 index for the edge's midpoint
                    if 'geometry' in data:
                        # Get the middle point of the geometry
                        line = data['geometry']
                        midpoint = line.interpolate(0.5, normalized=True)
                        mid_lng, mid_lat = midpoint.x, midpoint.y
                    else:
                        # Use the midpoint between the two nodes
                        u_lng, u_lat = G.nodes[u]['x'], G.nodes[u]['y']
                        v_lng, v_lat = G.nodes[v]['x'], G.nodes[v]['y']
                        mid_lng = (u_lng + v_lng) / 2
                        mid_lat = (u_lat + v_lat) / 2
                    
                    # Get the H3 index at resolution 8 (good for roads)
                    h3_index = coords_to_h3(mid_lat, mid_lng, 8)
                    
                    # Get traffic factor (1.0 = no delay, 2.0 = heavy traffic)
                    if h3_index in traffic_data:
                        # Convert traffic value (0-1) to a factor (1-2)
                        traffic_value = traffic_data[h3_index]
                        traffic_factor = 1.0 + traffic_value
                
                # Apply weather factor with heavy weighting
                weather_factor = 1.0
                if weather_data:
                    # Check precipitation
                    precipitation_mm = weather_data.get('precipitation_mm', 0)
                    if precipitation_mm > 0:
                        # Rain factor: 1.0 (no rain) to 5.0 (heavy rain)
                        rain_factor = 1.0 + min(4.0, precipitation_mm / 5.0)
                        weather_factor *= rain_factor
                    
                    # Check wind speed
                    wind_speed = weather_data.get('wind_speed', 0)
                    if wind_speed > 20:  # High wind
                        # Wind factor: 1.0 (no wind) to 3.0 (high wind)
                        wind_factor = 1.0 + min(2.0, (wind_speed - 20) / 20.0)
                        weather_factor *= wind_factor
                
                # Apply road type restrictions
                if avoid_options:
                    # Check for highways
                    if 'Highways' in avoid_options and 'highway' in data and data['highway'] in ['motorway', 'trunk', 'primary']:
                        weather_factor *= 5  # Penalty to avoid highways
                    
                    # Check for tolls
                    if 'Tolls' in avoid_options and data.get('toll', '') == 'yes':
                        weather_factor *= 5  # Penalty to avoid toll roads
                    
                    # Check for ferries
                    if 'Ferries' in avoid_options and data.get('route', '') == 'ferry':
                        # Ferries are especially affected by weather
                        weather_factor *= 10  # Heavy penalty for ferries in weather-aware routing
                
                # Set the edge weight
                data['weight'] = travel_time * traffic_factor * weather_factor
        
        # Find the shortest path using Dijkstra's algorithm
        try:
            route = nx.shortest_path(G, pickup_node, dropoff_node, weight='weight')
            
            # Extract route geometry
            route_coords = []
            route_edges = []
            
            for i in range(len(route) - 1):
                u, v = route[i], route[i + 1]
                
                # Get edge data
                edge_data = G.get_edge_data(u, v)
                
                # There could be multiple edges between the same nodes
                # Get the edge with the lowest weight
                if len(edge_data) > 1:
                    min_weight = float('inf')
                    min_key = None
                    
                    for k, data in edge_data.items():
                        if data.get('weight', float('inf')) < min_weight:
                            min_weight = data.get('weight', float('inf'))
                            min_key = k
                    
                    edge = edge_data[min_key]
                else:
                    # Only one edge
                    edge = list(edge_data.values())[0]
                
                route_edges.append(edge)
                
                # Get coordinates for the edge
                if 'geometry' in edge:
                    # Use the geometry if available
                    geom_coords = [(p.y, p.x) for p in edge['geometry'].coords]
                    route_coords.extend(geom_coords)
                else:
                    # Use the node coordinates
                    u_lat, u_lng = G.nodes[u]['y'], G.nodes[u]['x']
                    v_lat, v_lng = G.nodes[v]['y'], G.nodes[v]['x']
                    
                    route_coords.append((u_lat, u_lng))
                    route_coords.append((v_lat, v_lng))
            
            # Calculate total distance and duration
            total_distance = sum(edge.get('length', 0) for edge in route_edges)
            total_duration = sum(edge.get('weight', 0) for edge in route_edges)
            
            # Format the route geometry as GeoJSON
            geojson_coords = [[lng, lat] for lat, lng in route_coords]
            
            route_geometry = {
                "type": "LineString",
                "coordinates": geojson_coords
            }
            
            # Create route steps
            steps = []
            cumulative_distance = 0
            
            for i, edge in enumerate(route_edges):
                # Get the edge's attributes
                highway_type = edge.get('highway', 'road')
                name = edge.get('name', f'Unnamed {highway_type}')
                length = edge.get('length', 0)
                
                # Add to cumulative distance
                cumulative_distance += length
                
                # Create a step description
                step = {
                    "name": name,
                    "distance": length,
                    "duration": edge.get('weight', 0),
                    "type": highway_type,
                    "cumulative_distance": cumulative_distance
                }
                
                steps.append(step)
            
            # Return the route data
            return {
                "geometry": route_geometry,
                "distance": total_distance,
                "duration": total_duration,
                "steps": steps
            }
        
        except nx.NetworkXNoPath:
            st.error("No path found between the specified locations.")
            return None
    
    except Exception as e:
        st.error(f"Error optimizing route: {str(e)}")
        return None
