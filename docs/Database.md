# Database Schema Documentation

## Database Configurations
- **Local Testing**: SQLite (`india_routes.db`)
- **Cloud Deployment**: PostgreSQL

## Database Tables

### 1. `routes`
- `id`: INTEGER (Primary Key)
- `pickup_location`: TEXT
- `dropoff_location`: TEXT
- `pickup_lat`: REAL
- `pickup_lng`: REAL
- `dropoff_lat`: REAL
- `dropoff_lng`: REAL
- `distance_km`: REAL
- `duration_sec`: REAL
- `route_geometry`: TEXT (JSON representation of coordinate nodes)
- `optimization_criterion`: TEXT
- `avoid_options`: TEXT
- `created_at`: TIMESTAMP

### 2. `traffic_data`
- `id`: INTEGER (Primary Key)
- `h3_index`: TEXT
- `traffic_value`: REAL
- `timestamp`: TIMESTAMP (Unique combination of h3_index and timestamp)

### 3. `weather_data`
- `id`: INTEGER (Primary Key)
- `location`: TEXT
- `temperature`: REAL
- `conditions`: TEXT
- `precipitation_mm`: REAL
