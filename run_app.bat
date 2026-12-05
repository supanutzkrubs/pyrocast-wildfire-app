@echo off
cd /d "%~dp0"
echo Starting PyroCast Wildfire Simulation App...
"C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe" -m streamlit run app.py
pause
