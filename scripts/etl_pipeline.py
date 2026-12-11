import os
import logging
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, event, inspect
from data_contracts import SIP_REFERENCE, SIP_TOLERANCE_CRORE, reconcile_sip
from fetch_real_funds import SNAPSHOT, UNIVERSE
from real_fund_lab import adjust_unit_changes, load_real_navs, window_tables

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


# ---------------------------------------------------------
# 1. DATA CLEANING
# ---------------------------------------------------------
def clean_nav_history(df):
    frame = df.copy()
    frame["date"] = pd.to_datetime(frame["date"], format="mixed", dayfirst=True)
    frame = frame.loc[frame["nav"].gt(0)].drop_duplicates()
    if frame.duplicated(["amfi_code", "date"]).any():
        raise ValueError("Conflicting NAVs for the same simulated fund and date")

    parts = []
    for code, nav in frame.groupby("amfi_code"):
        series = nav.set_index("date")["nav"].sort_index()
        dates = pd.date_range(series.index.min(), series.index.max(), freq="B")
        if not dates.empty:
            filled = series.reindex(dates, method="ffill")
            parts.append(pd.DataFrame({
                "amfi_code": code, "date": dates, "nav": filled.to_numpy(),
                "daily_return": filled.pct_change().to_numpy(),
            }))
    if not parts:
        raise ValueError("No usable simulated NAV history")
    return pd.concat(parts, ignore_index=True)


# Fund-master benchmark names -> index_name keys used in 10_benchmark_indices.csv / fact_benchmark.
# compute_metrics.py and validate_data_realism.py look benchmarks up by these keys.
BENCHMARK_KEY_MAP = {
    'NIFTY 50 TRI': 'NIFTY50',
    'NIFTY 100 TRI': 'NIFTY100',
    'NIFTY 500 TRI': 'NIFTY500',
    'NIFTY Large Midcap 250 TRI': 'NIFTY500',
    'NIFTY Midcap 150 TRI': 'NIFTY_MIDCAP150',
    'NIFTY Midcap 50 TRI': 'NIFTY_MIDCAP150',
    'BSE 250 SmallCap TRI': 'BSE_SMALLCAP',
    'CRISIL Liquid Fund AI Index': 'CRISIL_LIQUID',
    'CRISIL Dynamic Gilt Index': 'CRISIL_GILT',
    'CRISIL Short Term Bond Index': 'CRISIL_GILT',
}

def clean_fund_master(df):
    logging.info("Cleaning Fund Master...")
    df.drop_duplicates(subset=['amfi_code'], inplace=True)
    df = df[(df['expense_ratio_pct'] >= 0.05) & (df['expense_ratio_pct'] <= 2.5)].copy()
    if 'risk_category' in df.columns:
        df['risk_category'] = df['risk_category'].str.title()
    if 'benchmark' in df.columns:
        unmapped = sorted(set(df['benchmark'].dropna()) - set(BENCHMARK_KEY_MAP) - set(BENCHMARK_KEY_MAP.values()))
        if unmapped:
            logging.warning(f"Benchmarks with no index series (kept as-is): {unmapped}")
        df['benchmark'] = df['benchmark'].replace(BENCHMARK_KEY_MAP)
    return df

def clean_investor_transactions(df):
    logging.info("Cleaning Investor Transactions...")
    if 'transaction_type' in df.columns:
        df['transaction_type'] = df['transaction_type'].str.title()
    # Raw file uses amount_inr / transaction_date
    amt_col = 'amount_inr' if 'amount_inr' in df.columns else 'amount'
    date_col = 'transaction_date' if 'transaction_date' in df.columns else 'date'
    if amt_col in df.columns:
        df = df[df[amt_col] > 0].copy()
    if 'city_tier' in df.columns:
        df = df[df['city_tier'].isin(['T30', 'B30'])].copy()
    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], format='mixed', dayfirst=True)
    return df

def clean_scheme_performance(df):
    logging.info("Cleaning Scheme Performance...")
    numeric_cols = ['return_1yr_pct', 'return_3yr_pct', 'return_5yr_pct', 'sharpe_ratio', 'alpha', 'beta', 'max_drawdown_pct']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    if 'max_drawdown_pct' in df.columns:
        df['max_drawdown_pct'] = -df['max_drawdown_pct'].abs()
    return df

TABLE_INPUTS = {
    "01_fund_master.csv": ("dim_fund", {}),
    "02_nav_history.csv": ("fact_nav", {"date": "nav_date"}),
    "03_aum_by_fund_house.csv": ("fact_aum", {"date": "aum_date"}),
    "04_monthly_sip_inflows.csv": ("fact_sip_industry", {}),
    "05_category_inflows.csv": ("fact_category_inflows", {}),
    "07_scheme_performance.csv": ("fact_performance", {}),
    "08_investor_transactions.csv": ("fact_transactions", {
        "transaction_date": "tx_date", "date": "tx_date",
        "amount_inr": "amount", "transaction_id": "tx_id",
    }),
    "09_portfolio_holdings.csv": ("fact_portfolio", {}),
    "10_benchmark_indices.csv": ("fact_benchmark", {"date": "benchmark_date"}),
}
CLEANERS = {
    "01_fund_master.csv": clean_fund_master,
    "02_nav_history.csv": clean_nav_history,
    "07_scheme_performance.csv": clean_scheme_performance,
    "08_investor_transactions.csv": clean_investor_transactions,
}
FOLIO_FILE = "06_industry_folio_count.csv"
SIP_FILE = "04_monthly_sip_inflows.csv"
AUM_REFERENCE = BASE_DIR / "data/reference/amfi_aum_2025_q4.csv"
DATE_COLUMNS = {
    "fact_nav": "nav_date", "fact_aum": "aum_date",
    "fact_transactions": "tx_date", "fact_benchmark": "benchmark_date",
}


