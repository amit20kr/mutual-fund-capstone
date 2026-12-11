from contextlib import closing
from datetime import datetime
from pathlib import Path
import shutil
import sqlite3
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest
from sqlalchemy.exc import IntegrityError

import compute_metrics
import etl_pipeline
import fetch_real_funds
from data_contracts import SIP_TOLERANCE_CRORE, annualized_return, reconcile_sip
from real_fund_lab import adjust_unit_changes, load_real_navs

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/db/mf_analytics.db"


def test_all_48_amfi_months_and_growth():
    path = ROOT / "data/raw/04_monthly_sip_inflows.csv"
    matched = reconcile_sip(path)
    assert len(matched) == 48
    assert matched["difference_crore"].abs().le(SIP_TOLERANCE_CRORE).all()
    raw = pd.read_csv(path).sort_values("month")
    expected_yoy = raw["sip_inflow_crore"].pct_change(12).mul(100).round(2)
    pd.testing.assert_series_equal(raw["yoy_growth_pct"], expected_yoy, check_names=False)


def test_cagr_requires_full_horizon_and_allows_inception():
    prices = pd.Series([100.0, 150.0], index=pd.to_datetime(["2022-01-03", "2026-05-29"]))
    assert np.isnan(annualized_return(prices, 5))
    assert annualized_return(prices) == pytest.approx(1.5 ** (365.25 / 1607) - 1)


def test_simulated_nav_returns_are_decimal_fractions():
    frame = pd.DataFrame({"amfi_code": [1, 1], "date": ["2024-01-08", "2024-01-09"], "nav": [100, 101]})
    cleaned = etl_pipeline.clean_nav_history(frame)
    assert cleaned["daily_return"].isna().iloc[0]
    assert cleaned["daily_return"].iloc[1] == pytest.approx(0.01)
    assert "daily_return_pct" not in cleaned


def test_metrics_writes_complete_scorecard_with_strict_reconciliation(tmp_path, monkeypatch):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    for name in ("01_fund_master.csv", "02_nav_history.csv", "10_benchmark_indices.csv"):
        shutil.copyfile(ROOT / "data/processed" / name, inputs / name)
    output = tmp_path / "scorecards"
    monkeypatch.setattr(compute_metrics, "DATA_DIR", inputs)
    monkeypatch.setattr(compute_metrics, "PERF_DIR", output)
    score = compute_metrics.run_metrics()
    exported = pd.read_csv(output / "fund_scorecard.csv")
    assert len(exported) == 40
    assert exported["amfi_code"].is_unique
    assert exported["cagr_5y"].isna().all()
    assert exported["cagr_since_inception"].notna().all()
    compute_metrics.reconcile_scorecard(score, exported)
    with pytest.raises(AssertionError):
        compute_metrics.reconcile_scorecard(score, exported.iloc[:-1])
    returns = pd.read_csv(inputs / "returns_computed.csv")
    assert len(returns) == 45_960
    assert list(returns.columns) == ["date", "amfi_code", "daily_return"]


def test_shipped_database_integrity_and_foreign_keys():
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_warehouse_counts_and_all_ten_analytical_queries():
    eligible, _ = adjust_unit_changes(load_real_navs())
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as connection:
        counts = connection.execute(
            "SELECT source, COUNT(*), COUNT(DISTINCT amfi_code) FROM fact_nav GROUP BY source"
        ).fetchall()
        assert counts == [("REAL", len(eligible), eligible["amfi_code"].nunique()), ("SIMULATED", 46_000, 40)]
        assert connection.execute("SELECT COUNT(*) FROM real_scheme WHERE is_benchmark=1").fetchone() == (1,)
        assert connection.execute("SELECT COUNT(*) FROM fact_transactions").fetchone() == (32_778,)
        assert connection.execute("SELECT COUNT(*) FROM fact_aum WHERE source='AMFI'").fetchone() == (51,)
        sql = (ROOT / "sql/queries.sql").read_text(encoding="utf-8")
        results = [connection.execute(s).fetchall() for s in sql.split(";") if s.strip()]
        assert len(results) == 10 and all(results)
        assert len(results[4]) == 48


def test_missing_raw_file_preserves_previous_database(tmp_path, monkeypatch):
    target = tmp_path / "good.db"
    with closing(sqlite3.connect(target)) as connection:
        connection.execute("CREATE TABLE previous_build(ready)")
    original = target.read_bytes()
    monkeypatch.setattr(etl_pipeline, "DB_PATH", target)
    monkeypatch.setattr(etl_pipeline, "RAW_DIR", tmp_path / "empty")
    monkeypatch.setattr(etl_pipeline, "PROCESSED_DIR", tmp_path / "processed")
    with pytest.raises(FileNotFoundError, match="02_nav_history.csv"):
        etl_pipeline.run_pipeline()
    assert target.read_bytes() == original
    assert not etl_pipeline.PROCESSED_DIR.exists()


def test_writer_enforces_real_and_simulated_identity_constraints(tmp_path):
    staged = tmp_path / "candidate.db"
    with closing(sqlite3.connect(staged)) as connection:
        connection.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        connection.execute("INSERT INTO dim_date(date_id) VALUES ('2025-12-31')")
        connection.commit()
    engine = etl_pipeline.connect_writer(staged)
    try:
        for source in ("REAL", "SIMULATED"):
            with engine.begin() as connection:
                assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
                with pytest.raises(IntegrityError, match="FOREIGN KEY"):
                    connection.exec_driver_sql(
                        "INSERT INTO fact_nav(amfi_code, nav_date, nav, source) VALUES (1, '2025-12-31', 100, ?)",
                        (source,),
                    )
    finally:
        engine.dispose()


def test_wrong_plan_preserves_snapshot_and_benchmark(tmp_path, monkeypatch):
    roster = fetch_real_funds.read_universe().iloc[[0, -1]]
    manifest = tmp_path / "universe.csv"
    roster.to_csv(manifest, index=False)
    snapshot = tmp_path / "snapshot.csv"
    roster[["amfi_code"]].to_csv(snapshot, index=False)
    original = snapshot.read_bytes()
    dates = pd.date_range(end=datetime.now(ZoneInfo("Asia/Kolkata")).date(), periods=750)
    history = [{"date": date.strftime("%d-%m-%Y"), "nav": 100} for date in dates]

    def fixture(_, scheme):
        name = scheme.scheme_name.replace("Direct", "Regular") if scheme.is_benchmark else scheme.scheme_name
        return {"meta": {"scheme_name": name, "scheme_code": scheme.amfi_code,
                         "isin_growth": scheme.isin_growth}, "data": history}

    monkeypatch.setattr(fetch_real_funds, "request_history", fixture)
    monkeypatch.setattr(fetch_real_funds.time, "sleep", lambda _: None)
    with pytest.raises(ValueError, match="failed validation"):
        fetch_real_funds.refresh(manifest, snapshot)
    assert snapshot.read_bytes() == original


def test_unexplained_unit_break_is_quarantined():
    frame = pd.DataFrame({"amfi_code": [1, 1, 1], "date": pd.date_range("2025-01-01", periods=3),
                          "nav": [100.0, 20.0, 20.2]})
    retained, log = adjust_unit_changes(frame)
    assert retained["nav"].tolist() == [20.0, 20.2]
    assert len(log) == 1 and log.iloc[0]["nav_ratio"] == pytest.approx(0.2)
