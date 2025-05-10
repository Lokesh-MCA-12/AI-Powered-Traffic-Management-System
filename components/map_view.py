import streamlit as st
import folium
from folium import plugins
import pandas as pd
import numpy as np
import time
from streamlit_folium import folium_static
from h3_utils import generate_h3_hexagons_for_region, calculate_h3_traffic_indices, generate_h3_geojson
from utils import geocode_location, get_route_between_points
import branca.colormap as cm

def display_map(pickup_location, dropoff_location, h3_resolution=7, h3_index_list=None):
    """
    Display an interactive map with route and H3 hexagons
    
    Args:
        pickup_location (str): Pickup location name
        dropoff_location (str): Dropoff location name
        h3_resolution (int): H3 hexagon resolution
        h3_index_list (list): List of H3 indices to display
    """
    # Default center of India
    center_lat, center_lng = 20.5937, 78.9629
    zoom = 5
    
    # If pickup and dropoff are specified, adjust the view
    if pickup_location and dropoff_location:
        pickup_coords = geocode_location(pickup_location)
        dropoff_coords = geocode_location(dropoff_location)
        
        if pickup_coords and dropoff_coords:
            # Calculate center and zoom level
            center_lat = (pickup_coords[0] + dropoff_coords[0]) / 2
            center_lng = (pickup_coords[1] + dropoff_coords[1]) / 2
            
            # Create a folium map centered around the route
            m = folium.Map(location=[center_lat, center_lng], zoom_start=10, 
                          tiles="CartoDB positron", width='100%')
            
            # Add markers for pickup and dropoff locations
            folium.Marker(
                location=[pickup_coords[0], pickup_coords[1]],
                popup=f"Pickup: {pickup_location}",
                icon=folium.Icon(color="green", icon="play", prefix="fa"),
            ).add_to(m)
            
            folium.Marker(
                location=[dropoff_coords[0], dropoff_coords[1]],
                popup=f"Dropoff: {dropoff_location}",
                icon=folium.Icon(color="red", icon="stop", prefix="fa"),
            ).add_to(m)
            
            # Get route between points
            route = get_route_between_points(pickup_coords, dropoff_coords)
            
            if route and "geometry" in route:
                # Extract route coordinates for Folium
                route_coords = [(c[1], c[0]) for c in route["geometry"]["coordinates"]]
                
                # Add route line to map
                folium.PolyLine(
                    route_coords,
                    weight=5,
                    color="blue",
                    opacity=0.7,
                    popup=f"Distance: {route['distance']/1000:.1f} km, Duration: {route['duration']/60:.0f} min"
                ).add_to(m)
                
                # Get H3 hexagons along the route
                if h3_index_list is None:
                    # Generate H3 hexagons for route area
                    h3_index_list = []
                    for lat, lng in route_coords:
                        # For each point on the route, get the H3 hexagon and its neighbors
                        from h3 import k_ring, geo_to_h3
                        h3_index = geo_to_h3(lat, lng, h3_resolution)
                        neighbors = k_ring(h3_index, 1)  # Get immediate neighbors
                        h3_index_list.extend(list(neighbors))
                    
                    # Remove duplicates
                    h3_index_list = list(set(h3_index_list))
                
                # Calculate traffic indices for hexagons
                traffic_data = calculate_h3_traffic_indices(h3_index_list)
                
                # Generate H3 hexagon GeoJSON
                hexagon_geojson = generate_h3_geojson(h3_index_list, traffic_data)
                
                # Create colormap for traffic values
                colormap = cm.LinearColormap(
                    colors=['green', 'yellow', 'orange', 'red'],
                    vmin=0, vmax=1,
                    caption='Traffic Level'
                )
                
                # Add H3 hexagons to map
                folium.GeoJson(
                    hexagon_geojson,
                    name="H3 Hexagons",
                    style_function=lambda feature: {
                        'fillColor': colormap(feature['properties']['traffic']),
                        'color': 'gray',
                        'weight': 0.5,
                        'fillOpacity': 0.6,
                    },
                    tooltip=folium.GeoJsonTooltip(
                        fields=['h3_index', 'traffic'],
                        aliases=['H3 Index:', 'Traffic Level:'],
                        localize=True,
                        sticky=False,
                        labels=True,
                        style="""
                            background-color: #F0EFEF;
                            border: 2px solid gray;
                            border-radius: 3px;
                            box-shadow: 3px;
                        """,
                        max_width=800,
                    )
                ).add_to(m)
                
                # Add the colormap to the map
                colormap.add_to(m)
                
                # Add fullscreen button
                plugins.Fullscreen().add_to(m)
                
                # Add locate button
                plugins.LocateControl().add_to(m)
                
                # Add measure tool
                plugins.MeasureControl(position='topright', primary_length_unit='kilometers').add_to(m)
                
                # Fit the map to route bounds
                m.fit_bounds(route_coords)
            else:
                st.error("Could not calculate route. Please try different locations.")
        else:
            # If geocoding fails, show a map of India
            m = folium.Map(location=[center_lat, center_lng], zoom_start=zoom, 
                          tiles="CartoDB positron", width='100%')
            
            st.error("Could not geocode locations. Please check the addresses.")
    else:
        # If no specific locations, show a map of India with H3 hexagons
        m = folium.Map(location=[center_lat, center_lng], zoom_start=zoom, 
                       tiles="CartoDB positron", width='100%')
        
        # If no H3 index list is provided, generate one for India
        if h3_index_list is None:
            h3_index_list = generate_h3_hexagons_for_region(resolution=h3_resolution)
        
        # Calculate traffic indices for hexagons
        traffic_data = calculate_h3_traffic_indices(h3_index_list)
        
        # Generate H3 hexagon GeoJSON
        hexagon_geojson = generate_h3_geojson(h3_index_list, traffic_data)
        
        # Create colormap for traffic values
        colormap = cm.LinearColormap(
            colors=['green', 'yellow', 'orange', 'red'],
            vmin=0, vmax=1,
            caption='Traffic Level'
        )
        
        # Add H3 hexagons to map
        folium.GeoJson(
            hexagon_geojson,
            name="H3 Hexagons",
            style_function=lambda feature: {
                'fillColor': colormap(feature['properties']['traffic']),
                'color': 'gray',
                'weight': 0.5,
                'fillOpacity': 0.6,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=['h3_index', 'traffic'],
                aliases=['H3 Index:', 'Traffic Level:'],
                localize=True,
                sticky=False,
                labels=True,
                style="""
                    background-color: #F0EFEF;
                    border: 2px solid gray;
                    border-radius: 3px;
                    box-shadow: 3px;
                """,
                max_width=800,
            )
        ).add_to(m)
        
        # Add the colormap to the map
        colormap.add_to(m)
        
        # Add fullscreen button
        plugins.Fullscreen().add_to(m)
        
        # Add locate button
        plugins.LocateControl().add_to(m)
        
        # Add measure tool
        plugins.MeasureControl(position='topright', primary_length_unit='kilometers').add_to(m)
    
    # Add a layer control
    folium.LayerControl().add_to(m)
    
    # Display the map
    st.write("### Route Map with H3 Hexagons")
    folium_static(m, width=800, height=500)
