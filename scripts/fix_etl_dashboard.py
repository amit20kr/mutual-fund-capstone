# DEPRECATED — one-shot Day 2 script that added StandardDate columns in the OLD root DB.
# Canonical DB is data/db/bluestock_mf.db. Preserved for audit trail only.
import pandas as pd
import sqlite3
import os

db_path = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\bluestock_mf.db'
csv_dir = r'c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\data\processed'

files_to_fix = [
    '04_monthly_sip_inflows.csv',
    '05_category_inflows.csv',
    '06_industry_folio_count.csv'
]

conn = sqlite3.connect(db_path)

for file in files_to_fix:
    path = os.path.join(csv_dir, file)
    print(f"Processing {file}...")
    df = pd.read_csv(path)
    
    # Check if StandardDate already exists
    if 'StandardDate' not in df.columns:
        # Convert month string (e.g. 2024-04) to YYYY-MM-DD
        df['StandardDate'] = pd.to_datetime(df['month'] + '-01').dt.strftime('%Y-%m-%d')
        
        # Save back to CSV
        df.to_csv(path, index=False)
        print(f"  Added StandardDate to {file} (CSV)")
        
        # Table name in sqlite is usually the filename without the number and extension
        table_name = file.split('_', 1)[1].replace('.csv', '')
        
        # Write to SQLite
        try:
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            print(f"  Updated table '{table_name}' in SQLite database")
        except Exception as e:
            print(f"  Error updating SQLite table '{table_name}': {e}")
    else:
        print(f"  StandardDate already exists in {file}")

conn.close()
print("ETL fix complete.")
