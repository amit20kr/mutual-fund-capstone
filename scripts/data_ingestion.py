import pandas as pd
import os

RAW_PATH = "data/raw/"
PROCESSED_PATH = "data/processed/"

# ─────────────────────────────────────────────
# STEP 1: Load all 10 CSVs and print diagnostics
# ─────────────────────────────────────────────

def load_all_csvs(path=RAW_PATH):
    csv_files = sorted([f for f in os.listdir(path) if f.endswith(".csv")])
    dataframes = {}
    anomalies = {}

    for file in csv_files:
        filepath = os.path.join(path, file)
        df = pd.read_csv(filepath)
        key = file.replace(".csv", "")
        dataframes[key] = df

        print(f"\n{'='*55}")
        print(f"FILE     : {file}")
        print(f"SHAPE    : {df.shape}")
        print(f"DTYPES   :\n{df.dtypes}")
        print(f"HEAD     :\n{df.head(3)}")

        # Anomaly detection
        null_summary = df.isnull().sum()
        nulls = null_summary[null_summary > 0]
        dupe_count = df.duplicated().sum()

        if not nulls.empty or dupe_count > 0:
            anomalies[file] = {
                "null_columns": nulls.to_dict(),
                "duplicate_rows": dupe_count
            }
            print(f"[WARN] ANOMALIES: {anomalies[file]}")

    return dataframes, anomalies


# ─────────────────────────────────────────────
# STEP 2: Explore fund_master
# ─────────────────────────────────────────────

def explore_fund_master(df):
    """
    Expects a DataFrame named fund_master (or similar).
    Adjust column names based on your actual dataset.
    """
    print("\n" + "="*55)
    print("FUND MASTER EXPLORATION")
    print("="*55)

    # Adjust these column names to match your actual CSV headers
    cols_to_explore = {
        "Fund Houses":      "fund_house",
        "Categories":       "category",
        "Sub-categories":   "sub_category",
        "Risk Grades":      "risk_category",
    }

    for label, col in cols_to_explore.items():
        if col in df.columns:
            unique_vals = df[col].unique()
            print(f"\n{label} ({len(unique_vals)} unique):")
            print(unique_vals)
        else:
            print(f"\n[WARN] Column '{col}' not found. Available: {list(df.columns)}")

    print(f"\nSample AMFI Scheme Code: {df['amfi_code'].iloc[0] if 'amfi_code' in df.columns else 'N/A'}")
    print("AMFI codes are 6-digit identifiers assigned by SEBI to each mutual fund scheme.")


# ─────────────────────────────────────────────
# STEP 3: Validate AMFI codes
# ─────────────────────────────────────────────

def validate_amfi_codes(fund_master_df, nav_history_df):
    print("\n" + "="*55)
    print("AMFI CODE VALIDATION")
    print("="*55)

    master_codes = set(fund_master_df["amfi_code"].astype(str))
    history_codes = set(nav_history_df["amfi_code"].astype(str))

    missing_in_history = master_codes - history_codes
    extra_in_history = history_codes - master_codes

    print(f"Codes in fund_master  : {len(master_codes)}")
    print(f"Codes in nav_history  : {len(history_codes)}")
    print(f"Missing from history  : {len(missing_in_history)}")
    print(f"Extra in history      : {len(extra_in_history)}")

    # Data quality summary
    quality_summary = pd.DataFrame({
        "Check": [
            "Total fund_master codes",
            "Total nav_history codes",
            "Codes missing from nav_history",
            "Codes in nav_history not in fund_master"
        ],
        "Count": [
            len(master_codes),
            len(history_codes),
            len(missing_in_history),
            len(extra_in_history)
        ]
    })

    print("\nData Quality Summary:")
    print(quality_summary.to_string(index=False))

    # Save quality summary
    quality_summary.to_csv(
        os.path.join(PROCESSED_PATH, "data_quality_summary.csv"), index=False
    )
    print("\nSaved: data/processed/data_quality_summary.csv")

    return missing_in_history


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Load all datasets
    dfs, anomalies = load_all_csvs()

    # Print anomaly log
    if anomalies:
        print("\n\n[ANOMALY LOG]")
        for fname, issues in anomalies.items():
            print(f"{fname}: {issues}")

    # Explore fund master
    if "01_fund_master" in dfs:
        explore_fund_master(dfs["01_fund_master"])
    else:
        print("\n[NOTE] 01_fund_master not found.")

    # Validate AMFI codes
    if "01_fund_master" in dfs and "02_nav_history" in dfs:
        validate_amfi_codes(dfs["01_fund_master"], dfs["02_nav_history"])