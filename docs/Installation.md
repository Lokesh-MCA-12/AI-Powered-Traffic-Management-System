# Installation Guide

## Local Installation

1. Clone the project files:
   ```bash
   git clone <repo-url>
   cd india-route-optimizer
   ```

2. Create a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On Linux/macOS
   source venv/bin/activate
   ```

3. Install required libraries:
   ```bash
   pip install -r requirements.txt
   ```

4. Verify the database configuration:
   - By default, the application runs on SQLite.
   - To connect PostgreSQL, set the environment variable:
     - Windows CMD: `set DATABASE_URL=postgresql://user:pass@host:5432/dbname`
     - Windows PowerShell: `$env:DATABASE_URL="postgresql://user:pass@host:5432/dbname"`
     - Linux/macOS: `export DATABASE_URL="postgresql://user:pass@host:5432/dbname"`

5. Start the Streamlit application:
   ```bash
   streamlit run app.py
   ```
