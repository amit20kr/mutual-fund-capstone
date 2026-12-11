import os
import sys
import glob
import logging
import sqlite3
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine
from real_fund_lab import adjust_unit_changes, load_real_navs, window_tables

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
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"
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
    df['daily_return'] = df.groupby('amfi_code')['nav'].pct_change()
    return df

# Fund-master benchmark names -> index_name keys used in 10_benchmark_indices.csv / fact_benchmark.
# compute_metrics.py and validate_data_realism.py look benchmarks up by these keys.
BENCHMARK_KEY_MAP = {
    'NIFTY 50 TRI': 'NIFTY50',
    'NIFTY 100 TRI': 'NIFTY100',
    'NIFTY 500 TRI': 'NIFTY500',
    'NIFTY Large Midcap 250 TRI': 'NIFTY500',
    'NIFTY Midcap 150 TRI': 'NIFTY_MIDCAP150',
    'NIFTY Midcap 50 TRI': 'NIFTY_MIDCAP150',
    'BSE 250 SmallCap TRI': 'BSE_SMALLCAP',
    'CRISIL Liquid Fund AI Index': 'CRISIL_LIQUID',
    'CRISIL Dynamic Gilt Index': 'CRISIL_GILT',
    'CRISIL Short Term Bond Index': 'CRISIL_GILT',
}

def clean_fund_master(df):
    logging.info("Cleaning Fund Master...")
    df.drop_duplicates(subset=['amfi_code'], inplace=True)
    df = df[(df['expense_ratio_pct'] >= 0.05) & (df['expense_ratio_pct'] <= 2.5)].copy()
    if 'risk_category' in df.columns:
        df['risk_category'] = df['risk_category'].str.title()
    if 'benchmark' in df.columns:
        unmapped = sorted(set(df['benchmark'].dropna()) - set(BENCHMARK_KEY_MAP) - set(BENCHMARK_KEY_MAP.values()))
        if unmapped:
            logging.warning(f"Benchmarks with no index series (kept as-is): {unmapped}")
        df['benchmark'] = df['benchmark'].replace(BENCHMARK_KEY_MAP)
    return df

def clean_investor_transactions(df):
    logging.info("Cleaning Investor Transactions...")
    if 'transaction_type' in df.columns:
        df['transaction_type'] = df['transaction_type'].str.title()
    # Raw file uses amount_inr / transaction_date
    amt_col = 'amount_inr' if 'amount_inr' in df.columns else 'amount'
    date_col = 'transaction_date' if 'transaction_date' in df.columns else 'date'
    if amt_col in df.columns:
        df = df[df[amt_col] > 0].copy()
    if 'city_tier' in df.columns:
        df = df[df['city_tier'].isin(['T30', 'B30'])].copy()
    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], format='mixed', dayfirst=True)
    return df

def clean_scheme_performance(df):
    logging.info("Cleaning Scheme Performance...")
    numeric_cols = ['return_1yr_pct', 'return_3yr_pct', 'return_5yr_pct', 'sharpe_ratio', 'alpha', 'beta', 'max_drawdown_pct']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    if 'max_drawdown_pct' in df.columns:
        df['max_drawdown_pct'] = -df['max_drawdown_pct'].abs()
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
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.close()