def read_inputs():
    expected = [*(RAW_DIR / filename for filename in TABLE_INPUTS), RAW_DIR / FOLIO_FILE,
                SNAPSHOT, UNIVERSE, SIP_REFERENCE, AUM_REFERENCE]
    missing = [str(path) for path in expected if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing required inputs: " + ", ".join(missing))
    difference = reconcile_sip(RAW_DIR / SIP_FILE)["difference_crore"].abs()
    if difference.gt(SIP_TOLERANCE_CRORE).any():
        raise ValueError("Monthly SIP contributions differ from the frozen AMFI reference")
    frames = {}
    for filename in (*TABLE_INPUTS, FOLIO_FILE):
        frame = pd.read_csv(RAW_DIR / filename).dropna(how="all")
        if filename in CLEANERS:
            frame = CLEANERS[filename](frame)
        if frame.empty:
            raise ValueError(f"Required input is empty after cleaning: {filename}")
        frames[filename] = frame
    return frames


def connect_writer(path):
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    return engine


def prepare_tables(frames):
    tables = {}
    for filename, (table, aliases) in TABLE_INPUTS.items():
        frame = frames[filename].rename(columns=aliases)
        if table in DATE_COLUMNS:
            column = DATE_COLUMNS[table]
            dates = pd.to_datetime(frame[column])
            if dates.isna().any():
                raise ValueError(f"{filename} has a missing required date")
            frame[column] = dates.dt.strftime("%Y-%m-%d")
        if table == "fact_transactions" and "tx_id" not in frame:
            frame["tx_id"] = [f"TX{i:06d}" for i in range(1, len(frame) + 1)]
        tables[table] = frame
    return tables


def load_database(path, tables, nav, aum):
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    starts = [tables[table][column].min() for table, column in DATE_COLUMNS.items()]
    ends = [tables[table][column].max() for table, column in DATE_COLUMNS.items()]
    dates = pd.date_range(min(*starts, nav.date.min().date().isoformat(), aum.aum_date.min()),
                          max(*ends, nav.date.max().date().isoformat(), aum.aum_date.max()), freq="D")
    dim_date = pd.DataFrame({
        "date_id": dates.strftime("%Y-%m-%d"), "year": dates.year, "month": dates.month,
        "quarter": dates.quarter, "is_weekday": (dates.weekday < 5).astype(int),
    })
    engine = connect_writer(path)
    try:
        with engine.begin() as connection:
            dim_date.to_sql("dim_date", connection, if_exists="append", index=False)
            for table, frame in tables.items():
                columns = {col["name"] for col in inspect(connection).get_columns(table)}
                frame[[name for name in frame.columns if name in columns]].to_sql(
                    table, connection, if_exists="append", index=False
                )
                logging.info("Loaded %s: %s rows", table, len(frame))
        add_real_tables(engine, nav, aum)
        with engine.connect() as connection:
            if connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall():
                raise ValueError("Candidate database failed foreign_key_check")
            if connection.exec_driver_sql("PRAGMA integrity_check").scalar() != "ok":
                raise ValueError("Candidate database failed integrity_check")
    finally:
        engine.dispose()


def add_real_tables(engine, nav, aum):
    schemes = nav[["amfi_code", "scheme_name", "fund", "category", "isin_growth",
                   "is_benchmark", "source_url", "retrieved_on"]].drop_duplicates("amfi_code")
    nav = nav.sort_values(["amfi_code", "date"]).copy()
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
    active, sip = window_tables(nav)
    nav["nav_date"] = nav["date"].dt.strftime("%Y-%m-%d")
    nav["source"] = "REAL"
    aum["source"] = "AMFI"
    with engine.begin() as connection:
        schemes.to_sql("real_scheme", connection, if_exists="append", index=False)
        nav[["amfi_code", "nav_date", "nav", "daily_return", "source"]].to_sql(
            "fact_nav", connection, if_exists="append", index=False
        )
        aum.to_sql("fact_aum", connection, if_exists="append", index=False)
        active.to_sql("real_active_window", connection, if_exists="append", index=False)
        sip.to_sql("real_sip_window", connection, if_exists="append", index=False)

def run_pipeline():
    frames = read_inputs()
    tables = prepare_tables(frames)
    real_nav, _ = adjust_unit_changes(load_real_navs())
    aum = pd.read_csv(AUM_REFERENCE).rename(columns={"quarter_end": "aum_date"})
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DB_PATH.parent, prefix=".etl-") as directory:
        stage = Path(directory)
        database = stage / DB_PATH.name
        for filename, frame in frames.items():
            frame.to_csv(stage / filename, index=False)
        load_database(database, tables, real_nav, aum)
        os.replace(database, DB_PATH)
        for filename in frames:
            os.replace(stage / filename, PROCESSED_DIR / filename)
    logging.info("ETL completed: published a checked database and updated processed inputs.")


if __name__ == "__main__":
    run_pipeline()
