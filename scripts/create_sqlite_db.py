# DEPRECATED — one-shot Day 1 script that created the OLD flat-schema root DB
# (bluestock_mf.db at project root, 10.77 MB, table names = nav_history etc.)
# The CANONICAL database is data/db/bluestock_mf.db (normalized star schema,
# fact_nav / dim_fund etc., created by scripts/load_to_db.py).
# Do NOT run this script — it is preserved for audit trail only.
import sqlite3
import pandas as pd
import os
import glob
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def create_dim_date(start_date='2022-01-01', end_date='2026-12-31'):
    """Generates a date dimension table for Power BI Time Intelligence"""
    df = pd.DataFrame({'date': pd.date_range(start_date, end_date)})
    df['date'] = df['date'].dt.strftime('%Y-%m-%d')
    df['year'] = pd.to_datetime(df['date']).dt.year
    df['month'] = pd.to_datetime(df['date']).dt.month
    df['day'] = pd.to_datetime(df['date']).dt.day
    df['month_name'] = pd.to_datetime(df['date']).dt.strftime('%B')
    df['day_name'] = pd.to_datetime(df['date']).dt.strftime('%A')
    df['quarter'] = pd.to_datetime(df['date']).dt.quarter
    df['is_weekend'] = df['day_name'].isin(['Saturday', 'Sunday']).astype(int)
    return df

def setup_database():
    db_path = 'bluestock_mf.db'
    data_dir = os.path.join('data', 'processed')
    
    # Remove old DB if it exists for a fresh run
    if os.path.exists(db_path):
        os.remove(db_path)
        
    conn = sqlite3.connect(db_path)
    
    # 1. Create dim_date
    dim_date = create_dim_date()
    dim_date.to_sql('dim_date', conn, index=False, if_exists='replace')
    logging.info(f"Loaded dim_date with {len(dim_date)} rows")
    
    # 2. Load all CSVs
    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))
    
    table_names = []
    
    for file in csv_files:
        basename = os.path.basename(file)
        if basename == 'data_quality_summary.csv':
            continue
            
        # Standardize table name: remove prefix like '01_', remove '.csv'
        table_name = basename.split('.csv')[0]
        if table_name[0:2].isdigit() and table_name[2] == '_':
            table_name = table_name[3:]
            
        try:
            df = pd.read_csv(file)
            df.to_sql(table_name, conn, index=False, if_exists='replace')
            logging.info(f"Loaded {table_name} with {len(df)} rows")
            table_names.append(table_name)
        except Exception as e:
            logging.error(f"Failed to load {basename}: {e}")
            
    # Verify tables
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    
    logging.info("\n--- Phase 1 Verification Report ---")
    logging.info(f"Database created at: {os.path.abspath(db_path)}")
    logging.info(f"Total tables loaded: {len(tables)}")
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        count = cursor.fetchone()[0]
        logging.info(f"- Table '{t}': {count} rows")
        
    conn.close()

if __name__ == '__main__':
    setup_database()
