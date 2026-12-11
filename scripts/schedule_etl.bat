@echo off
setlocal
REM Run from the canonical project folder. Configure this path in Task Scheduler.
cd /d "%~dp0.." || exit /b 1
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
if not exist data\logs mkdir data\logs
set "LOG_FILE=data\logs\pipeline.log"

echo [%date% %time%] Pipeline started >> "%LOG_FILE%"
REM A failed refresh leaves the frozen inputs and existing database available.
for %%S in (fetch_real_funds etl_pipeline compute_metrics real_fund_lab validate_data_realism) do (
    echo [%date% %time%] %%S >> "%LOG_FILE%"
    python "scripts\%%S.py" >> "%LOG_FILE%" 2>&1
    if errorlevel 1 (
        echo [%date% %time%] DEGRADED: %%S failed >> "%LOG_FILE%"
        exit /b 1
    )
)
echo [%date% %time%] Pipeline completed >> "%LOG_FILE%"
