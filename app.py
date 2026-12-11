"""
Mutual Fund Analytics — Streamlit Web App (Bonus B2)
6-page dashboard: Overview | Fund Performance | SIP Analytics | Advanced | Data Trust | Real Funds Lab
Slicers: Category, Fund House, Risk Category, Date Range
"""
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from pathlib import Path

st.set_page_config(
    page_title="Mutual Fund Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Canonical DB is data/db/mf_analytics.db (normalized schema, fact_* / dim_* tables)
BASE_DIR = Path(__file__).resolve().parent
DB_PATH  = BASE_DIR / "data" / "db" / "mf_analytics.db"
PF_DIR   = BASE_DIR / "fund_performance"
DATA_DIR = BASE_DIR / "data" / "processed"

# ── Data loaders ──────────────────────────────────────────────────────────────
@st.cache_data
def load_scorecard():
    path = PF_DIR / "fund_scorecard.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()

@st.cache_data
def load_from_db(query: str):
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        return pd.read_sql(query, conn)
    except Exception as e:
        st.error(f"DB error: {e}")
        return pd.DataFrame()
    finally:
        if conn is not None:
            conn.close()

@st.cache_data
def load_csv(name: str):
    p = DATA_DIR / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()

@st.cache_data
def load_fund_master():
    return load_from_db("SELECT * FROM dim_fund")

scorecard   = load_scorecard()
fund_master = load_fund_master()

# ── Sidebar navigation + slicers ──────────────────────────────────────────────
st.sidebar.title("📊 Navigation")
page = st.sidebar.radio(
    "Go to page",
    ["🏠 Overview", "📈 Fund Performance", "💸 SIP Analytics", "🔬 Advanced", "🛡️ Data Trust", "📡 Real Funds Lab"],
)

st.sidebar.markdown("---")
st.sidebar.header("🔍 Filters")

# Slicer 1 — Category
all_categories = sorted(scorecard["category"].dropna().unique()) if not scorecard.empty else []
sel_category   = st.sidebar.multiselect("Category", all_categories, default=all_categories)

# Slicer 2 — Fund House
all_houses = sorted(fund_master["fund_house"].dropna().unique()) if not fund_master.empty else []
sel_house  = st.sidebar.multiselect("Fund House", all_houses, default=all_houses)

# Slicer 3 — Risk Category
all_risk = sorted(fund_master["risk_category"].dropna().unique()) if not fund_master.empty else []
sel_risk = st.sidebar.multiselect("Risk Category", all_risk, default=all_risk)

# Slicer 4 — Date Range (for NAV chart)
st.sidebar.markdown("**Date Range (NAV)**")
date_start = st.sidebar.date_input("From", value=pd.to_datetime("2022-01-01"))
date_end   = st.sidebar.date_input("To",   value=pd.to_datetime("2026-05-31"))

# Apply category + fund house + risk filters to scorecard
def filter_scorecard(df):
    if df.empty:
        return df
    merged = df.merge(
        fund_master[["amfi_code", "fund_house", "risk_category"]],
        on="amfi_code", how="left"
    )
    if sel_category:
        merged = merged[merged["category"].isin(sel_category)]
    if sel_house:
        merged = merged[merged["fund_house"].isin(sel_house)]
    if sel_risk:
        merged = merged[merged["risk_category"].isin(sel_risk)]
    return merged

filtered = filter_scorecard(scorecard)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Overview
# ═══════════════════════════════════════════════════════════════════════════════
if page == "🏠 Overview":
    st.title("🏠 Mutual Fund Universe — Overview")
    st.caption(f"Showing {len(filtered)} funds after filters · DB: `data/db/mf_analytics.db`")

    if not filtered.empty:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Funds", len(filtered))
        c2.metric("Avg 3Y CAGR", f"{filtered['cagr_3y'].mean()*100:.1f}%")
        c3.metric("Avg Sharpe", f"{filtered['sharpe_ratio'].mean():.2f}")
        c4.metric("Avg Expense Ratio", f"{filtered['expense_ratio_pct'].mean():.2f}%")

        st.subheader("SIMULATED — Fund Scorecard")
        display_cols = ["scheme_name", "category", "expense_ratio_pct",
                        "cagr_1y", "cagr_3y", "sharpe_ratio", "fund_score"]
        st.dataframe(
            filtered[display_cols]
            .sort_values("fund_score", ascending=False)
            .style.format({
                "cagr_1y": "{:.1%}", "cagr_3y": "{:.1%}",
                "sharpe_ratio": "{:.2f}", "fund_score": "{:.1f}",
            }),
            use_container_width=True,
        )

        st.subheader("SIMULATED — Risk vs Return")
        # Bubble sizes must be >= 0; some funds have a negative Sharpe, so floor the size (hover shows the real value)
        fig = px.scatter(
            filtered.assign(sharpe_bubble=filtered["sharpe_ratio"].clip(lower=0.05)),
            x="max_drawdown", y="cagr_3y", color="category",
            hover_name="scheme_name", size="sharpe_bubble", hover_data={"sharpe_ratio": ":.2f", "sharpe_bubble": False},
            title="SIMULATED — 3Y CAGR vs Max Drawdown (bubble size = Sharpe Ratio, floored at 0.05)",
        )
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.warning("No funds match the current filters.")

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Fund Performance
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "📈 Fund Performance":
    st.title("📈 Fund Performance Analytics")

    if not filtered.empty:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("SIMULATED — Sharpe Ratio Comparison")
            top_sharpe = filtered.nlargest(15, "sharpe_ratio")
            fig = px.bar(
                top_sharpe, x="sharpe_ratio", y="scheme_name", orientation="h",
                color="category", title="SIMULATED — Top 15 Funds by Sharpe Ratio"
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("SIMULATED — 3Y CAGR by Category")
            fig2 = px.box(
                filtered, x="category", y="cagr_3y",
                color="category", title="SIMULATED — 3Y CAGR Distribution by Category"
            )
            st.plotly_chart(fig2, use_container_width=True)

        st.subheader("SIMULATED — NAV Trend (Filtered Date Range)")
        nav_df = load_from_db(
            f"SELECT amfi_code, nav_date as date, nav FROM fact_nav "
            f"WHERE nav_date >= '{date_start}' AND nav_date <= '{date_end}'"
        )
        if not nav_df.empty and not filtered.empty:
            nav_filtered = nav_df[nav_df["amfi_code"].isin(filtered["amfi_code"].tolist())]
            nav_filtered = nav_filtered.merge(
                filtered[["amfi_code", "scheme_name"]], on="amfi_code", how="left"
            )
            fig3 = px.line(
                nav_filtered, x="date", y="nav", color="scheme_name",
                title=f"SIMULATED — NAV Trend ({date_start} to {date_end})"
            )
            fig3.update_layout(showlegend=len(filtered) <= 10)
            st.plotly_chart(fig3, use_container_width=True)

    else:
        st.warning("No funds match the current filters.")

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — SIP Analytics
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "💸 SIP Analytics":
    st.title("💸 SIP & Industry Flow Analytics")

    sip_df = load_from_db("SELECT * FROM fact_sip_industry ORDER BY month")
    cat_df = load_from_db("SELECT * FROM fact_category_inflows")

    if not sip_df.empty:
        st.subheader("REAL — Monthly SIP Inflows (₹ Crore)")
        fig = px.line(sip_df, x="month", y="sip_inflow_crore",
                      markers=True, title="REAL — Monthly SIP Inflows")
        st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("SIMULATED — Unverified Active SIP Accounts vs Inflows")
            fig2 = px.scatter(sip_df, x="active_sip_accounts_crore", y="sip_inflow_crore",
                              text="month", title="SIMULATED — Unverified Accounts vs Inflows Correlation")
            st.plotly_chart(fig2, use_container_width=True)
        with c2:
            st.subheader("REAL — YoY SIP Growth %")
            fig3 = px.bar(sip_df.dropna(subset=["yoy_growth_pct"]),
                          x="month", y="yoy_growth_pct",
                          title="REAL — Year-on-Year SIP Growth")
            st.plotly_chart(fig3, use_container_width=True)

    if not cat_df.empty:
        st.subheader("SIMULATED — Unverified Category-wise Net Inflows (Heatmap)")
        pivot = cat_df.pivot_table(index="category", columns="month",
                                   values="net_inflow_crore", aggfunc="sum")
        fig4 = px.imshow(
            pivot, color_continuous_scale="RdYlGn",
            title="SIMULATED — Unverified Category Inflows by Month (₹ Crore)", aspect="auto"
        )
        st.plotly_chart(fig4, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — Advanced Analytics
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🔬 Advanced":
    st.title("🔬 Advanced Analytics")

    var_df  = load_csv("var_cvar_report.csv")
    hhi_df  = load_csv("sector_hhi.csv")
    rs_df   = load_csv("rolling_sharpe_90d.csv")

    if not var_df.empty:
        st.subheader("SIMULATED — VaR / CVaR by Fund")
        var_sorted = var_df.sort_values("VaR_95")
        fig = px.bar(
            var_sorted, x="VaR_95", y="scheme_name", orientation="h",
            color="VaR_95", color_continuous_scale="RdBu",
            title="SIMULATED — 95% Daily VaR (Most Negative = Highest Risk)"
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    if not rs_df.empty:
        st.subheader("SIMULATED — 90-Day Rolling Sharpe Ratio (Top 5 Funds)")
        rs_df["date"] = pd.to_datetime(rs_df["date"])
        rs_melt = rs_df.melt(id_vars="date", var_name="AMFI Code", value_name="Rolling Sharpe")
        fig2 = px.line(rs_melt, x="date", y="Rolling Sharpe", color="AMFI Code",
                       title="SIMULATED — 90-Day Rolling Sharpe Ratio")
        fig2.add_hline(y=0, line_dash="dash", line_color="black")
        st.plotly_chart(fig2, use_container_width=True)

    if not hhi_df.empty:
        st.subheader("SIMULATED — Sector Concentration (HHI) by Fund")
        fig3 = px.bar(
            hhi_df.sort_values("HHI", ascending=False),
            x="HHI", y="scheme_name", orientation="h",
            color="HHI", color_continuous_scale="Purples",
            title="SIMULATED — HHI Score (Higher = More Sector Concentrated)"
        )
        fig3.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig3, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — Data Trust (real vs simulated validation)
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🛡️ Data Trust":
    st.title("🛡️ Data Trust: Real vs Simulated")
    st.info(
        "Fund-level NAVs, benchmark indices and investor transactions in this project are simulated. "
        "Industry tables (monthly SIP inflows, fund-house AUM) match AMFI. "
        "This page shows the evidence, using real NAVs from mfapi.in as the reference."
    )

    report_path = BASE_DIR / "reports" / "Data_Realism_Report.md"
    live_path   = BASE_DIR / "data" / "raw" / "live_fetched_all_schemes.csv"
    real_sc     = PF_DIR / "real_funds_scorecard.csv"

    if report_path.exists():
        with st.expander("Validation checks (generated by scripts/validate_data_realism.py)", expanded=True):
            st.markdown(report_path.read_text(encoding="utf-8"))

    if live_path.exists():
        live = pd.read_csv(live_path)
        live["date"] = pd.to_datetime(live["date"], dayfirst=True)
        live["nav"] = live["nav"].astype(float)
        live = live[live["date"] >= "2022-01-03"].sort_values(["amfi_code", "date"])
        live = live[~live["scheme_name"].str.upper().str.contains("IDCW")].copy()  # IDCW NAVs drop on payouts
        live["fund"] = live["scheme_name"].str.slice(0, 38)
        live["growth_of_100"] = live.groupby("amfi_code")["nav"].transform(lambda x: 100 * x / x.iloc[0])

        st.subheader("Real funds: growth of ₹100 since Jan 2022")
        st.plotly_chart(
            px.line(live, x="date", y="growth_of_100", color="fund"),
            use_container_width=True,
        )

        if real_sc.exists():
            st.caption("Metrics computed on the real NAVs (fund_performance/real_funds_scorecard.csv)")
            st.dataframe(pd.read_csv(real_sc), use_container_width=True)

        st.subheader("Daily return distribution: real vs simulated equity funds")
        eq_ids = [118632, 120503, 120841, 125497]
        real_ret = (live[live["amfi_code"].isin(eq_ids)]
                    .groupby("amfi_code")["nav"].pct_change().dropna() * 100)
        syn_ret = load_from_db(
            "SELECT n.daily_return * 100 AS ret FROM fact_nav n "
            "JOIN dim_fund f ON f.amfi_code = n.amfi_code "
            "WHERE f.category = 'Equity' AND n.daily_return IS NOT NULL"
        )["ret"]
        dist = pd.concat([
            pd.DataFrame({"ret": real_ret.values, "source": "Real (mfapi.in)"}),
            pd.DataFrame({"ret": syn_ret.values, "source": "Simulated"}),
        ])
        st.plotly_chart(
            px.histogram(dist, x="ret", color="source", barmode="overlay", opacity=0.6,
                         histnorm="probability density", nbins=120,
                         labels={"ret": "Daily return (%)"}),
            use_container_width=True,
        )
        c1, c2 = st.columns(2)
        c1.metric("Real (pooled): skew / excess kurtosis", f"{real_ret.skew():+.2f} / {real_ret.kurt():+.2f}")
        c2.metric("Simulated (pooled): skew / excess kurtosis", f"{syn_ret.skew():+.2f} / {syn_ret.kurt():+.2f}")

        st.subheader("Known market-event days")
        events = {"2022-06-13": "Jun-2022 selloff", "2024-06-04": "Election-result crash", "2025-04-07": "US tariff selloff"}
        syn_ev = load_from_db(
            "SELECT n.nav_date AS d, AVG(n.daily_return) * 100 AS simulated_equity_avg_pct FROM fact_nav n "
            "JOIN dim_fund f ON f.amfi_code = n.amfi_code WHERE f.category = 'Equity' "
            "AND n.nav_date IN ('2022-06-13','2024-06-04','2025-04-07') GROUP BY n.nav_date"
        ).set_index("d")
        nippon = (live[live["amfi_code"] == 118632].set_index("date")["nav"].pct_change() * 100)
        ev = pd.DataFrame([
            {"event": lab, "date": d,
             "real_nippon_large_cap_pct": round(nippon.get(pd.Timestamp(d), float("nan")), 2),
             "simulated_equity_avg_pct": round(syn_ev["simulated_equity_avg_pct"].get(d, float("nan")), 2)}
            for d, lab in events.items()
        ])
        st.dataframe(ev, use_container_width=True, hide_index=True)
        st.caption("Real funds fell sharply on these days; the simulated series did not react. "
                   "That is why Alpha/Beta/VaR/rankings here demonstrate method, not market insight.")
    else:
        st.warning("data/raw/live_fetched_all_schemes.csv not found. Run scripts/live_nav_fetch.py first.")

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — Real Funds Lab (analytics on REAL mfapi.in NAVs)
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "📡 Real Funds Lab":
    import sys
    sys.path.insert(0, str(BASE_DIR / "scripts"))
    import real_fund_lab as RL

    st.title("📡 Real Funds Lab")
    st.info(
        "Everything on this page uses REAL NAVs from mfapi.in (not the simulated table). "
        "Unit/face-value breaks are back-adjusted and logged. Past performance does not predict future returns."
    )
    sc_path = PF_DIR / "real_funds_scorecard.csv"
    if not sc_path.exists():
        st.warning("Run `python scripts/real_fund_lab.py` first to create the real-fund tables.")
        st.stop()

    proc = BASE_DIR / "data" / "processed"
    sc = pd.read_csv(sc_path)
    nav_df, adj_log = RL.adjust_unit_changes(RL.load_real_navs())

    k1, k2, k3 = st.columns(3)
    k1.metric("Real funds analysed", len(sc))
    k2.metric("Earliest history", str(sc["history_start"].min()))
    k3.metric("Latest NAV date", str(sc["last_date"].max()))

    st.subheader("REAL — Scorecard (real NAVs)")
    show = [c for c in ["fund", "category", "cagr_1y", "cagr_3y", "cagr_5y", "cagr_10y", "ann_vol", "sharpe",
                        "sortino", "max_drawdown", "beta", "alpha_ann", "corr_vs_benchmark"] if c in sc.columns]
    st.dataframe(sc[show], use_container_width=True, hide_index=True)
    if "beta" not in sc.columns:
        st.caption("Beta/alpha need a market benchmark. Run `python scripts/fetch_real_funds.py` to add a Nifty 50 index fund as a proxy.")

    funds = sorted(nav_df["fund"].unique())
    pick = st.multiselect("Funds to chart", funds, default=funds[:4])
    window = st.selectbox("Period", ["Since 2013", "10 years", "5 years", "3 years"], index=2)
    yrs = {"Since 2013": None, "10 years": 10, "5 years": 5, "3 years": 3}[window]
    sub = nav_df[nav_df["fund"].isin(pick)].copy()
    if yrs:
        sub = sub[sub["date"] >= sub["date"].max() - pd.DateOffset(years=yrs)]
    if len(sub):
        sub["growth_of_100"] = sub.groupby("fund")["nav"].transform(lambda x: 100 * x / x.iloc[0])
        sub["drawdown_pct"] = sub.groupby("fund")["nav"].transform(lambda x: (x / x.cummax() - 1) * 100)
        st.subheader("REAL — Growth of ₹100")
        st.plotly_chart(px.line(sub, x="date", y="growth_of_100", color="fund"), use_container_width=True)
        st.subheader("REAL — Drawdown from previous peak (%)")
        st.plotly_chart(px.line(sub, x="date", y="drawdown_pct", color="fund"), use_container_width=True)

    sip_p = proc / "real_sip_xirr.csv"
    if sip_p.exists():
        st.subheader("REAL — ₹10,000 monthly SIP vs lump-sum (real NAVs)")
        sip = pd.read_csv(sip_p)
        w = st.radio("SIP window (years)", sorted(sip["window_years"].unique()), horizontal=True, index=1)
        sw = sip[sip["window_years"] == w].melt(id_vars="fund", value_vars=["sip_xirr", "lumpsum_cagr"],
                                               var_name="measure", value_name="annual_return")
        st.plotly_chart(px.bar(sw, x="fund", y="annual_return", color="measure", barmode="group"),
                        use_container_width=True)
        st.caption("SIP XIRR is lower than lump-sum CAGR after a rising market because later instalments buy fewer units at higher prices; "
                   "it is higher after a fall. The two answer different questions.")
        st.dataframe(sip[sip["window_years"] == w], use_container_width=True, hide_index=True)

    roll_p = proc / "real_rolling_returns.csv"
    if roll_p.exists():
        st.subheader("REAL — Rolling 3-year returns: how bad can a 3-year holding be?")
        st.dataframe(pd.read_csv(roll_p), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    corr_p, cal_p = proc / "real_correlation.csv", proc / "real_calendar_year_returns.csv"
    if corr_p.exists():
        c1.subheader("REAL — Real return correlation")
        c1.plotly_chart(px.imshow(pd.read_csv(corr_p, index_col=0), text_auto=".2f", zmin=-1, zmax=1,
                                  color_continuous_scale="RdBu_r"), use_container_width=True)
    if cal_p.exists():
        c2.subheader("REAL — Calendar-year returns (first and last year partial)")
        c2.plotly_chart(px.imshow(pd.read_csv(cal_p, index_col=0).T * 100, text_auto=".0f",
                                  color_continuous_scale="RdYlGn", aspect="auto"), use_container_width=True)

    adv = BASE_DIR / "reports" / "adv_analytics"
    st.subheader("REAL — Markowitz frontier and Monte Carlo SIP projection (real NAVs)")
    for img in ["07_markowitz_efficient_frontier.png", "06_monte_carlo_nav_projection.png"]:
        if (adv / img).exists():
            st.image(str(adv / img), use_container_width=True)
    for fn in ["real_frontier_weights.csv", "real_monte_carlo_summary.csv"]:
        if (proc / fn).exists():
            st.dataframe(pd.read_csv(proc / fn), use_container_width=True, hide_index=True)
    st.caption("5-year window, max 40% per fund, in-sample; bootstrap assumes the 2021-2026 return pattern repeats. "
               "A method demonstration, not advice.")

    if len(adj_log):
        st.subheader("REAL — Data-quality log: NAV unit changes back-adjusted")
        st.dataframe(adj_log, use_container_width=True, hide_index=True)

st.sidebar.markdown("---")
st.sidebar.caption("Mutual Fund Analytics · Streamlit App")
