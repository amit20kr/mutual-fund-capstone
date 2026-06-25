import pandas as pd
import numpy as np
import os
import glob
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')

os.makedirs(PROCESSED_DIR, exist_ok=True)

def clean_nav_history(df):
    logging.info("Cleaning NAV History...")
    # Parse dates
    df['date'] = pd.to_datetime(df['date'], format='mixed', dayfirst=True)
    # Filter NAV > 0
    df = df[df['nav'] > 0].copy()
    # Sort
    df.sort_values(by=['amfi_code', 'date'], inplace=True)
    
    # Reindex to business days and forward-fill missing NAVs
    def reindex_group(group):
        group = group.set_index('date')
        if not group.empty:
            full_idx = pd.date_range(start=group.index.min(), end=group.index.max(), freq='B')
            group = group.reindex(full_idx)
            group['amfi_code'] = group['amfi_code'].ffill()
            group['nav'] = group['nav'].ffill()
        return group.reset_index().rename(columns={'index': 'date'})

    df = df.groupby('amfi_code').apply(reindex_group).reset_index(drop=True)
    
    # Remove duplicates
    df.drop_duplicates(subset=['amfi_code', 'date'], inplace=True)
    
    # Calculate daily_return_pct
    df['daily_return_pct'] = df.groupby('amfi_code')['nav'].pct_change() * 100
    return df

def clean_fund_master(df):
    logging.info("Cleaning Fund Master...")
    # Ensure uniqueness
    df.drop_duplicates(subset=['amfi_code'], inplace=True)
    # Range check for expense ratio
    df = df[(df['expense_ratio_pct'] >= 0.05) & (df['expense_ratio_pct'] <= 2.5)].copy()
    # Risk category casing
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
    # Numeric validation for returns
    numeric_cols = ['1y_return', '3y_return', '5y_return', 'sharpe_ratio', 'alpha', 'beta', 'max_drawdown']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    if 'max_drawdown' in df.columns:
        # Standardize sign: Make it negative if it's currently stored as positive (it's a loss)
        df['max_drawdown'] = -df['max_drawdown'].abs()
        
    return df

def clean_generic(df, filename):
    logging.info(f"Generic cleaning for {filename}...")
    df.dropna(how='all', inplace=True)
    return df

def main():
    file_mapping = {
        '01_fund_master.csv': clean_fund_master,
        '02_nav_history.csv': clean_nav_history,
        '07_scheme_performance.csv': clean_scheme_performance,
        '08_investor_transactions.csv': clean_investor_transactions
    }
    
    # Process known files
    for filename, clean_func in file_mapping.items():
        filepath = os.path.join(RAW_DIR, filename)
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath)
                df = clean_func(df)
                out_path = os.path.join(PROCESSED_DIR, filename)
                df.to_csv(out_path, index=False)
                logging.info(f"Saved cleaned {filename} to {PROCESSED_DIR}")
            except Exception as e:
                logging.error(f"Error processing {filename}: {e}")
        else:
            logging.warning(f"File {filename} not found in {RAW_DIR}")
            
    # Process other generic files
    for filepath in glob.glob(os.path.join(RAW_DIR, '*.csv')):
        filename = os.path.basename(filepath)
        if filename not in file_mapping and not filename.startswith('live_fetched_'):
            try:
                df = pd.read_csv(filepath)
                df = clean_generic(df, filename)
                out_path = os.path.join(PROCESSED_DIR, filename)
                df.to_csv(out_path, index=False)
                logging.info(f"Saved cleaned {filename} to {PROCESSED_DIR}")
            except Exception as e:
                logging.error(f"Error processing generic file {filename}: {e}")

if __name__ == "__main__":
    main()
