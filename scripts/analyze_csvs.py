import pandas as pd
import numpy as np

data_dir = r"c:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\data\processed"

print("--- SIP Continuity ---")
sip = pd.read_csv(f"{data_dir}/sip_continuity.csv")
print(f"Count: {len(sip)}")
print(f"Mean avg_gap_days: {sip['avg_gap_days'].mean():.2f}")
print(f"Min avg_gap_days: {sip['avg_gap_days'].min():.2f}")
print(f"Max avg_gap_days: {sip['avg_gap_days'].max():.2f}")

print("\n--- Sector HHI ---")
hhi = pd.read_csv(f"{data_dir}/sector_hhi.csv")
print(f"Count: {len(hhi)}")
print(f"Mean HHI: {hhi['HHI'].mean():.4f}")
print(f"Min HHI: {hhi['HHI'].min():.4f}")
print(f"Max HHI: {hhi['HHI'].max():.4f}")

print("\n--- VaR / CVaR ---")
var = pd.read_csv(f"{data_dir}/var_cvar_report.csv")
var_sorted = var.sort_values('VaR_95')
print("Top 3 Most Negative (Highest Risk):")
for _, r in var_sorted.head(3).iterrows():
    print(f"  {r['scheme_name'][:30]}: {r['VaR_95']:.4f}")
print("Top 3 Least Negative (Lowest Risk):")
for _, r in var_sorted.tail(3).iterrows():
    print(f"  {r['scheme_name'][:30]}: {r['VaR_95']:.4f}")

print("\n--- Rolling Sharpe ---")
rs = pd.read_csv(f"{data_dir}/rolling_sharpe_90d.csv")
print(f"Columns: {rs.columns.tolist()}")
print(f"Date range: {rs['date'].min()} to {rs['date'].max()}")
for col in rs.columns[1:]:
    print(f"  {col} max: {rs[col].max():.2f}, min: {rs[col].min():.2f}")

