-- Enable foreign keys
PRAGMA foreign_keys = ON;

-- Dimension Tables
CREATE TABLE IF NOT EXISTS dim_fund (
    amfi_code INTEGER PRIMARY KEY,
    fund_house TEXT,
    scheme_name TEXT,
    category TEXT,
    sub_category TEXT,
    plan TEXT,
    launch_date TEXT,
    benchmark TEXT,
    expense_ratio_pct REAL,
    exit_load_pct REAL,
    min_sip_amount INTEGER,
    min_lumpsum_amount INTEGER,
    fund_manager TEXT,
    risk_category TEXT,
    sebi_category_code TEXT
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_id TEXT PRIMARY KEY,
    year INTEGER,
    month INTEGER,
    quarter INTEGER,
    is_weekday INTEGER
);

-- Fact Tables
CREATE TABLE IF NOT EXISTS real_scheme (
    amfi_code INTEGER PRIMARY KEY,
    scheme_name TEXT NOT NULL,
    fund TEXT NOT NULL,
    category TEXT NOT NULL,
    isin_growth TEXT NOT NULL UNIQUE,
    is_benchmark INTEGER NOT NULL CHECK (is_benchmark IN (0, 1)),
    source_url TEXT NOT NULL,
    retrieved_on TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_real_single_benchmark ON real_scheme(is_benchmark) WHERE is_benchmark = 1;

CREATE TABLE IF NOT EXISTS fact_nav (
    amfi_code INTEGER NOT NULL,
    nav_date TEXT NOT NULL,
    nav REAL NOT NULL CHECK (nav > 0),
    daily_return REAL,
    source TEXT NOT NULL DEFAULT 'SIMULATED' CHECK (source IN ('REAL', 'SIMULATED')),
    simulated_code INTEGER GENERATED ALWAYS AS (CASE WHEN source = 'SIMULATED' THEN amfi_code END) VIRTUAL
        REFERENCES dim_fund(amfi_code),
    real_code INTEGER GENERATED ALWAYS AS (CASE WHEN source = 'REAL' THEN amfi_code END) VIRTUAL
        REFERENCES real_scheme(amfi_code),
    FOREIGN KEY (nav_date) REFERENCES dim_date(date_id),
    UNIQUE(amfi_code, nav_date, source)
);

CREATE TABLE IF NOT EXISTS fact_transactions (
    tx_id TEXT PRIMARY KEY, 
    investor_id TEXT,
    amfi_code INTEGER,
    transaction_type TEXT,
    amount REAL,
    city_tier TEXT,
    tx_date TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code),
    FOREIGN KEY (tx_date) REFERENCES dim_date(date_id)
);

CREATE TABLE IF NOT EXISTS fact_performance (
    amfi_code INTEGER PRIMARY KEY,
    return_1yr_pct REAL,
    return_3yr_pct REAL,
    return_5yr_pct REAL,
    benchmark_3yr_pct REAL,
    alpha REAL,
    beta REAL,
    sharpe_ratio REAL,
    sortino_ratio REAL,
    std_dev_ann_pct REAL,
    max_drawdown_pct REAL,
    aum_crore REAL,
    expense_ratio_pct REAL,
    morningstar_rating INTEGER,
    risk_grade TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE IF NOT EXISTS fact_portfolio (
    amfi_code INTEGER,
    stock_symbol TEXT,
    stock_name TEXT,
    sector TEXT,
    weight_pct REAL,
    market_value_cr REAL,
    current_price_inr REAL,
    portfolio_date TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE IF NOT EXISTS fact_aum (
    fund_house TEXT,
    aum_date TEXT,
    aum_lakh_crore REAL,
    aum_crore REAL,
    num_schemes INTEGER,
    source TEXT NOT NULL DEFAULT 'SANDBOX' CHECK (source IN ('AMFI', 'SANDBOX')),
    source_url TEXT,
    retrieved_on TEXT,
    FOREIGN KEY (aum_date) REFERENCES dim_date(date_id)
);

CREATE TABLE IF NOT EXISTS fact_sip_industry (
    month TEXT PRIMARY KEY,
    sip_inflow_crore REAL,
    active_sip_accounts_crore REAL,
    new_sip_accounts_lakh REAL,
    sip_aum_lakh_crore REAL,
    yoy_growth_pct REAL
);

CREATE TABLE IF NOT EXISTS fact_category_inflows (
    month TEXT,
    category TEXT,
    net_inflow_crore REAL
);

CREATE TABLE IF NOT EXISTS fact_benchmark (
    benchmark_date TEXT,
    index_name TEXT,
    close_value REAL,
    FOREIGN KEY (benchmark_date) REFERENCES dim_date(date_id)
);

CREATE TABLE IF NOT EXISTS real_active_window (
    amfi_code INTEGER NOT NULL REFERENCES real_scheme(amfi_code),
    window_start TEXT NOT NULL REFERENCES dim_date(date_id),
    window_end TEXT NOT NULL REFERENCES dim_date(date_id),
    fund_cagr REAL NOT NULL,
    benchmark_cagr REAL NOT NULL,
    excess_cagr REAL NOT NULL,
    tracking_peer_count INTEGER NOT NULL CHECK (tracking_peer_count BETWEEN 0 AND 4),
    tracking_band REAL CHECK (tracking_band >= 0),
    PRIMARY KEY (amfi_code, window_end)
);

CREATE TABLE IF NOT EXISTS real_sip_window (
    amfi_code INTEGER NOT NULL REFERENCES real_scheme(amfi_code),
    window_end TEXT NOT NULL REFERENCES dim_date(date_id),
    years INTEGER NOT NULL CHECK (years IN (3, 10)),
    sip_xirr REAL NOT NULL,
    PRIMARY KEY (amfi_code, window_end, years)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_fact_nav_date ON fact_nav(nav_date);
CREATE INDEX IF NOT EXISTS idx_fact_nav_amfi ON fact_nav(amfi_code);
CREATE INDEX IF NOT EXISTS idx_fact_nav_source_code_date ON fact_nav(source, amfi_code, nav_date);
CREATE INDEX IF NOT EXISTS idx_fact_trans_amfi ON fact_transactions(amfi_code);
CREATE INDEX IF NOT EXISTS idx_fact_trans_date ON fact_transactions(tx_date);
CREATE INDEX IF NOT EXISTS idx_fact_aum_date ON fact_aum(aum_date);
CREATE INDEX IF NOT EXISTS idx_fact_bench_date ON fact_benchmark(benchmark_date);
