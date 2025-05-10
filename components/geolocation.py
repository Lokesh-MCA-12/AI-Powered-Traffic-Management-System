import streamlit as st
import pandas as pd
import folium
from streamlit_folium import folium_static
import requests
import json
import time

def get_current_location():
    """
    Get the user's current location using browser geolocation API
    This function returns coordinates through streamlit session state
    """
    st.markdown("""
    <script>
    // Function to get current position
    async function getLocation() {
        if (navigator.geolocation) {
            try {
                // Explicitly request permission
                const permissionStatus = await navigator.permissions.query({ name: 'geolocation' });
                
                if (permissionStatus.state === 'denied') {
                    console.error('Geolocation permission denied');
                    return;
                }
                
                // Request position with high accuracy
                navigator.geolocation.getCurrentPosition(
                function(position) {
                    // On success, send coordinates to Streamlit
                    const lat = position.coords.latitude;
                    const lng = position.coords.longitude;
                    const accuracy = position.coords.accuracy;

                    // Use Streamlit's setComponentValue to send data
                    if (window.parent.streamlitSendBackData) {
                        window.parent.streamlitSendBackData({
                            type: "streamlit:setComponentValue",
                            value: {
                                latitude: lat,
                                longitude: lng,
                                accuracy: accuracy
                            }
                        });
                    }
                },
                function(error) {
                    // On error, send error message
                    console.error("Geolocation error:", error.message);
                }
            , 
            function(error) {
                if (error.code === error.PERMISSION_DENIED) {
                    console.error('Please enable location permissions in your browser settings');
                }
            },
            { enableHighAccuracy: true, maximumAge: 0 }
            );
        } catch (error) {
            console.error('Error requesting location permission:', error);
        }
        } else {
            console.error("Geolocation is not supported by this browser.");
        }
    }

    // Call getLocation when the page loads
    document.addEventListener("DOMContentLoaded", getLocation);

    // Set up a button to refresh location
    window.refreshLocation = function() {
        getLocation();
    }
    </script>

    <button onclick="refreshLocation()" style="background-color: #6C63FF; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer;">
        Refresh My Location
    </button>
    """, unsafe_allow_html=True)


