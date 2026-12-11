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
from real_fund_lab import SIP_AMOUNT, adjust_unit_changes, load_real_navs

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
    corrections = pd.read_csv(ROOT / "data/reference/sip_correction_log.csv").set_index("month")
    assert len(corrections) == 8 and corrections.index.is_unique
    assert corrections.sip_inflow_crore_before.ne(corrections.sip_inflow_crore_after).all()
    current = raw.set_index("month")["sip_inflow_crore"]
    pd.testing.assert_series_equal(current.loc[corrections.index], corrections.sip_inflow_crore_after, check_names=False)
    baseline = current.copy()
    baseline.loc[corrections.index] = corrections.sip_inflow_crore_before
    assert baseline.eq(current).sum() == 40


def test_cagr_requires_full_horizon_and_allows_sample_start():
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
    assert exported["cagr_since_sample_start"].notna().all()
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


@pytest.mark.parametrize("override", [False, True])
def test_wrong_plan_preserves_snapshot_and_benchmark(tmp_path, monkeypatch, override):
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
        fetch_real_funds.refresh(manifest, snapshot, allow_restatement=override,
                                restatement_reason="Reviewed source revision" if override else None)
    assert snapshot.read_bytes() == original


def test_unexplained_unit_break_is_quarantined():
    frame = pd.DataFrame({"amfi_code": [1, 1, 1], "date": pd.date_range("2025-01-01", periods=3),
                          "nav": [100.0, 20.0, 20.2]})
    retained, log = adjust_unit_changes(frame)
    assert retained["nav"].tolist() == [20.0, 20.2]
    assert len(log) == 1 and log.iloc[0]["nav_ratio"] == pytest.approx(0.2)


def read_queries(connection):
    statements = (ROOT / "sql/queries.sql").read_text(encoding="utf-8").split(";")
    return [pd.read_sql_query(statement, connection) for statement in statements if statement.strip()]


def test_frozen_demo_and_resume_numbers_are_pinned():
    """A reviewed new snapshot requires deliberately updating these claim contracts."""
    assert SIP_AMOUNT == 10_000
    raw = pd.read_csv(ROOT / "data/raw/real_funds_nav.csv")
    assert (raw.amfi_code.nunique(), len(raw)) == (21, 68_979)
    assert set(raw.retrieved_on) == {"2026-12-11"}
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM real_scheme WHERE category <> 'Index'").fetchone() == (16,)
        assert connection.execute("SELECT COUNT(*) FROM fact_nav WHERE source='REAL'").fetchone() == (68_979,)
        assert connection.execute("SELECT COUNT(*) FROM real_active_window").fetchone() == (1_824,)
        counts = connection.execute(
            "SELECT years, COUNT(*) FROM real_sip_window JOIN real_scheme USING(amfi_code) "
            "WHERE category <> 'Index' GROUP BY years ORDER BY years"
        ).fetchall()
        assert counts == [(3, 1_824), (10, 464)]
        results = read_queries(connection)
    years, windows, sip, samples = results[:4]
    assert years.fund_windows.sum() == 456 and years.endpoints.sum() == 114
    assert set(windows.category) == {"Large cap"} and windows.fund.nunique() == 4
    assert len(sip) == 928 and sip.amfi_code.nunique() == 16
    assert set(samples.endpoints) == {29} and set(samples.fund_windows) == {116}
    assert len(samples) == 8
    assert set(samples.first_end) == {"2024-07-31"} and set(samples.last_end) == {"2026-11-30"}
    assert results[8].iloc[0].fund_houses == 51
    assert results[8].iloc[0].top_5_share_pct == pytest.approx(55.8489002, abs=1e-6)
    assert results[8].iloc[0].sourced_total_crore == pytest.approx(8_100_941.1183, abs=1e-4)
    assert results[5].contribution_crore.tolist() == [149437.0, 183741.0, 268323.0, 334980.0]
    assert windows.outcome.value_counts().to_dict() == {"N/A": 360, "Ahead": 96}


def test_sip_comparison_pairs_every_scheme_and_endpoint():
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as connection:
        sip = read_queries(connection)[2]
    three, ten = (sip.loc[sip.years.eq(years)].set_index(["amfi_code", "window_end"]).sort_index() for years in (3, 10))
    pd.testing.assert_index_equal(three.index, ten.index)
    assert three.groupby("category").size().to_dict() == ten.groupby("category").size().to_dict()
    assert three.index.is_unique and ten.index.is_unique


