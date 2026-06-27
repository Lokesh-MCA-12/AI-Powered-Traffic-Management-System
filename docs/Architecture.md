# Architecture & Data Flow

## System Design
The application is structured around a Python-based monolithic architecture containing distinct UI widgets, a routing core, and database persistence layers:

```mermaid
graph TD
    UI[Streamlit Web App] -->|Route Options| RO[Route Optimizer]
    RO -->|BBox Coordinates| OSMnx[OSMnx Graph Construction]
    RO -->|Midpoint Coordinates| H3[H3 Spatial Hash Engine]
    H3 -->|Index Query| DB[(SQLite / PostgreSQL)]
    RO -->|Open-Meteo API| Weather[Weather Data Integration]
    RO -->|Features| ML[Random Forest Predictor]
    ML -->|Congestion weights| Dijkstra[Dijkstra Network Pathing]
    Dijkstra -->|GeoJSON Path| Map[Folium Visual Map Component]
    Map -->|Render HTML| UI
```

## Operational Data Flow
1. **User input**: Input pickup and dropoff locations (e.g. "Mumbai" and "Pune").
2. **Geocoding**: Query coordinates using Nominatim API.
3. **Graph Retrieval**: Download street networks within the bounding box.
4. **Edge Weight Calculation**: Apply calculations:
   $$\text{Weight} = \text{Travel Time} \times \text{Traffic Factor} \times \text{Weather Factor}$$
5. **Path Optimization**: Compute the shortest path using NetworkX Dijkstra's algorithm.
6. **Persistence**: Save route history and coordinates in the SQL database.
