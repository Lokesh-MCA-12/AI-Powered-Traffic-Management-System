import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
import pickle
import os
import streamlit as st
from datetime import datetime, timedelta
import joblib

# File path for saved models
MODELS_DIR = "models"
TRAFFIC_MODEL_PATH = os.path.join(MODELS_DIR, "traffic_prediction_model.pkl")
TRAVEL_TIME_MODEL_PATH = os.path.join(MODELS_DIR, "travel_time_model.pkl")

def ensure_models_directory():
    """Ensure the models directory exists"""
    if not os.path.exists(MODELS_DIR):
        os.makedirs(MODELS_DIR)

def create_synthetic_training_data(n_samples=1000):
    """
    Create synthetic training data for model development
    
    Args:
        n_samples (int): Number of samples to generate
        
    Returns:
        tuple: X (features) and y (target) DataFrames
    """
    # Generate random timestamps covering different times of day
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='h')
    timestamps = np.random.choice(dates, n_samples)
    
    # Convert timestamps to pandas Timestamps
    pd_timestamps = [pd.Timestamp(ts) for ts in timestamps]
    
    # Create DataFrame with features
    data = pd.DataFrame({
        'hour_of_day': [ts.hour for ts in pd_timestamps],
        'day_of_week': [ts.dayofweek for ts in pd_timestamps],
        'is_weekend': [1 if ts.dayofweek >= 5 else 0 for ts in pd_timestamps],
        'is_holiday': np.random.randint(0, 2, n_samples),
        'distance_km': np.random.uniform(1, 100, n_samples),
        'num_intersections': np.random.randint(0, 50, n_samples),
        'road_type': np.random.randint(1, 4, n_samples),  # 1=local, 2=highway, 3=expressway
        'precipitation_mm': np.random.exponential(2, n_samples),
        'temperature': np.random.normal(25, 10, n_samples),
        'region_density': np.random.uniform(0.1, 1.0, n_samples)  # population density proxy
    })
    
    # Add more rush hour effect
    rush_hour_effect = ((data['hour_of_day'] >= 7) & (data['hour_of_day'] <= 10) | 
                       (data['hour_of_day'] >= 16) & (data['hour_of_day'] <= 19))
    
    # Generate target for traffic congestion (0.0 to 1.0)
    traffic_target = (
        0.2 +  # base congestion
        0.3 * data['region_density'] +  # density effect
        0.2 * rush_hour_effect +  # rush hour effect
        0.1 * data['is_weekend'] * -1 +  # less traffic on weekends
        0.1 * data['precipitation_mm'] / 10 +  # rain increases congestion
        0.05 * np.random.random(n_samples)  # random noise
    )
    
    # Clip values to be between 0 and 1
    traffic_target = np.clip(traffic_target, 0, 1)
    
    # Generate target for travel time (minutes)
    avg_speed_kmh = 60 - (40 * traffic_target)  # congestion reduces speed
    travel_time_target = (data['distance_km'] / avg_speed_kmh) * 60  # minutes
    
    # Add some randomness to travel time
    travel_time_target = travel_time_target * (1 + np.random.normal(0, 0.1, n_samples))
    
    return data, pd.DataFrame({'traffic_level': traffic_target, 'travel_time_min': travel_time_target})

