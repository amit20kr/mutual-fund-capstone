"""Mutual fund analytics capstone, based on the committed offline snapshot."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data/db/mf_analytics.db"
PROCESSED = ROOT / "data/processed"
PERFORMANCE = ROOT / "fund_performance"
STATEMENTS = ROOT / "sql/queries.sql"

st.set_page_config(page_title="Mutual Fund Analytics", page_icon="📊", layout="wide")


@st.cache_data(show_spinner=False)
def cached_query(path, mtime_ns, statement, params):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        return pd.read_sql_query(statement, connection, params=params)


def query(statement, params=()):
    return cached_query(DB, DB.stat().st_mtime_ns, statement, params)


@st.cache_data(show_spinner=False)
def cached_csv(path, mtime_ns):
    return pd.read_csv(path)


def read_csv(path):
    return cached_csv(path, path.stat().st_mtime_ns)


def question_query(number):
    return query(STATEMENTS.read_text(encoding="utf-8").split(";")[number - 1])


def table(title, frame, percent=()):
    st.subheader(title)
    st.dataframe(frame.style.format({name: "{:.2%}" for name in percent}, na_rep="N/A"), hide_index=True)


def active_finding():
    years = question_query(1)
    if years.empty:
        st.info("Rolling active-fund comparisons require a verified common three-year window.")
        return
    st.subheader("How did large-cap funds compare with Nifty 50 by endpoint year?")
    st.write(f"Four selected large-cap funds across **{years.fund_windows.sum():,}** overlapping "
             f"three-year fund-windows and **{years.endpoints.sum()}** monthly endpoints. "
             "The year-by-year comparison shows how strongly the result depends on the period.")
    chart = px.bar(years, x="endpoint_year", y="unadjusted_share_ahead",
                   hover_data=["endpoints", "fund_windows"],
                   title="REAL — Large-cap share ahead of UTI, before the tracking tie rule")
    chart.update_yaxes(tickformat=".0%", range=[0, 1], title="Share of fund-windows")
    chart.update_xaxes(title=None)
    st.plotly_chart(chart)
    st.caption("Direct-growth NAVs include ongoing fund expenses, including the proxy's. Investor taxes and exit loads "
               "are excluded. The 114 endpoint months span about three three-year horizon lengths, not 456 independent "
               "observations. Funds also share market exposures. No statistical effective sample size is estimated.")
    band_years = years.loc[years.band_eligible_windows.gt(0)].copy()
    if not band_years.empty:
        band_chart = px.bar(band_years, x="endpoint_year", y=["share_ahead", "share_tied", "share_behind"],
                            hover_data=["band_eligible_windows"],
                            title="REAL — Ahead, tied or behind after the four-index-fund tracking band")
        band_chart.update_yaxes(tickformat=".0%", range=[0, 1], title="Share of band-eligible fund-windows")
        band_chart.update_layout(legend_title_text="Outcome", xaxis_title=None)
        st.plotly_chart(band_chart)
    st.caption("A tie is excess CAGR within the largest absolute same-window CAGR gap between UTI and Nippon, "
               "HDFC, SBI or Axis Nifty 50 index funds. All four peers must cover both dates. Earlier bands are N/A "
               "because Axis starts in December 2021. This is an observed comparison envelope, not a significance test.")
    st.write("Use this selected large-cap sample to discuss period sensitivity. It does not establish manager skill "
             "or support conclusions about mid, small or flexi cap funds.")
    with st.expander("REAL — endpoint-year counts and individual comparisons"):
        table("REAL — Large-cap outcomes by endpoint year", years,
              ["unadjusted_share_ahead", "share_ahead", "share_tied", "share_behind"])
        table("REAL — Three-year comparison audit trail", question_query(2),
              ["fund_cagr", "benchmark_cagr", "excess_cagr", "tracking_band"])


def sip_finding():
    observations = question_query(3)
    if observations.empty:
        st.info("There are no complete shared SIP windows in this snapshot.")
        return
    active = observations.copy()
    active["horizon"] = active["years"].astype(str) + " years"
    st.subheader("How did SIP outcomes vary on matched endpoint months?")
    st.write(f"Both horizons use the same **{active.window_end.nunique()} endpoint months**, "
             f"**{active.amfi_code.nunique()} active funds** and **{len(active) // 2} fund-windows per horizon**.")
    chart = px.box(active, x="category", y="sip_xirr", color="horizon", points=False,
                   title="REAL — Historical rolling SIP XIRR by style and holding period")
    chart.update_yaxes(tickformat=".0%", title="Annualized XIRR")
    chart.update_xaxes(title=None)
    st.plotly_chart(chart)
    st.caption("₹10,000 monthly contributions on shared NAV observation dates. Both horizons end on identical "
               "scheme/month pairs from July 2024 to November 2026. Holding periods still include different start dates "
               "and market history. Each box combines four funds and 29 overlapping endpoints within its category.")
    st.write("Compare ranges within each category. Variation reflects the fund, period and holding horizon together.")
    with st.expander("REAL — sample counts and historical XIRR ranges"):
        table("REAL — Rolling SIP XIRR ranges", question_query(4), ["min_xirr", "mean_xirr", "max_xirr"])


def industry_finding(show_tables=False):
    monthly, annual, quarterly = (question_query(n) for n in (5, 6, 7))
    leaders, concentration = (question_query(n) for n in (8, 9))
    if monthly.empty or leaders.empty or concentration.empty:
        st.info("The verified SIP and AUM inputs are needed to display industry findings.")
        return
    row = concentration.iloc[0]
    st.subheader("How did SIP flows change, and how concentrated was AUM in Q4 2025?")
    st.write(f"Monthly SIP contributions reached **₹{monthly.iloc[-1].sip_inflow_crore:,.0f} crore** "
             f"in {monthly.iloc[-1].month}. The top five houses represented **{row.top_5_share_pct:.1f}%** "
             f"of sourced quarter-average assets across {int(row.fund_houses)} houses.")
    chart = make_subplots(rows=2, cols=2, specs=[[{"colspan": 2}, None], [{}, {}]],
                          subplot_titles=("REAL — Monthly SIP contributions", "REAL — Same-quarter annual growth",
                                          "REAL — Top five AMC average AUM"))
    chart.add_trace(go.Scatter(x=monthly.month, y=monthly.sip_inflow_crore, mode="lines"), row=1, col=1)
    chart.add_trace(go.Bar(x=quarterly.quarter, y=quarterly.yoy_growth_pct), row=2, col=1)
    chart.add_trace(go.Bar(x=leaders.aum_crore, y=leaders.fund_house, orientation="h"), row=2, col=2)
    chart.update_yaxes(title_text="₹ crore", row=1, col=1)
    chart.update_yaxes(title_text="YoY growth (%)", row=2, col=1)
    chart.update_xaxes(type="category", row=2, col=1)
    chart.update_xaxes(title_text="₹ crore", row=2, col=2)
    chart.update_layout(showlegend=False, height=535, title="REAL — AMFI SIP growth and Q4 2025 AMC concentration")
    st.plotly_chart(chart)
    st.caption("SIP sample from January 2022 to December 2025. AUM uses October–December 2025 averages "
               "excluding domestic fund-of-funds assets. One AUM quarter cannot show a concentration trend. "
               "No seasonality inference is made from the four-year flow sample.")
    st.write("Use matched-period annual growth for flows and label the concentration cross-section by quarter.")
    if show_tables:
        table("REAL — Annual SIP contributions and growth", annual)
        table("REAL — Fund-house concentration", concentration)
        st.markdown("[AMFI SIP data](https://www.amfiindia.com/mutual-fund) · "
                    "[AMFI fund-house AUM](https://portal.amfiindia.com/AUMReport_Rpt_Po.aspx?dtAUM=01-Oct-2025&qt=October+-+December+2025&rpt=fwise)")


def nav_history(source, codes, start, end):
    if not codes:
        return pd.DataFrame(columns=["amfi_code", "nav_date", "nav"])
    marks = ",".join("?" for _ in codes)
    return query(
        f"SELECT amfi_code, nav_date, nav FROM fact_nav "
        f"WHERE source = ? AND amfi_code IN ({marks}) AND nav_date BETWEEN ? AND ? "
        f"ORDER BY amfi_code, nav_date", (source, *codes, str(start), str(end)),
    )


def real_funds():
    score = read_csv(PERFORMANCE / "real_funds_scorecard.csv")
    if score.empty:
        st.info("Run the offline Real Funds Lab against the verified snapshot to create the scorecard.")
        return
    available = score.set_index("amfi_code")["fund"].to_dict()
    codes = st.multiselect("Schemes", list(available), default=list(available)[:4], format_func=available.get)
    end = pd.Timestamp(score["last_date"].max())
    start = pd.Timestamp(score["history_start"].min())
    nav = nav_history("REAL", codes, max(start, end - pd.DateOffset(years=5)).date(), end.date())
    if not nav.empty:
        nav["fund"] = nav["amfi_code"].map(available)
        nav["value"] = nav["nav"] / nav.groupby("amfi_code")["nav"].transform("first") * 100
        st.plotly_chart(px.line(nav, x="nav_date", y="value", color="fund",
                                title="REAL — Growth of ₹100 from the first displayed NAV"))
    st.caption("Scorecard horizons use dates shared with the Nifty 50 proxy and omit periods with insufficient history. "
               "Proxy-relative alpha and beta describe exposure; they do not establish style-matched manager skill.")
    table("REAL — Direct-growth NAV scorecard", score,
          ["cagr_1y", "cagr_3y", "cagr_5y", "cagr_10y", "ann_vol", "max_drawdown", "alpha_ann_vs_proxy"])


def data_trust():
    report = ROOT / "reports/Data_Realism_Report.md"
    if report.is_file():
        st.markdown(report.read_text(encoding="utf-8"))
    else:
        st.info("Run the offline provenance validator to generate the data trust report.")
    audit = PROCESSED / "fund_code_audit.csv"
    if audit.is_file():
        table("REAL / SIMULATED — Provider codes and isolated sandbox identities", read_csv(audit))
    breaks = PROCESSED / "real_nav_adjustments.csv"
    if breaks.is_file():
        table("REAL — Quarantined NAV breaks", read_csv(breaks))


def sandbox():
    st.info("SIMULATED method demonstrations. Fund labels and investor transactions do not describe real performance.")
    score = read_csv(PERFORMANCE / "fund_scorecard.csv")
    if score.empty:
        st.info("Run the offline metrics script to generate the simulated scorecard.")
        return
    choices = sorted(score["category"].unique())
    categories = st.multiselect("Sandbox categories", choices, default=choices)
    shown = score.loc[score["category"].isin(categories)]
    if shown.empty:
        st.info("Select a sandbox category to see simulated results.")
        return
    table("SIMULATED — Fund ranking", shown[["scheme_name", "category", "cagr_3y", "cagr_5y",
                                             "cagr_since_sample_start", "sharpe_ratio", "fund_score"]].rename(
                                                 columns={"cagr_since_sample_start": "CAGR since sample start"}),
          ["cagr_3y", "cagr_5y", "CAGR since sample start"])
    st.plotly_chart(px.scatter(shown, x="max_drawdown", y="cagr_3y", color="category", hover_name="scheme_name",
                               title="SIMULATED — Three-year CAGR versus maximum drawdown"))
    code_names = shown.set_index("amfi_code")["scheme_name"].to_dict()
    codes = st.multiselect("Sandbox NAV series", list(code_names), default=list(code_names)[:3],
                           format_func=code_names.get)
    start = st.date_input("Sandbox NAV from", value=pd.Timestamp("2022-01-03").date())
    end = st.date_input("Sandbox NAV through", value=pd.Timestamp("2026-05-29").date())
    if start > end:
        st.warning("Choose an end date on or after the start date.")
    elif codes:
        nav = nav_history("SIMULATED", codes, start, end)
        if not nav.empty:
            nav["fund"] = nav["amfi_code"].map(code_names)
            st.plotly_chart(px.line(nav, x="nav_date", y="nav", color="fund", title="SIMULATED — Daily NAV"))
        else:
            st.info("No sandbox NAVs match the selected dates.")
    with st.expander("Research appendix"):
        st.caption("In-sample optimization and bootstrap are demonstrations of method. See reports/adv_analytics.")


page = st.sidebar.radio("Navigation", ["Findings", "Real Funds", "Industry", "Data Trust", "Sandbox"])
st.title(page)
try:
    if page == "Findings":
        active_finding()
        sip_finding()
        industry_finding()
    elif page == "Real Funds":
        real_funds()
    elif page == "Industry":
        industry_finding(show_tables=True)
    elif page == "Data Trust":
        data_trust()
    else:
        sandbox()
except (OSError, sqlite3.Error, pd.errors.DatabaseError, ValueError, KeyError):
    st.warning(f"{page} inputs are missing or unreadable. Run the offline build in README.md.")