def test_tracking_band_reconciles_to_four_same_window_index_funds():
    raw = pd.read_csv(ROOT / "data/raw/real_funds_nav.csv")
    prices = raw.pivot(index="date", columns="amfi_code", values="nav")
    peers = [118741, 119063, 119827, 149373]
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as connection:
        rows = read_queries(connection)[1]
    for window in rows.itertuples(index=False):
        pair = prices.loc[[window.window_start, window.window_end], peers].dropna(axis=1)
        assert window.tracking_peer_count == len(pair.columns)
        if len(pair.columns) < 4:
            assert np.isnan(window.tracking_band) and window.outcome == "N/A"
            continue
        elapsed = (pd.Timestamp(window.window_end) - pd.Timestamp(window.window_start)).days
        expected = ((pair.iloc[1] / pair.iloc[0]) ** (365.25 / elapsed) - 1 - window.benchmark_cagr).abs().max()
        assert window.tracking_band == pytest.approx(expected, abs=1e-12)
        outcome = "Tie" if abs(window.excess_cagr) <= expected else ("Ahead" if window.excess_cagr > 0 else "Behind")
        assert window.outcome == outcome
    assert rows.loc[rows.tracking_band.notna(), "window_end"].min() == "2024-12-31"


def test_tracking_ties_include_boundaries_and_exclude_missing_bands():
    statements = (ROOT / "sql/queries.sql").read_text(encoding="utf-8").split(";")
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute("CREATE TABLE real_scheme(amfi_code, fund, category)")
        connection.execute("INSERT INTO real_scheme VALUES (1, 'Fixture', 'Large cap')")
        connection.execute("CREATE TABLE real_active_window(amfi_code, window_start, window_end, "
                           "fund_cagr, benchmark_cagr, excess_cagr, tracking_peer_count, tracking_band)")
        for month, excess in enumerate([-0.003, -0.002, 0, 0.002, 0.003, 0.003], 1):
            band, peers = (0.002, 4) if month < 6 else (None, 3)
            connection.execute("INSERT INTO real_active_window VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               (1, f"2020-{month:02}-01", f"2023-{month:02}-01", 0.1 + excess,
                                0.1, excess, peers, band))
        detail = pd.read_sql_query(statements[1], connection)
        summary = pd.read_sql_query(statements[0], connection).iloc[0]
    assert detail.outcome.tolist() == ["Behind", "Tie", "Tie", "Tie", "Ahead", "N/A"]
    assert summary.band_eligible_windows == 5
    assert [summary.share_ahead, summary.share_tied, summary.share_behind] == pytest.approx([0.2, 0.6, 0.2])


def test_shorter_provider_histories_preserved_unless_explicitly_restated(tmp_path, monkeypatch):
    roster = fetch_real_funds.read_universe().iloc[[0, -1]]
    manifest, snapshot = tmp_path / "universe.csv", tmp_path / "snapshot.csv"
    roster.to_csv(manifest, index=False)
    dates = pd.date_range(end=datetime.now(ZoneInfo("Asia/Kolkata")).date(), periods=1000)
    original_frame = pd.concat([
        pd.DataFrame({"amfi_code": code, "date": dates.strftime("%Y-%m-%d"), "nav": 100,
                      "retrieved_on": dates[-1].date().isoformat()}) for code in roster.amfi_code
    ], ignore_index=True)
    original_frame.to_csv(snapshot, index=False)
    original = snapshot.read_bytes()

    def fixture(_, scheme):
        return {"meta": {"scheme_name": scheme.scheme_name, "scheme_code": scheme.amfi_code,
                         "isin_growth": scheme.isin_growth},
                "data": [{"date": date.strftime("%d-%m-%Y"), "nav": 100} for date in dates[-750:]]}

    monkeypatch.setattr(fetch_real_funds, "request_history", fixture)
    monkeypatch.setattr(fetch_real_funds.time, "sleep", lambda _: None)
    with pytest.raises(ValueError, match="History coverage regressed"):
        fetch_real_funds.refresh(manifest, snapshot)
    assert snapshot.read_bytes() == original and len(pd.read_csv(snapshot)) == 2000
    with pytest.raises(ValueError, match="non-empty reason"):
        fetch_real_funds.refresh(manifest, snapshot, allow_restatement=True)
    assert snapshot.read_bytes() == original
    revised = fetch_real_funds.refresh(manifest, snapshot, allow_restatement=True,
                                      restatement_reason="Test reviewed provider history restatement")
    assert len(revised) == 1500 and len(pd.read_csv(snapshot)) == 1500


@pytest.mark.parametrize("case,expected", [("first", "first date"), ("last", "last date"),
                                           ("rows", "row count"), ("tolerance", None)])
def test_history_coverage_guards_independently(case, expected):
    old = pd.DataFrame({"amfi_code": 1, "date": pd.date_range("2020-01-01", periods=1000).strftime("%Y-%m-%d")})
    if case == "first":
        new = old.iloc[1:]
    elif case == "last":
        new = old.iloc[:-1]
    else:
        new = old.drop(index=range(1, 12 if case == "rows" else 11))
    issues = fetch_real_funds.coverage_regressions(old, new)
    assert len(issues) == (1 if expected else 0)
    if expected:
        assert expected in issues[0]
