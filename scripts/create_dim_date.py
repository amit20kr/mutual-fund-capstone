# DEPRECATED — one-shot Day 2 helper that wrote dim_date_new into the OLD root DB.
# Canonical DB is data/db/bluestock_mf.db. Preserved for audit trail only.
import pandas as pd
import sqlite3
import os

db_path = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\bluestock_mf.db'
csv_path = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\data\processed\dim_date_new.csv'

# Generate date range from Jan 1, 2022 to Dec 31, 2026
date_range = pd.date_range(start='2022-01-01', end='2026-12-31')

df = pd.DataFrame({'Date': date_range})
df['Date'] = df['Date'].dt.strftime('%Y-%m-%d')
df['day'] = date_range.day
df['month'] = date_range.month
df['year'] = date_range.year
df['day_name'] = date_range.day_name()
df['month_name'] = date_range.month_name()
df['is_weekend'] = date_range.dayofweek.isin([5, 6]).astype(int)
df['quarter'] = date_range.quarter

# Save to CSV
df.to_csv(csv_path, index=False)
print(f"Created {csv_path}")

# Save to SQLite
conn = sqlite3.connect(db_path)
try:
    df.to_sql('dim_date_new', conn, if_exists='replace', index=False)
    print("Updated table 'dim_date_new' in SQLite database")
except Exception as e:
    print(f"Error updating SQLite table: {e}")
conn.close()
