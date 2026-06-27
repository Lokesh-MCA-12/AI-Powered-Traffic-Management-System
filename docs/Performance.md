# Performance Optimization

## Geographic Graph Caching
- Downloading street networks via OSMnx is network-heavy and slow for large bounding boxes.
- To optimize this, the system caches downloaded graph files locally in a `.cache` directory, avoiding redundant requests for duplicate routes.

## Database Indexing
- SQLite and PostgreSQL databases feature indexes on geographic H3 hashes to speed up coordinate search queries.
- SQL queries load only the required coordinate parameters, reducing memory usage during analytical steps.

## UI Optimizations
- Map displays use lazy rendering techniques to ensure the Streamlit sidebar inputs remain responsive during calculations.
