@echo off
title Rural Bus Tracker
echo ===================================================
echo Starting Real-Time Rural Bus Tracker...
echo ===================================================

:: 1. Check if MySQL is running on port 3306
netstat -ano | findstr :3306 >nul
if %errorlevel% neq 0 (
    echo [*] Starting MySQL server from XAMPP...
    if exist "C:\xampp\mysql\bin\mysqld.exe" (
        start "" /B "C:\xampp\mysql\bin\mysqld.exe" --defaults-file=C:\xampp\mysql\bin\my.ini --standalone
        timeout /t 2 /nobreak >nul
    ) else (
        echo [!] XAMPP MySQL not found at C:\xampp\mysql. Please start MySQL manually.
    )
) else (
    echo [OK] MySQL is already running.
)

:: 2. Launch browser after a moment in the background
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:5000"

:: 3. Run Flask App using Virtual Environment
echo [OK] Starting Web Application...
echo Access at: http://localhost:5000
echo Press Ctrl+C to stop the server.
echo ===================================================
.venv\Scripts\python.exe app.py

pause
