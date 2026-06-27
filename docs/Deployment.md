# Cloud Deployment Options

The India Route Optimizer can be deployed to free-tier cloud platforms.

## 1. Streamlit Community Cloud (Recommended)
1. Fork the repository on GitHub.
2. Sign up on [Streamlit Cloud](https://streamlit.io/cloud).
3. Connect your repository and select `app.py` as the entry point.
4. Click **Deploy**.

## 2. Render Deployment
1. Create a new **Web Service** on Render.
2. Use the following configuration:
   - **Environment**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`

## 3. Docker Deployment
```bash
# Build the image
docker build -t india-route-optimizer .

# Run the container locally or push to registry
docker run -p 8501:8501 india-route-optimizer
```
