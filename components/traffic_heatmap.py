
import streamlit as st
import folium
from folium import plugins
import numpy as np
from datetime import datetime
import h3
from h3_utils import coords_to_h3, h3_to_polygon
from ml_models import get_traffic_prediction_for_route

def display_traffic_heatmap():
    """Display real-time traffic heatmap with H3 hexagons"""
    st.subheader("🚦 Live Traffic Heatmap")
    
    # Create base map centered on India
    m = folium.Map(location=[20.5937, 78.9629], zoom_start=5)
    
    # Generate sample traffic data (replace with real data in production)
    traffic_data = []
    
    # Get current time for traffic prediction
    current_hour = datetime.now().hour
    
    # Generate traffic points across major cities
    major_cities = [
        (28.7041, 77.1025, "Delhi"),
        (19.0760, 72.8777, "Mumbai"),
        (12.9716, 77.5946, "Bangalore"),
        (22.5726, 88.3639, "Kolkata"),
        (13.0827, 80.2707, "Chennai")
    ]
    
    for lat, lng, city in major_cities:
        # Get H3 hexagons around city
        h3_index = coords_to_h3(lat, lng, 7)
        neighbors = list(h3.hex_ring(h3_index, 1))
        
        for hex_id in [h3_index] + neighbors:
            # Get traffic prediction for this area
            traffic_level = get_traffic_prediction_for_route({
                "lat": lat, 
                "lng": lng,
                "hour": current_hour
            })
            
            # Convert to intensity (0-1)
            intensity = min(1.0, traffic_level / 100)
            
            # Get hexagon coordinates
            polygon = h3_to_polygon(hex_id)
            
            # Add polygon with color based on traffic
            folium.Polygon(
                locations=polygon,
                color='red',
                fill=True,
                weight=1,
                fill_color='red',
                fill_opacity=intensity,
                popup=f"Traffic Level: {traffic_level:.1f}%"
            ).add_to(m)
            
            # Add to heatmap data
            traffic_data.append([lat, lng, intensity])
    
    # Add heatmap layer
    plugins.HeatMap(traffic_data).add_to(m)
    
    # Add legend
    legend_html = '''
        <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; 
                    padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.2);">
            <h4 style="margin:0;">Traffic Intensity</h4>
            <div style="display: flex; align-items: center; margin-top: 5px;">
                <div style="background: linear-gradient(to right, green, yellow, red); 
                            width: 100px; height: 10px;"></div>
                <div style="display: flex; justify-content: space-between; width: 100px;">
                    <span style="margin-left: 5px;">Low</span>
                    <span style="margin-right: 5px;">High</span>
                </div>
            </div>
        </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    # Display the map
    st.components.v1.html(m._repr_html_(), height=500)
    
    # Display traffic insights
    st.markdown("### 📊 Traffic Insights")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Average Traffic", "65%", "5% 📈")
    with col2:
        st.metric("Peak Hours", f"{current_hour}:00", "Next peak in 2h")
    with col3:
        st.metric("Congested Areas", "3", "-1 📉")
