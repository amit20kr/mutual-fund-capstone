# DEPRECATED — one-shot Day 2 fix that mapped benchmark strings in the OLD root DB.
# Canonical DB is data/db/bluestock_mf.db. Preserved for audit trail only.
import pandas as pd
import sqlite3
import os

db_path = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\bluestock_mf.db'
csv_path = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\data\processed\01_fund_master.csv'

conn = sqlite3.connect(db_path)

print("Reading fund_master...")
df = pd.read_csv(csv_path)

mapping = {
    'NIFTY 50 TRI': 'NIFTY50',
    'NIFTY 100 TRI': 'NIFTY100',
    'NIFTY Midcap 150 TRI': 'NIFTY_MIDCAP150',
    'NIFTY Midcap 50 TRI': 'NIFTY_MIDCAP150',
    'BSE 250 SmallCap TRI': 'BSE_SMALLCAP',
    'NIFTY 500 TRI': 'NIFTY500',
    'NIFTY Large Midcap 250 TRI': 'NIFTY500',
    'CRISIL Liquid Fund AI Index': 'CRISIL_LIQUID',
    'CRISIL Dynamic Gilt Index': 'CRISIL_GILT',
    'CRISIL Short Term Bond Index': 'CRISIL_GILT'
}

df['benchmark'] = df['benchmark'].map(mapping).fillna(df['benchmark'])

df.to_csv(csv_path, index=False)
print("Updated 01_fund_master.csv")

try:
    df.to_sql('fund_master', conn, if_exists='replace', index=False)
    print("Updated table 'fund_master' in SQLite database")
except Exception as e:
    print(f"Error updating SQLite table: {e}")

conn.close()
print("Benchmark string mapping complete.")
