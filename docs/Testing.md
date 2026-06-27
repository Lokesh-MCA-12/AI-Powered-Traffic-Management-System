# Testing and Validation

## Manual Testing Workflow
1. Run the Streamlit app: `streamlit run app.py`.
2. Input known locations (e.g., "Mumbai" and "Pune").
3. Click **Plan Route** and verify that:
   - The route line renders on the map.
   - Bounding boxes adjust to fit the coordinates.
   - Traffic hotspots overlay correctly based on the selected resolution.

## Automated Testing Strategy
- The current codebase does not contain preconfigured unit testing files (such as pytest scripts).
- **Recommendation**: Create a `tests/` directory and implement test files using `unittest` or `pytest` to validate the routing and database utility methods.
