# Integration and API Specifications

## Backend APIs
The application does not host an independent backend REST API server. However, it integrates with external web services to fetch map data, coordinates, and weather metrics.

### 1. External Integrations
- **Nominatim Geocoding API**: Resolves address strings to lat/lng coordinates:
  - Base URL: `https://nominatim.openstreetmap.org/search`
- **Open-Meteo Weather API**: Retrieves real-time weather forecasts:
  - Base URL: `https://api.open-meteo.com/v1/forecast`
  - Parameters: `latitude`, `longitude`, `current_weather=True`, `hourly=precipitation`
- **OSRM Routing API**: Fallback route engine:
  - Base URL: `http://router.project-osrm.org/route/v1/driving/`

### 2. Internal Module API (For Custom Integrations)
- `route_optimizer.optimize_route(pickup, dropoff, criteria, avoid, traffic, weather)`:
  - Returns: Dictionary containing distance, duration, steps, and speed recommendations.
