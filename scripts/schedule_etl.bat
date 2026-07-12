@echo off
REM ==============================================================================
REM B1: Schedule ETL as a cron job / Windows Task
REM This batch script can be scheduled in Windows Task Scheduler to run daily at 8 PM.
REM It executes the live_nav_fetch.py script to pull latest NAV data.
REM 
REM Example setup in Task Scheduler:
REM Action: Start a program
REM Program/script: C:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\scripts\schedule_etl.bat
REM Trigger: Daily at 8:00 PM (Monday-Friday)
REM ==============================================================================

set LOG_DIR=..\data\logs
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set LOG_FILE=%LOG_DIR%\etl_%date:~-4,4%%date:~-10,2%%date:~-7,2%.log

echo [%time%] Starting Live NAV Fetch >> "%LOG_FILE%"

REM Navigate to project root
cd /d "%~dp0.."

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the fetch script
python scripts\live_nav_fetch.py >> "%LOG_FILE%" 2>&1

set /a EXIT_CODE=%errorlevel%

echo [%time%] Finished Live NAV Fetch with exit code %EXIT_CODE% >> "%LOG_FILE%"

exit /b %EXIT_CODE%
