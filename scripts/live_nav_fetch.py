import requests
import pandas as pd
import os
import time
from datetime import datetime

RAW_PATH = "data/raw/"
BASE_URL = "https://api.mfapi.in/mf/"
START_DATE = datetime(2022, 1, 1)

# All 6 schemes to fetch
SCHEMES = {
    "HDFC_Top_100_Direct": 125497,
    "SBI_Bluechip":        119551,
    "ICICI_Bluechip":      120503,
    "Nippon_Large_Cap":    118632,
    "Axis_Bluechip":       119092,
    "Kotak_Bluechip":      120841,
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
    
    # Filter to Project scope: Jan 2022 to present
    df = df[df["date"] >= START_DATE].copy()
    
    # Convert date back to string format for consistency
    df["date"] = df["date"].dt.strftime("%d-%m-%Y")
    
    # Assign scheme code
    df["amfi_code"] = scheme_code
    
    # Reorder columns to match Day 2 requirements: amfi_code, date, nav
    df = df[["amfi_code", "date", "nav"]]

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
        out_file = os.path.join(RAW_PATH, f"live_fetched_all_6_schemes.csv")
        combined.to_csv(out_file, index=False)
        print(f"\n[SUCCESS] All fetching complete! Combined file saved: {out_file} | Total rows: {len(combined)}")
        return combined

    print("\n[ERROR] No data fetched.")
    return None

if __name__ == "__main__":
    fetch_all_navs()