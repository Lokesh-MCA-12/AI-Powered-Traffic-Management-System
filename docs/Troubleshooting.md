# Troubleshooting Guide

### 1. Issue: Geocoding fails for specific addresses
- **Cause**: The address format is too specific or Nominatim is experiencing rate-limiting.
- **Solution**: Simplify search addresses (e.g. use city names) and verify your internet connection.

### 2. Issue: "H3 index not found" or "ImportError: No module named 'h3'"
- **Cause**: The Uber H3 library did not install correctly or requires compiling tools on Windows.
- **Solution**: Ensure your virtual environment is active and run:
  ```bash
  pip install --force-reinstall h3
  ```

### 3. Issue: Slow graph downloads during routing
- **Cause**: Bounding box coordinates cover too large a geographic area.
- **Solution**: Choose points that are closer together, or adjust the buffer parameters in `route_optimizer.py` to reduce graph sizes.
