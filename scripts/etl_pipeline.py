import os
import glob
import logging
import sqlite3
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "db" / "bluestock_mf.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"

os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(DB_PATH.parent, exist_ok=True)

# ---------------------------------------------------------
# 1. DATA CLEANING
# ---------------------------------------------------------
def clean_nav_history(df):
    logging.info("Cleaning NAV History...")
    df['date'] = pd.to_datetime(df['date'], format='mixed', dayfirst=True)
    df = df[df['nav'] > 0].copy()
    df.sort_values(by=['amfi_code', 'date'], inplace=True)
    
    def reindex_group(group):
        group = group.set_index('date')
        if not group.empty:
            full_idx = pd.date_range(start=group.index.min(), end=group.index.max(), freq='B')
            group = group.reindex(full_idx)
            group['amfi_code'] = group['amfi_code'].ffill()
            group['nav'] = group['nav'].ffill()
        return group.reset_index().rename(columns={'index': 'date'})

    df = df.groupby('amfi_code').apply(reindex_group).reset_index(drop=True)
    df.drop_duplicates(subset=['amfi_code', 'date'], inplace=True)
    df['daily_return_pct'] = df.groupby('amfi_code')['nav'].pct_change() * 100
    return df

def clean_fund_master(df):
    logging.info("Cleaning Fund Master...")
    df.drop_duplicates(subset=['amfi_code'], inplace=True)
    df = df[(df['expense_ratio_pct'] >= 0.05) & (df['expense_ratio_pct'] <= 2.5)].copy()
    if 'risk_category' in df.columns:
        df['risk_category'] = df['risk_category'].str.title()
    return df

def clean_investor_transactions(df):
    logging.info("Cleaning Investor Transactions...")
    if 'transaction_type' in df.columns:
        df['transaction_type'] = df['transaction_type'].str.title()
    if 'amount' in df.columns:
        df = df[df['amount'] > 0].copy()
    if 'city_tier' in df.columns:
        df = df[df['city_tier'].isin(['T30', 'B30'])].copy()
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'], format='mixed', dayfirst=True)
    return df

def clean_scheme_performance(df):
    logging.info("Cleaning Scheme Performance...")
    numeric_cols = ['1y_return', '3y_return', '5y_return', 'sharpe_ratio', 'alpha', 'beta', 'max_drawdown']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    if 'max_drawdown' in df.columns:
        df['max_drawdown'] = -df['max_drawdown'].abs()
    return df

def clean_generic(df, filename):
    logging.info(f"Generic cleaning for {filename}...")
    df.dropna(how='all', inplace=True)
    return df

def run_cleaning_stage():
    file_mapping = {
        '01_fund_master.csv': clean_fund_master,
        '02_nav_history.csv': clean_nav_history,
        '07_scheme_performance.csv': clean_scheme_performance,
        '08_investor_transactions.csv': clean_investor_transactions
    }
    
    # Process mapped files
    for filename, clean_func in file_mapping.items():
        filepath = RAW_DIR / filename
        if filepath.exists():
            df = pd.read_csv(filepath)
            df = clean_func(df)
            df.to_csv(PROCESSED_DIR / filename, index=False)
            logging.info(f"Cleaned {filename}")
            
    # Process generic files
    for filepath in glob.glob(str(RAW_DIR / '*.csv')):
        filename = os.path.basename(filepath)
        if filename not in file_mapping and not filename.startswith('live_fetched_'):
            df = pd.read_csv(filepath)
            df = clean_generic(df, filename)
            df.to_csv(PROCESSED_DIR / filename, index=False)
            logging.info(f"Cleaned {filename}")

# ---------------------------------------------------------
# 2. DATABASE LOAD
# ---------------------------------------------------------
def init_db():
    if DB_PATH.exists():
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, 'r') as f:
        conn.executescript(f.read())
    conn.close()

def load_table(engine, csv_filename, table_name, date_cols=None):
    filepath = PROCESSED_DIR / csv_filename
    if not filepath.exists():
        return
        
    df = pd.read_csv(filepath)
    if date_cols:
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')
                
    if table_name == 'fact_nav' and 'date' in df.columns:
        df.rename(columns={'date': 'nav_date'}, inplace=True)
    if table_name == 'fact_transactions' and 'date' in df.columns:
        df.rename(columns={'date': 'tx_date'}, inplace=True)
        if 'transaction_id' in df.columns:
            df.rename(columns={'transaction_id': 'tx_id'}, inplace=True)
        else:
            df['tx_id'] = [f"TX{i:06d}" for i in range(1, len(df)+1)]
    if table_name == 'fact_aum' and 'date' in df.columns:
        df.rename(columns={'date': 'aum_date'}, inplace=True)
    if table_name == 'fact_benchmark' and 'date' in df.columns:
        df.rename(columns={'date': 'benchmark_date'}, inplace=True)
        
    try:
        from sqlalchemy import inspect
        db_cols = [col['name'] for col in inspect(engine).get_columns(table_name)]
        df_to_insert = df[[c for c in df.columns if c in db_cols]]
        df_to_insert.to_sql(table_name, engine, if_exists='append', index=False)
        logging.info(f"Loaded {table_name}: {len(df_to_insert)} rows")
    except Exception as e:
        logging.error(f"Failed to load {table_name}: {e}")

def run_db_load_stage():
    init_db()
    engine = create_engine(f"sqlite:///{DB_PATH}")
    
    # dim_date
    date_range = pd.date_range(start='2022-01-01', end='2026-06-30', freq='D')
    dim_date = pd.DataFrame({
        'date_id': date_range.strftime('%Y-%m-%d'),
        'year': date_range.year,
        'month': date_range.month,
        'quarter': date_range.quarter,
        'is_weekday': (date_range.weekday < 5).astype(int)
    })
    dim_date.to_sql('dim_date', engine, if_exists='replace', index=False)
    
    load_map = [
        ('01_fund_master.csv', 'dim_fund', None),
        ('02_nav_history.csv', 'fact_nav', ['date']),
        ('08_investor_transactions.csv', 'fact_transactions', ['date']),
        ('07_scheme_performance.csv', 'fact_performance', None),
        ('09_portfolio_holdings.csv', 'fact_portfolio', None),
        ('03_aum_by_fund_house.csv', 'fact_aum', ['date']),
        ('04_monthly_sip_inflows.csv', 'fact_sip_industry', None), 
        ('05_category_inflows.csv', 'fact_category_inflows', None),
        ('10_benchmark_indices.csv', 'fact_benchmark', ['date'])
    ]
    
    for filename, table, dates in load_map:
        load_table(engine, filename, table, dates)

# ---------------------------------------------------------
# 3. PIPELINE ORCHESTRATOR
# ---------------------------------------------------------
def main():
    logging.info("Starting monolithic ETL Pipeline...")
    
    logging.info("--- STAGE 1: Data Cleaning ---")
    run_cleaning_stage()
    
    logging.info("--- STAGE 2: Database Load ---")
    run_db_load_stage()
    
    logging.info("ETL Pipeline completed successfully.")

if __name__ == "__main__":
    main()
