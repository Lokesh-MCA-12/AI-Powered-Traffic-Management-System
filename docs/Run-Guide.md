# Execution and Operation Guide

## Starting the Application

### Development Mode
Runs Streamlit with live reload enabled:
```bash
streamlit run app.py
```
The application will open automatically at `http://localhost:8501`.

### Advanced Models Mode
Toggle the **"Enable Advanced GNN & YOLO AI Models"** slider in the Advanced Settings tab in the sidebar. This loads predictive models from `advanced_models.py` to compute spatio-temporal route predictions.

### Stopping the App
Press `Ctrl + C` in the terminal where Streamlit is running.

### Resetting the Database
To clear SQLite tables, delete the local database file:
- CMD: `del india_routes.db`
- Linux/macOS: `rm india_routes.db`
