# Frequently Asked Questions

### What is H3 and why is it used?
H3 is an open-source hexagonal hierarchical spatial index developed by Uber. We use it to partition geographic areas into cells, facilitating rapid lookup of regional traffic trends.

### How does the system predict traffic?
The system trains a Random Forest model on historical traffic telemetry (combining time, weekday, and weather conditions) to estimate travel delay coefficients.

### Where does the map data come from?
The map data is retrieved from OpenStreetMap contributors using OSMnx network loaders.
