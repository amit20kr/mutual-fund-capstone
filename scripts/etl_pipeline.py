import argparse
import logging
import subprocess
import sys
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def run_script(script_path: Path) -> bool:
    """Run a Python script and stream its output."""
    logging.info(f"--- Running {script_path.name} ---")
    
    # We use sys.executable to ensure we run with the same python interpreter (venv)
    result = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True
    )
    
    if result.stdout:
        logging.info(f"[{script_path.name} stdout]\n{result.stdout.strip()}")
    
    if result.returncode != 0:
        logging.error(f"[{script_path.name} FAILED with code {result.returncode}]")
        if result.stderr:
            logging.error(f"[{script_path.name} stderr]\n{result.stderr.strip()}")
        return False
        
    logging.info(f"--- {script_path.name} completed successfully ---")
    return True

def main():
    parser = argparse.ArgumentParser(description="Run the end-to-end ETL pipeline.")
    parser.add_argument('--skip-db', action='store_true', help='Skip the load_to_db.py step')
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent

    scripts_to_run = [
        base_dir / "data_ingestion.py",
        base_dir / "data_cleaning.py"
    ]
    
    if not args.skip_db:
        scripts_to_run.append(base_dir / "load_to_db.py")

    for script in scripts_to_run:
        if not script.exists():
            logging.error(f"Script not found: {script}")
            sys.exit(1)
            
        success = run_script(script)
        if not success:
            logging.error("ETL Pipeline aborted due to error.")
            sys.exit(1)

    logging.info("ETL Pipeline completed successfully.")
    sys.exit(0)

if __name__ == "__main__":
    main()
