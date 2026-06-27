# Project Structure

```
india-route-optimizer/
├── components/                     # Streamlit UI Components
│   ├── map_view.py                 # Folium map renderer
│   ├── route_details.py            # Route steps UI panels
│   ├── weather_panel.py            # Weather details display
│   ├── prediction_panel.py         # Traffic ML model telemetry
│   ├── database_stats.py           # SQL query visualization
│   └── welcome_screen.py           # Home layout screen
├── models/                         # Trained ML Models
│   ├── traffic_prediction_model.pkl
│   └── travel_time_model.pkl
├── app.py                          # Streamlit application entry point
├── route_optimizer.py              # OSMnx and NetworkX routing core
├── ml_models.py                    # Random Forest baseline models
├── advanced_models.py              # Advanced Spatio-temporal predictors
├── api_service.py                  # API client helper definitions
├── database.py                     # SQLite / PostgreSQL layer
├── h3_utils.py                     # H3 coordinate conversion utilities
├── utils.py                        # Geocoding and state setup utilities
├── requirements.txt                # Pip requirements
└── pyproject.toml                  # Project config
```

## Core Responsibilities
- **app.py**: Defines the sidebar inputs, triggers routing tasks, and arranges panels.
- **route_optimizer.py**: Builds NetworkX road graphs and computes Dijkstra shortest path weights.
- **database.py**: Automatically initializes tables when first run, selecting SQLite or Postgres mode.
- **h3_utils.py**: Performs spatial analysis and traffic indexing based on coordinate pairs.
