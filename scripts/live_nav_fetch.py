import requests
import pandas as pd
import os
import time
from datetime import datetime
from pathlib import Path

# Anchor to the project root so the script works from any working directory
RAW_PATH = str(Path(__file__).resolve().parent.parent / "data" / "raw") + os.sep
BASE_URL = "https://api.mfapi.in/mf/"
START_DATE = datetime(2022, 1, 1)

# All 6 schemes to fetch.
# NAMES CORRECTED: verified against mfapi.in metadata (see data/processed/fund_code_audit.csv).
# The earlier labels (HDFC Top 100, SBI Bluechip, ...) did NOT match these AMFI codes.
SCHEMES = {
    "SBI_Small_Cap_Direct":        125497,
    "ABSL_Banking_PSU_Debt_IDCW":  119551,  # IDCW option: NAV drops on payouts, unsuitable for return maths
    "Axis_ELSS_Tax_Saver_Direct":  120503,
    "Nippon_Large_Cap_Direct":     118632,
    "HDFC_Money_Market_Direct":    119092,
    "quant_Mid_Cap_Direct":        120841,
}

def fetch_nav(scheme_code: int, scheme_name: str, retries: int = 3) -> pd.DataFrame | None:
    url = f"{BASE_URL}{scheme_code}"
    print(f"\nFetching: {scheme_name} (code: {scheme_code})")

    for attempt in range(1, retries + 1):
        try:
            # 10s timeout to avoid hanging
            response = requests.get(url, timeout=10)
            response.raise_for_status() 
            payload = response.json()
            break
        except requests.exceptions.RequestException as e:
            print(f"  [Attempt {attempt}/{retries} Failed] {e}")
            if attempt == retries:
                print(f"  [ERROR] Could not fetch {scheme_name} after {retries} attempts.")
                return None
            time.sleep(2) # Backoff before retry

    nav_records = payload.get("data", [])
    if not nav_records:
        print(f"  [WARN] No NAV data returned for {scheme_name}")
        return None

    # Load to DataFrame
    df = pd.DataFrame(nav_records)
    
    # Clean and filter dates
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df = df.dropna(subset=["date"])
    
    # Keep FULL history (back to ~2013): the Real Funds Lab needs it for 5Y/10Y CAGR, rolling returns and the
    # HDFC Money Market 2015 unit-break check. A 2022 cut-off here would silently overwrite that history.
    df = df.copy()
    
    # Convert date back to string format for consistency
    df["date"] = df["date"].dt.strftime("%d-%m-%Y")
    
    # Assign scheme code
    df["amfi_code"] = scheme_code
    
    # Official names from mfapi.in metadata: real_fund_lab.py and app.py classify funds and drop IDCW plans by name
    meta = payload.get("meta", {})
    df["fund_house"] = meta.get("fund_house", "")
    df["scheme_name"] = meta.get("scheme_name", scheme_name)
    
    # Column layout matches data/raw/live_fetched_all_schemes.csv
    df = df[["date", "nav", "amfi_code", "fund_house", "scheme_name"]]

    # Save individual fetched file
    filename = f"live_fetched_{scheme_code}.csv"
    df.to_csv(os.path.join(RAW_PATH, filename), index=False)
    print(f"  Saved {filename} | Rows: {len(df)} | Date Range: {df['date'].min()} to {df['date'].max()}")

    return df

def fetch_all_navs():
    all_frames = []

    for name, code in SCHEMES.items():
        df = fetch_nav(code, name)
        if df is not None:
            all_frames.append(df)
            
        # Rate limiting: polite 1 second delay between successful API calls
        time.sleep(1)

    if all_frames:
        combined = pd.concat(all_frames, ignore_index=True)
        # This is the file that real_fund_lab.py, validate_data_realism.py and app.py read
        out_file = os.path.join(RAW_PATH, "live_fetched_all_schemes.csv")
        combined.to_csv(out_file, index=False)
        print(f"\n[SUCCESS] All fetching complete! Combined file saved: {out_file} | Total rows: {len(combined)}")
        return combined

    print("\n[ERROR] No data fetched.")
    return None

if __name__ == "__main__":
    fetch_all_navs()