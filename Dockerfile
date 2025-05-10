FROM python:3.11-slim

WORKDIR /app

# Copy only requirements first to leverage Docker cache
COPY ./pyproject.toml ./pyproject.toml
COPY ./uv.lock ./uv.lock

# Install dependencies
RUN pip install --no-cache-dir streamlit==1.31.1 folium==0.15.1 geopandas==0.14.2 h3==3.7.6 joblib==1.3.2 networkx==3.2.1 numpy==1.26.4 osmnx==1.9.1 pandas==2.2.1 plotly==5.18.0 requests==2.31.0 scikit-learn==1.4.1 shapely==2.0.2 streamlit-folium==0.16.0 psycopg2-binary==2.9.9 branca==0.7.0

# Copy everything else
COPY . .

# Create .streamlit directory if it doesn't exist
RUN mkdir -p .streamlit

# Add server configuration
RUN echo '\
[server]\n\
headless = true\n\
port = 8501\n\
address = "0.0.0.0"\n\
enableCORS = false\n\
\n\
[theme]\n\
primaryColor = "#6C63FF"\n\
backgroundColor = "#FFFFFF"\n\
secondaryBackgroundColor = "#F5F7FF"\n\
textColor = "#262730"\n\
font = "sans serif"\n\
' > .streamlit/config.toml

# Expose port
EXPOSE 8501

# Run the application
CMD ["streamlit", "run", "app.py"]