def load_table(engine, csv_filename, table_name, date_cols=None):
    """Returns True on success/skip-by-design, False if the load failed."""
    filepath = PROCESSED_DIR / csv_filename
    if not filepath.exists():
        logging.warning(f"{csv_filename} not found - {table_name} left empty")
        return False
        
    df = pd.read_csv(filepath)
    if date_cols:
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')
                
    if table_name == 'fact_nav' and 'date' in df.columns:
        df.rename(columns={'date': 'nav_date'}, inplace=True)
    if table_name == 'fact_transactions':
        # Raw column names: transaction_date, amount_inr (schema: tx_date, amount)
        df.rename(columns={'transaction_date': 'tx_date', 'date': 'tx_date',
                           'amount_inr': 'amount', 'transaction_id': 'tx_id'}, inplace=True)
        if 'tx_date' in df.columns:
            df['tx_date'] = pd.to_datetime(df['tx_date']).dt.strftime('%Y-%m-%d')
        if 'tx_id' not in df.columns:
            df['tx_id'] = [f"TX{i:06d}" for i in range(1, len(df)+1)]
    if table_name == 'fact_aum' and 'date' in df.columns:
        df.rename(columns={'date': 'aum_date'}, inplace=True)
    if table_name == 'fact_benchmark' and 'date' in df.columns:
        df.rename(columns={'date': 'benchmark_date'}, inplace=True)
        
    try:
        from sqlalchemy import inspect
        db_cols = [col['name'] for col in inspect(engine).get_columns(table_name)]
        dropped = [c for c in df.columns if c not in db_cols]
        if dropped:
            logging.info(f"{table_name}: columns not in schema, skipped: {dropped}")
        df_to_insert = df[[c for c in df.columns if c in db_cols]]
        df_to_insert.to_sql(table_name, engine, if_exists='append', index=False)
        logging.info(f"Loaded {table_name}: {len(df_to_insert)} rows")
        return True
    except Exception as e:
        logging.error(f"Failed to load {table_name}: {e}")
        return False

def run_db_load_stage():
    init_db()
    engine = create_engine(f"sqlite:///{DB_PATH}")
    real_nav, _ = adjust_unit_changes(load_real_navs())
    real_aum = pd.read_csv(BASE_DIR / "data/reference/amfi_aum_2025_q4.csv").rename(
        columns={"quarter_end": "aum_date"}
    )
    
    # dim_date: append into the schema-defined table (replace would drop its PRIMARY KEY and break FK references)
    date_range = pd.date_range(start=min("2022-01-01", real_nav.date.min().date().isoformat()),
                              end=max("2026-06-30", real_nav.date.max().date().isoformat()), freq="D")
    dim_date = pd.DataFrame({
        'date_id': date_range.strftime('%Y-%m-%d'),
        'year': date_range.year,
        'month': date_range.month,
        'quarter': date_range.quarter,
        'is_weekday': (date_range.weekday < 5).astype(int)
    })
    dim_date.to_sql('dim_date', engine, if_exists='append', index=False)
    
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
    
    failed = []
    for filename, table, dates in load_map:
        if not load_table(engine, filename, table, dates):
            failed.append(table)
    add_real_tables(engine, real_nav, real_aum)
    engine.dispose()
    return failed


def add_real_tables(engine, nav, aum):
    schemes = nav[["amfi_code", "scheme_name", "fund", "category", "isin_growth",
                   "is_benchmark", "source_url", "retrieved_on"]].drop_duplicates("amfi_code")
    nav = nav.sort_values(["amfi_code", "date"]).copy()
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
    active, sip = window_tables(nav)
    nav["nav_date"] = nav["date"].dt.strftime("%Y-%m-%d")
    nav["source"] = "REAL"
    aum["source"] = "AMFI"
    with engine.begin() as connection:
        schemes.to_sql("real_scheme", connection, if_exists="append", index=False)
        nav[["amfi_code", "nav_date", "nav", "daily_return", "source"]].to_sql(
            "fact_nav", connection, if_exists="append", index=False
        )
        aum.to_sql("fact_aum", connection, if_exists="append", index=False)
        active.to_sql("real_active_window", connection, if_exists="append", index=False)
        sip.to_sql("real_sip_window", connection, if_exists="append", index=False)

# ---------------------------------------------------------
# 3. PIPELINE ORCHESTRATOR
# ---------------------------------------------------------
def main():
    logging.info("Starting monolithic ETL Pipeline...")
    
    logging.info("--- STAGE 1: Data Cleaning ---")
    run_cleaning_stage()
    
    logging.info("--- STAGE 2: Database Load ---")
    failed = run_db_load_stage()
    if failed:
        logging.error(f"ETL finished WITH ERRORS. Tables not loaded: {failed}")
        sys.exit(1)
    
    logging.info("ETL Pipeline completed successfully.")

if __name__ == "__main__":
    main()
