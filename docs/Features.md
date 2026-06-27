# System Features and Capabilities

## Main Features

### 1. Multi-Criterion Route Optimizer
- Allows users to search routes between any Indian locations.
- Supports 5 optimization parameters: Fastest Route, Shortest Distance, Least Traffic, Weather-Aware, Avoid Traffic Signals.
- Penalizes routes with high intersection counts or toll zones based on selection criteria.

### 2. Spatio-Temporal Traffic Prediction
- Employs Random Forest regression models to estimate traffic density indices (0.0 to 1.0) for target segments.
- Incorporates features like time of day, day of week, region density, and current precipitation.
- Adjusts vehicle speed limits based on estimated signal density.

### 3. Uber H3 Hexagonal Analysis
- Translates coordinates to H3 spatial indexes to query localized database telemetry.
- Renders hexagonal map overlays of varying resolutions (resolutions 5 through 10) to visualize city-wide traffic hotspots.

### 4. Folium Interactive Map View
- Renders routes with color coding based on predicted traffic levels (Green = Light, Orange = Moderate, Red = Heavy).
- Displays marker overlays for start points, end points, and estimated toll zones.
