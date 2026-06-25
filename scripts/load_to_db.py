import sqlite3
import pandas as pd
import os
from sqlalchemy import create_engine
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'db', 'bluestock_mf.db')
PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')
SCHEMA_PATH = os.path.join(BASE_DIR, 'sql', 'schema.sql')

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def init_db():
    logging.info("Initializing database schema...")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        logging.info("Deleted old database file.")
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, 'r') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    conn.close()

def generate_dim_date(engine):
    logging.info("Generating dim_date...")
    date_range = pd.date_range(start='2022-01-01', end='2026-06-30', freq='D')
    dim_date = pd.DataFrame({
        'date_id': date_range.strftime('%Y-%m-%d'),
        'year': date_range.year,
        'month': date_range.month,
        'quarter': date_range.quarter,
        'is_weekday': date_range.weekday < 5
    })
    dim_date['is_weekday'] = dim_date['is_weekday'].astype(int)
    dim_date.to_sql('dim_date', engine, if_exists='replace', index=False)
    logging.info(f"Loaded dim_date: {len(dim_date)} rows")

def load_table(engine, csv_filename, table_name, date_cols=None):
    filepath = os.path.join(PROCESSED_DIR, csv_filename)
    if os.path.exists(filepath):
        df = pd.read_csv(filepath)
        
        # Convert date columns to ISO format string
        if date_cols:
            for col in date_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')
                    
        # Rename date columns to match schema if necessary
        # We handle this based on the table
        if table_name == 'fact_nav' and 'date' in df.columns:
            df.rename(columns={'date': 'nav_date'}, inplace=True)
        if table_name == 'fact_transactions' and 'date' in df.columns:
            df.rename(columns={'date': 'tx_date'}, inplace=True)
            if 'transaction_id' in df.columns:
                df.rename(columns={'transaction_id': 'tx_id'}, inplace=True)
            else:
                df['tx_id'] = [f"TX{i:06d}" for i in range(1, len(df)+1)] # generate tx_id if missing
        if table_name == 'fact_aum' and 'date' in df.columns:
            df.rename(columns={'date': 'aum_date'}, inplace=True)
        if table_name == 'fact_benchmark' and 'date' in df.columns:
            df.rename(columns={'date': 'benchmark_date'}, inplace=True)
            
        try:
            # Filter columns to only those that exist in the DB schema
            from sqlalchemy import inspect
            inspector = inspect(engine)
            db_cols = [col['name'] for col in inspector.get_columns(table_name)]
            df_to_insert = df[[c for c in df.columns if c in db_cols]]
            
            df_to_insert.to_sql(table_name, engine, if_exists='append', index=False)
            logging.info(f"Loaded {table_name}: {len(df_to_insert)} rows")
        except Exception as e:
            logging.error(f"Failed to load {table_name}: {e}")
    else:
        logging.warning(f"File {csv_filename} not found, skipping {table_name}")

def verify_counts(engine):
    logging.info("Verifying row counts...")
    tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table';", engine)['name'].tolist()
    for table in tables:
        count = pd.read_sql(f"SELECT COUNT(*) as count FROM {table};", engine).iloc[0]['count']
        logging.info(f"Table {table}: {count} rows")

def main():
    # 1. Initialize schema
    init_db()
    
    # 2. Create engine
    engine = create_engine(f"sqlite:///{DB_PATH}")
    
    # 3. Generate dimension
    generate_dim_date(engine)
    
    # 4. Load files to tables
    load_map = [
        ('01_fund_master.csv', 'dim_fund', None),
        ('02_nav_history.csv', 'fact_nav', ['date']),
        ('08_investor_transactions.csv', 'fact_transactions', ['date']),
        ('07_scheme_performance.csv', 'fact_performance', None),
        ('09_portfolio_holdings.csv', 'fact_portfolio', None),
        ('03_aum_by_fund_house.csv', 'fact_aum', ['date']),
        ('04_monthly_sip_inflows.csv', 'fact_sip_industry', None), # month is usually string 'YYYY-MM'
        ('05_category_inflows.csv', 'fact_category_inflows', None),
        ('10_benchmark_indices.csv', 'fact_benchmark', ['date'])
    ]
    
    for filename, table, dates in load_map:
        load_table(engine, filename, table, dates)
        
    # 5. Verify
    verify_counts(engine)

if __name__ == "__main__":
    main()