def train_traffic_prediction_model():
    """
    Train a machine learning model to predict traffic congestion levels
    
    Returns:
        RandomForestRegressor: Trained model
    """
    # Create synthetic training data
    X, y = create_synthetic_training_data(n_samples=2000)
    
    # Use traffic level as target
    y_traffic = y['traffic_level']
    
    # Train a Random Forest model
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        random_state=42
    )
    
    model.fit(X, y_traffic)
    
    # Save the model
    ensure_models_directory()
    with open(TRAFFIC_MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    
    return model

def train_travel_time_model():
    """
    Train a machine learning model to predict travel time
    
    Returns:
        GradientBoostingRegressor: Trained model
    """
    # Create synthetic training data
    X, y = create_synthetic_training_data(n_samples=2000)
    
    # Use travel time as target
    y_time = y['travel_time_min']
    
    # Train a Gradient Boosting model
    model = GradientBoostingRegressor(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42
    )
    
    model.fit(X, y_time)
    
    # Save the model
    ensure_models_directory()
    with open(TRAVEL_TIME_MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    
    return model

def get_traffic_prediction_model():
    """
    Get the traffic prediction model, training if necessary
    
    Returns:
        RandomForestRegressor: Loaded or trained model
    """
    if not os.path.exists(TRAFFIC_MODEL_PATH):
        model = train_traffic_prediction_model()
    else:
        with open(TRAFFIC_MODEL_PATH, 'rb') as f:
            model = pickle.load(f)
    
    return model

def get_travel_time_model():
    """
    Get the travel time prediction model, training if necessary
    
    Returns:
        GradientBoostingRegressor: Loaded or trained model
    """
    if not os.path.exists(TRAVEL_TIME_MODEL_PATH):
        model = train_travel_time_model()
    else:
        with open(TRAVEL_TIME_MODEL_PATH, 'rb') as f:
            model = pickle.load(f)
    
    return model

def predict_traffic_level(feature_data):
    """
    Predict traffic congestion level
    
    Args:
        feature_data (dict): Dictionary of feature values
        
    Returns:
        float: Predicted traffic level (0.0-1.0)
    """
    # Get the model
    model = get_traffic_prediction_model()
    
    # Convert feature data to DataFrame
    df = pd.DataFrame([feature_data])
    
    # Fill any missing columns with defaults
    expected_columns = ['hour_of_day', 'day_of_week', 'is_weekend', 'is_holiday',
                        'distance_km', 'num_intersections', 'road_type',
                        'precipitation_mm', 'temperature', 'region_density']
    
    for col in expected_columns:
        if col not in df.columns:
            if col == 'hour_of_day':
                df[col] = datetime.now().hour
            elif col == 'day_of_week':
                df[col] = datetime.now().weekday()
            elif col == 'is_weekend':
                df[col] = 1 if datetime.now().weekday() >= 5 else 0
            else:
                df[col] = 0  # Default value
    
    # Ensure columns are in the right order
    df = df[expected_columns]
    
    # Make prediction
    prediction = model.predict(df)[0]
    
    # Clip to valid range
    prediction = np.clip(prediction, 0, 1)
    
    return prediction

def predict_travel_time(feature_data):
    """
    Predict travel time in minutes
    
    Args:
        feature_data (dict): Dictionary of feature values
        
    Returns:
        float: Predicted travel time in minutes
    """
    # Get the model
    model = get_travel_time_model()
    
    # Convert feature data to DataFrame
    df = pd.DataFrame([feature_data])
    
    # Fill any missing columns with defaults
    expected_columns = ['hour_of_day', 'day_of_week', 'is_weekend', 'is_holiday',
                        'distance_km', 'num_intersections', 'road_type',
                        'precipitation_mm', 'temperature', 'region_density']
    
    for col in expected_columns:
        if col not in df.columns:
            if col == 'hour_of_day':
                df[col] = datetime.now().hour
            elif col == 'day_of_week':
                df[col] = datetime.now().weekday()
            elif col == 'is_weekend':
                df[col] = 1 if datetime.now().weekday() >= 5 else 0
            else:
                df[col] = 0  # Default value
    
    # Ensure columns are in the right order
    df = df[expected_columns]
    
    # Make prediction
    prediction = model.predict(df)[0]
    
    # Ensure prediction is positive
    prediction = max(1, prediction)
    
    return prediction

def get_traffic_prediction_for_route(route_data, weather_data=None):
    """
    Get traffic prediction for a route
    
    Args:
        route_data (dict): Route information
        weather_data (dict): Weather information
        
    Returns:
        dict: Prediction results including traffic level and travel time
    """
    now = datetime.now()
    
    # Extract features from route data
    features = {
        'hour_of_day': now.hour,
        'day_of_week': now.weekday(),
        'is_weekend': 1 if now.weekday() >= 5 else 0,
        'is_holiday': 0,  # Would need a holiday calendar
        'distance_km': route_data.get('distance_km', 10),
        'num_intersections': len(route_data.get('steps', [])),
        'road_type': 2,  # Default to highway
    }
    
    # Add weather features if available
    if weather_data:
        features['precipitation_mm'] = weather_data.get('precipitation_mm', 0)
        features['temperature'] = weather_data.get('temperature', 25)
    else:
        features['precipitation_mm'] = 0
        features['temperature'] = 25
    
    # Estimate region density based on steps or use default
    if 'steps' in route_data and route_data['steps']:
        urban_steps = sum(1 for step in route_data['steps'] if 'urban' in step.get('name', '').lower())
        features['region_density'] = urban_steps / len(route_data['steps'])
    else:
        features['region_density'] = 0.5  # Default medium density
    
    # Get predictions
    traffic_level = predict_traffic_level(features)
    travel_time_min = predict_travel_time(features)
    
    return {
        'traffic_level': traffic_level,
        'travel_time_min': travel_time_min,
        'congestion_description': get_congestion_description(traffic_level),
        'features_used': features
    }

def get_congestion_description(traffic_level):
    """
    Get a text description of traffic congestion level
    
    Args:
        traffic_level (float): Traffic level between 0 and 1
        
    Returns:
        str: Description of traffic conditions
    """
    if traffic_level < 0.3:
        return "Low traffic conditions"
    elif traffic_level < 0.6:
        return "Moderate traffic conditions"
    elif traffic_level < 0.8:
        return "Heavy traffic conditions"
    else:
        return "Severe congestion"

def get_advanced_traffic_prediction_for_route(route_data, weather_data=None, h3_resolution=7):
    """
    Get traffic prediction using Spatio-Temporal GNN models
    
    Args:
        route_data (dict): Route information
        weather_data (dict): Weather information
        h3_resolution (int): H3 resolution for graph nodes
        
    Returns:
        dict: Prediction results including GNN traffic level, travel time, and GNN telemetry
    """
    try:
        from advanced_models import get_gnn_traffic_predictions
        from h3_utils import coords_to_h3
    except ImportError:
        # Fallback if modules aren't available
        return get_traffic_prediction_for_route(route_data, weather_data)

    now = datetime.now()
    
    # 1. Convert route coordinates to H3 hexagon nodes
    geometry = route_data.get("route_geometry", {})
    coordinates = geometry.get("coordinates", [])
    
    if not coordinates:
        return get_traffic_prediction_for_route(route_data, weather_data)
        
    # Convert each [lng, lat] coordinate to H3 hex
    h3_nodes = []
    for coord in coordinates:
        lng, lat = coord
        try:
            h3_hex = coords_to_h3(lat, lng, h3_resolution)
            h3_nodes.append(h3_hex)
        except Exception:
            continue
            
    # Deduplicate nodes while preserving traversal sequence
    unique_nodes = []
    seen = set()
    for node in h3_nodes:
        if node not in seen:
            unique_nodes.append(node)
            seen.add(node)
            
    if not unique_nodes:
        return get_traffic_prediction_for_route(route_data, weather_data)
        
    # 2. Formulate connections (edges)
    connections = [(unique_nodes[i], unique_nodes[i+1]) for i in range(len(unique_nodes)-1)]
    
    # 3. Formulate mock speed history for GNN features
    # If a weather penalty applies, scale down speed history
    base_speed = 50.0
    if weather_data:
        rain = weather_data.get("precipitation_mm", 0)
        if rain > 5.0:
            base_speed = 35.0
        elif rain > 0:
            base_speed = 42.0
            
    historical_speeds = {}
    for node in unique_nodes:
        # Seeded variation per node
        node_seed = sum(ord(c) for c in str(node))
        np.random.seed(node_seed)
        noise = np.random.uniform(-8, 8, 6) # 6 hours speed history
        historical_speeds[node] = (np.repeat(base_speed, 6) + noise).tolist()
        
    # 4. Invoke GNN prediction
    gnn_predictions = get_gnn_traffic_predictions(unique_nodes, connections, historical_speeds)
    
    # 5. Aggregate traffic level
    traffic_level = float(np.mean(list(gnn_predictions.values()))) if gnn_predictions else 0.5
    
    # 6. Calculate travel time with congestion decay formula
    # More traffic = slower speed = higher duration
    base_duration_min = route_data.get("duration_sec", 600) / 60.0
    speed_multiplier = 1.0 - (0.55 * traffic_level)
    speed_multiplier = max(0.15, speed_multiplier)
    travel_time_min = base_duration_min / speed_multiplier
    
    features = {
        'hour_of_day': now.hour,
        'day_of_week': now.weekday(),
        'is_weekend': 1 if now.weekday() >= 5 else 0,
        'precipitation_mm': weather_data.get("precipitation_mm", 0) if weather_data else 0,
        'temperature': weather_data.get("temperature", 25) if weather_data else 25,
        'num_nodes': len(unique_nodes),
        'num_edges': len(connections)
    }
    
    return {
        'traffic_level': traffic_level,
        'travel_time_min': travel_time_min,
        'congestion_description': get_congestion_description(traffic_level),
        'features_used': features,
        'gnn_node_predictions': gnn_predictions,
        'gnn_nodes_count': len(unique_nodes),
        'gnn_edges_count': len(connections)
    }