def reverse_geocode_detailed(lat, lng):
    """
    Get detailed location information from coordinates using OpenStreetMap API

    Args:
        lat (float): Latitude
        lng (float): Longitude

    Returns:
        dict: Detailed location information
    """
    try:
        # Use the free and open Nominatim API (OpenStreetMap data)
        # Be respectful of usage policy: https://operations.osmfoundation.org/policies/nominatim/
        url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lng}&format=json&addressdetails=1"

        # Add a user agent as required by the API's usage policy
        headers = {
            "User-Agent": "India Route Optimizer App/1.0"
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise exception for HTTP errors

        # Parse JSON response
        location_data = response.json()

        # Extract address components
        address = location_data.get("address", {})

        # Create a dictionary with detailed information
        location_info = {
            "latitude": lat,
            "longitude": lng,
            "display_name": location_data.get("display_name", ""),
            "country": address.get("country", ""),
            "state": address.get("state", ""),
            "district": address.get("county", "") or address.get("state_district", ""),
            "city": address.get("city", "") or address.get("town", "") or address.get("village", ""),
            "suburb": address.get("suburb", ""),
            "road": address.get("road", ""),
            "postcode": address.get("postcode", ""),
            "place_id": location_data.get("place_id", ""),
            "osm_id": location_data.get("osm_id", "")
        }

        return location_info

    except Exception as e:
        st.error(f"Error retrieving location details: {str(e)}")
        return {
            "latitude": lat,
            "longitude": lng,
            "error": str(e)
        }


def display_location_tracker():
    """
    Display a location tracker that shows the user's current location
    and allows them to use it as a pickup location
    """
    st.subheader("📍 Live Location Tracking")
    
    location_update_interval = st.slider("Location Update Interval (seconds)", 5, 60, 30)
    auto_refresh = st.toggle("Auto-refresh location", value=True)
    
    col1, col2 = st.columns([2, 1])

    with col1:
        # Get current location using browser geolocation
        get_current_location()

        # Check if location data is available in session state
        if 'current_location' not in st.session_state:
            st.session_state.current_location = None
            st.info("Please allow location access in your browser to use this feature.")

        # Display a map with the current location
        if st.session_state.current_location:
            # Extract location data
            location = st.session_state.current_location
            lat = location.get("latitude")
            lng = location.get("longitude")

            # Create a map centered on the user's location
            m = folium.Map(location=[lat, lng], zoom_start=15)

            # Add a marker for the current location
            folium.Marker(
                location=[lat, lng],
                popup="My Location",
                icon=folium.Icon(color="red", icon="location-dot", prefix="fa"),
            ).add_to(m)

            # Add accuracy circle if available
            if "accuracy" in location and location["accuracy"] > 0:
                folium.Circle(
                    location=[lat, lng],
                    radius=location["accuracy"],
                    color="#6C63FF",
                    fill=True,
                    fill_color="#6C63FF",
                    fill_opacity=0.2,
                    popup=f"Accuracy: {location['accuracy']:.1f} meters"
                ).add_to(m)

            # Display the map
            folium_static(m, width=400, height=300)
        else:
            # Display placeholder
            st.markdown("""
            <div style="background-color: #F5F7FF; padding: 20px; border-radius: 5px; text-align: center; height: 300px; display: flex; align-items: center; justify-content: center;">
                <div>
                    <span style="font-size: 48px;">📍</span>
                    <p>Waiting for location data...</p>
                    <p style="font-size: 0.8em; color: #666;">Please allow location access in your browser</p>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        # If location data is available, display detailed information
        if st.session_state.current_location:
            location = st.session_state.current_location

            # If detailed address not yet available, get it
            if "address_details" not in location:
                with st.spinner("Fetching location details..."):
                    address_details = reverse_geocode_detailed(
                        location["latitude"], 
                        location["longitude"]
                    )
                    # Update the location data with address details
                    st.session_state.current_location.update({"address_details": address_details})

            # Display location details
            address = location.get("address_details", {})

            st.markdown(f"""
            <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px;">
                <h4 style="margin-top: 0;">Location Details</h4>
                <div style="margin-bottom: 5px;"><strong>Country:</strong> {address.get("country", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>State:</strong> {address.get("state", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>District:</strong> {address.get("district", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>City:</strong> {address.get("city", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>Area:</strong> {address.get("suburb", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>Road:</strong> {address.get("road", "-")}</div>
                <div style="margin-bottom: 5px;"><strong>Postal Code:</strong> {address.get("postcode", "-")}</div>
            </div>
            """, unsafe_allow_html=True)

            # Show coordinates
            st.markdown(f"""
            <div style="background-color: #E0EAFF; padding: 10px; border-radius: 5px; margin-top: 10px;">
                <div style="font-family: monospace; font-size: 0.9em;">
                    <strong>Lat:</strong> {location["latitude"]:.6f}<br>
                    <strong>Lng:</strong> {location["longitude"]:.6f}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Add button to use current location as pickup
            if st.button("Use as Pickup Location", type="primary"):
                if "address_details" in location and "display_name" in address:
                    # Format a readable location name
                    pickup_name = address.get("display_name", "")
                    # Store in session state
                    st.session_state.pickup = pickup_name
                    st.session_state.pickup_coords = (location["latitude"], location["longitude"])
                    st.success(f"Set pickup location to your current location: {pickup_name}")
                    # Provide short delay to show success message
                    time.sleep(1)
                    st.rerun()

    # Add JavaScript event listener to handle incoming geolocation data
    st.markdown("""
    <script>
    // Listen for location updates from Streamlit
    window.addEventListener('message', function(event) {
        // Check if the message contains location data
        if (event.data.type === 'streamlit:componentUpdateValue') {
            const data = event.data.value;
            if (data && data.latitude && data.longitude) {
                // Send the data back to Streamlit via session state
                const bodyData = {
                    latitude: data.latitude,
                    longitude: data.longitude,
                    accuracy: data.accuracy || 0,
                    timestamp: new Date().toISOString()
                };

                // Use Streamlit's setComponentValue to update session state
                if (window.streamlitSendBackData) {
                    window.streamlitSendBackData({
                        type: "streamlit:setSessionState",
                        data: {
                            current_location: bodyData
                        }
                    });
                }
            }
        }
    });
    </script>
    """, unsafe_allow_html=True)


def display_location_details(lat, lng):
    """
    Display detailed information about a location based on coordinates

    Args:
        lat (float): Latitude
        lng (float): Longitude
    """
    st.subheader("📍 Location Details")

    # Get location details
    with st.spinner("Fetching location details..."):
        location_info = reverse_geocode_detailed(lat, lng)

    # Display location on a map
    col1, col2 = st.columns([2, 1])

    with col1:
        # Create a map centered on the location
        m = folium.Map(location=[lat, lng], zoom_start=15)

        # Add a marker for the location
        folium.Marker(
            location=[lat, lng],
            popup=location_info.get("display_name", "Selected Location"),
            icon=folium.Icon(color="green", icon="map-pin", prefix="fa"),
        ).add_to(m)

        # Display the map
        folium_static(m, width=400, height=300)

    with col2:
        # Display location details
        st.markdown(f"""
        <div style="background-color: #F5F7FF; padding: 15px; border-radius: 5px;">
            <h4 style="margin-top: 0;">Location Details</h4>
            <div style="margin-bottom: 5px;"><strong>Country:</strong> {location_info.get("country", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>State:</strong> {location_info.get("state", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>District:</strong> {location_info.get("district", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>City:</strong> {location_info.get("city", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>Area:</strong> {location_info.get("suburb", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>Road:</strong> {location_info.get("road", "-")}</div>
            <div style="margin-bottom: 5px;"><strong>Postal Code:</strong> {location_info.get("postcode", "-")}</div>
        </div>
        """, unsafe_allow_html=True)

        # Show coordinates
        st.markdown(f"""
        <div style="background-color: #E0EAFF; padding: 10px; border-radius: 5px; margin-top: 10px;">
            <div style="font-family: monospace; font-size: 0.9em;">
                <strong>Lat:</strong> {lat:.6f}<br>
                <strong>Lng:</strong> {lng:.6f}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Display the full address
    st.markdown(f"""
    <div style="background-color: #E0EAFF; padding: 15px; border-radius: 5px; margin-top: 15px;">
        <h4 style="margin-top: 0;">Full Address</h4>
        <p>{location_info.get("display_name", "Address not available")}</p>
    </div>
    """, unsafe_allow_html=True)


def display_coordinate_input():
    """Display a form to input coordinates directly"""
    st.subheader("📍 Enter Coordinates")

    # Create a form for coordinate input
    with st.form("coordinate_form"):
        col1, col2 = st.columns(2)

        with col1:
            latitude = st.number_input(
                "Latitude", 
                min_value=-90.0, 
                max_value=90.0, 
                value=20.5937,  # Center of India
                format="%.6f",
                help="Enter latitude between -90 and 90 degrees"
            )

        with col2:
            longitude = st.number_input(
                "Longitude", 
                min_value=-180.0, 
                max_value=180.0, 
                value=78.9629,  # Center of India
                format="%.6f",
                help="Enter longitude between -180 and 180 degrees"
            )

        # Destination type
        destination_type = st.radio(
            "Set as:",
            ["Pickup Location", "Dropoff Location"],
            horizontal=True
        )

        # Submit button
        submitted = st.form_submit_button("Set Location", type="primary")

    if submitted:
        # Fetch location details
        with st.spinner("Fetching location details..."):
            location_info = reverse_geocode_detailed(latitude, longitude)

        # Format a readable location name
        location_name = location_info.get("display_name", f"Coordinates: {latitude:.6f}, {longitude:.6f}")

        # Store in session state based on selected type
        if destination_type == "Pickup Location":
            st.session_state.pickup = location_name
            st.session_state.pickup_coords = (latitude, longitude)
            st.success(f"Set pickup location to: {location_name}")
        else:
            st.session_state.dropoff = location_name
            st.session_state.dropoff_coords = (latitude, longitude)
            st.success(f"Set dropoff location to: {location_name}")

        # Display the location details
        display_location_details(latitude, longitude)

        # Provide short delay to show success message
        time.sleep(1)
        st.rerun()