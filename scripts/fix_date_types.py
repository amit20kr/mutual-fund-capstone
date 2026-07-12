# DEPRECATED — one-shot Day 2 fix that standardized date columns in the OLD root DB.
# Canonical DB is data/db/bluestock_mf.db. Preserved for audit trail only.
import pandas as pd
import sqlite3
import os

base = 'data/processed'
db_path = 'bluestock_mf.db'

# Fix date columns so Power BI loads them as Date type, not text
fixes = {
    '02_nav_history.csv': ['date'],
    '03_aum_by_fund_house.csv': ['date'],
    '04_monthly_sip_inflows.csv': ['StandardDate'],
    '05_category_inflows.csv': ['StandardDate'],
    '06_industry_folio_count.csv': ['StandardDate'],
    '08_investor_transactions.csv': ['transaction_date'],
    '10_benchmark_indices.csv': ['date'],
    'dim_date_new.csv': ['Date'],
}

conn = sqlite3.connect(db_path)

for fname, date_cols in fixes.items():
    path = os.path.join(base, fname)
    df = pd.read_csv(path)
    for col in date_cols:
        df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')
    df.to_csv(path, index=False)
    tname = fname.replace('.csv', '')
    df.to_sql(tname, conn, if_exists='replace', index=False)
    print(f"Fixed date columns {date_cols} in {fname}")

conn.close()
print("\nAll date columns standardized to YYYY-MM-DD format.")
