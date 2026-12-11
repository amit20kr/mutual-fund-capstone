@echo off
REM ==============================================================================
REM B1: Scheduled pipeline for Windows Task Scheduler (daily, e.g. 8:00 PM Mon-Fri)
REM
REM Runs the FULL pipeline, not just the NAV fetch:
REM   1. live_nav_fetch.py          refresh live NAV files (network, tolerant of failure)
REM   2. fetch_real_funds.py        refresh extra real funds + Nifty 50 proxy (network, tolerant)
REM   3. etl_pipeline.py            clean data and rebuild the SQLite DB (critical, stops on error)
REM   4. compute_metrics.py         recompute scorecard (critical)
REM   5. real_fund_lab.py           analytics on REAL NAVs
REM   6. advanced_simulations.py    Monte Carlo + Markowitz on REAL NAVs
REM   7. validate_data_realism.py   regenerate reports\Data_Realism_Report.md
REM
REM Task Scheduler setup:
REM   Action: Start a program
REM   Program/script: C:\Users\amit0\OneDrive\Desktop\mutualfund_capstone\scripts\schedule_etl.bat
REM ==============================================================================

REM Always work from the project root, whatever folder Task Scheduler starts in
cd /d "%~dp0.."

set LOG_DIR=data\logs
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
set LOG_FILE=%LOG_DIR%\pipeline_%date:~-4,4%%date:~-10,2%%date:~-7,2%.log

if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat

echo [%time%] ===== Pipeline start ===== >> "%LOG_FILE%"

echo [%time%] 1/7 live_nav_fetch.py >> "%LOG_FILE%"
python scripts\live_nav_fetch.py >> "%LOG_FILE%" 2>&1
echo [%time%]     exit code %errorlevel% (non-critical) >> "%LOG_FILE%"

echo [%time%] 2/7 fetch_real_funds.py >> "%LOG_FILE%"
python scripts\fetch_real_funds.py >> "%LOG_FILE%" 2>&1
echo [%time%]     exit code %errorlevel% (non-critical) >> "%LOG_FILE%"

echo [%time%] 3/7 etl_pipeline.py >> "%LOG_FILE%"
python scripts\etl_pipeline.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    echo [%time%] ETL FAILED - stopping pipeline >> "%LOG_FILE%"
    exit /b 1
)

echo [%time%] 4/7 compute_metrics.py >> "%LOG_FILE%"
python scripts\compute_metrics.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    echo [%time%] METRICS FAILED - stopping pipeline >> "%LOG_FILE%"
    exit /b 1
)

echo [%time%] 5/7 real_fund_lab.py >> "%LOG_FILE%"
python scripts\real_fund_lab.py >> "%LOG_FILE%" 2>&1
echo [%time%]     exit code %errorlevel% >> "%LOG_FILE%"

echo [%time%] 6/7 advanced_simulations.py >> "%LOG_FILE%"
python scripts\advanced_simulations.py >> "%LOG_FILE%" 2>&1
echo [%time%]     exit code %errorlevel% >> "%LOG_FILE%"

echo [%time%] 7/7 validate_data_realism.py >> "%LOG_FILE%"
python scripts\validate_data_realism.py >> "%LOG_FILE%" 2>&1
echo [%time%]     exit code %errorlevel% >> "%LOG_FILE%"

echo [%time%] ===== Pipeline finished ===== >> "%LOG_FILE%"
exit /b 0
