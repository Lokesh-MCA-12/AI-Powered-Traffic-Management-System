@echo off
echo Starting AI-Powered Traffic Management System...
echo Note: This will open Streamlit in your default web browser on port 8502.

:: Activate the virtual environment
call .\venv\Scripts\activate.bat

:: Run the Streamlit application
streamlit run app.py

:: Pause so if it crashes, the window doesn't immediately close
pause
