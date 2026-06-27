# Security and Hardening Configurations

## Current Implementation
- **SQL Parameterization**: SQL queries are written using standard parameters (e.g. `cursor.execute("INSERT ... (?, ?)", ...)`), which mitigates risks from SQL Injection.
- **Environment Isolation**: Database credentials for PostgreSQL are loaded securely using the `DATABASE_URL` environment variable, keeping credentials out of version control.
- **SSL Support**: When deploying to cloud environments, PostgreSQL connections support SSL parameters to secure transit data.

## Security Recommendations
- **Access Control**: Integrate an authentication gateway (e.g., Streamlit Authenticator or OAuth proxy) if hosting the app publicly.
- **Input Sanitization**: Validate coordinate boundaries and address strings to prevent potential buffer vulnerabilities.
