# India Route Optimizer

An intelligent route optimization system for India with Streamlit dashboard using H3 hexagons, machine learning traffic prediction, and 100% free APIs.

![Route Optimizer Dashboard](assets/dashboard_preview.png)

## 📺 Demo Video
<video src="https://github.com/Lokesh-MCA-12/AI-Powered-Traffic-Management-System/raw/main/Demo%20Video-AI-Powered%20Traffic%20Management%20System.mp4" controls width="100%"></video>

## 🌟 Features

- **Intelligent Route Planning**: Find optimal routes across India based on multiple factors
- **Traffic Prediction**: Machine learning models predict traffic congestion
- **Weather Integration**: Weather-aware routing to avoid hazardous conditions
- **H3 Hexagon Analysis**: Spatial grid system for detailed geographic insights
- **Database Persistence**: Save routes, preferences and traffic patterns
- **Responsive Design**: Mobile-friendly interface works on any device

## 🚀 Getting Started

### Running Locally

1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/india-route-optimizer.git
   cd india-route-optimizer
   ```

2. Install dependencies:
   ```bash
   pip install streamlit folium geopandas h3 joblib networkx numpy osmnx pandas plotly requests scikit-learn shapely streamlit-folium
   ```

3. Run the application:
   ```bash
   streamlit run app.py
   ```

4. Open your browser to http://localhost:8501

### Database Mode

By default, the application runs in **Local Testing** mode using SQLite.

To switch to **Cloud Deployment** mode with PostgreSQL:
1. Set the `DATABASE_URL` environment variable with your PostgreSQL connection string
2. The application will automatically detect and use PostgreSQL when available

## 🌐 Cloud Deployment Options (All Free)

### Option 1: AWS Free Tier (EC2)

1. Launch an EC2 t2.micro instance (free tier eligible for 12 months)
2. Install dependencies:
   ```bash
   sudo apt update
   sudo apt install python3-pip python3-dev
   pip install streamlit folium geopandas h3 joblib networkx numpy osmnx pandas plotly requests scikit-learn shapely streamlit-folium psycopg2-binary
   ```
3. Run with nohup to keep running after logout:
   ```bash
   nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 &
   ```
4. Open port 8501 in your security group settings

### Option 2: Docker Deployment

1. Build the Docker image:
   ```bash
   docker build -t india-route-optimizer .
   ```
2. Run the container:
   ```bash
   docker run -p 8501:8501 india-route-optimizer
   ```

### Option 3: Streamlit Cloud

1. Sign up for a free account at [Streamlit Cloud](https://streamlit.io/cloud)
2. Connect your GitHub repository
3. Deploy directly from the Streamlit dashboard

### Option 4: Render Free Tier

1. Sign up for [Render](https://render.com/)
2. Create a new Web Service
3. Connect your repository
4. Use the following settings:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`

## 🛢️ Free Database Options for Cloud Deployment

### Supabase (Recommended)

1. Create a free account at [Supabase](https://supabase.com/)
2. Create a new project
3. Get your PostgreSQL connection string from the dashboard
4. Set it as `DATABASE_URL` environment variable

### ElephantSQL

1. Sign up for [ElephantSQL](https://www.elephantsql.com/) free tier
2. Create a new instance
3. Use the provided connection string as `DATABASE_URL`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgements

- [OpenStreetMap](https://www.openstreetmap.org/) for map data
- [H3](https://h3geo.org/) for hexagonal grid system
- [Streamlit](https://streamlit.io/) for the web application framework
- [Open-Meteo](https://open-meteo.com/) for weather data