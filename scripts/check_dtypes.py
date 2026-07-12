import pandas as pd
import os

base = 'data/processed'
tables = {
    '01_fund_master': '01_fund_master.csv',
    '02_nav_history': '02_nav_history.csv',
    '03_aum_by_fund_house': '03_aum_by_fund_house.csv',
    '04_monthly_sip_inflows': '04_monthly_sip_inflows.csv',
    '05_category_inflows': '05_category_inflows.csv',
    '06_industry_folio_count': '06_industry_folio_count.csv',
    '08_investor_transactions': '08_investor_transactions.csv',
    '10_benchmark_indices': '10_benchmark_indices.csv',
    'dim_date_new': 'dim_date_new.csv',
}

for tname, fname in tables.items():
    df = pd.read_csv(os.path.join(base, fname), nrows=5)
    print(f"\n=== {tname} ===")
    print(df.dtypes.to_string())
