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
    styles = question_query(1)
    if styles.empty:
        st.info("Rolling active-fund comparisons require a verified common three-year window.")
        return
    wins = (styles["share_ahead"] * styles["fund_windows"]).sum() / styles["fund_windows"].sum()
    st.subheader("Does active beat the index after fund expenses?")
    st.write(f"Active funds finished ahead in **{wins:.1%}** of {styles.fund_windows.sum():,} "
             f"matched fund-windows across {styles.funds.sum()} active funds.")
    chart = px.bar(styles, x="category", y="share_ahead", hover_data=["funds", "fund_windows"],
                   title="REAL — Share of rolling three-year returns above the Nifty 50 proxy")
    chart.add_hline(y=0.5, line_dash="dot")
    chart.update_yaxes(tickformat=".0%", range=[0, 1], title="Share of fund-windows")
    chart.update_xaxes(title=None)
    st.plotly_chart(chart)
    st.caption("Direct-growth NAV returns include fund expenses. The benchmark is a fund, with its own "
               "expenses and tracking difference. Windows overlap and the Nifty 50 is a broad comparison for mid- and small-cap funds.")
    st.write("Compare each active style against a style-matched index before drawing a manager-selection conclusion.")
    with st.expander("REAL — matched comparison by fund"):
        table("REAL — Rolling three-year comparison by fund", question_query(2), ["mean_excess_cagr", "share_ahead"])


def sip_finding():
    observations = question_query(3)
    if observations.empty:
        st.info("There are no complete shared SIP windows in this snapshot.")
        return
    active = observations.loc[observations["is_benchmark"].eq(0)].copy()
    active["horizon"] = active["years"].astype(str) + " years"
    st.subheader("How much does SIP outcome depend on entry timing?")
    chart = px.box(active, x="category", y="sip_xirr", color="horizon", points=False,
                   title="REAL — Historical rolling SIP XIRR by style and holding period")
    chart.update_yaxes(tickformat=".0%", title="Annualized XIRR")
    chart.update_xaxes(title=None)
    st.plotly_chart(chart)
    st.caption("₹10,000 monthly contributions on shared trading dates. Each window ends on the last "
               "shared NAV date of a completed month. Recent three-year and ten-year windows cover different historical periods.")
    st.write("Use the spread across start dates alongside the latest XIRR when discussing a SIP strategy.")
    with st.expander("REAL — sample counts and historical XIRR ranges"):
        table("REAL — Rolling SIP XIRR ranges", question_query(4), ["min_xirr", "mean_xirr", "max_xirr"])


def industry_finding(show_tables=False):
    monthly, annual, seasonal = (question_query(n) for n in (5, 6, 7))
    leaders, concentration = (question_query(n) for n in (8, 9))
    if monthly.empty or leaders.empty or concentration.empty:
        st.info("The verified SIP and AUM inputs are needed to display industry findings.")
        return
    row = concentration.iloc[0]
    st.subheader("How have SIP flows and AMC concentration changed?")
    st.write(f"Monthly SIP contributions reached **₹{monthly.iloc[-1].sip_inflow_crore:,.0f} crore** "
             f"in {monthly.iloc[-1].month}. The top five houses represented **{row.top_5_share_pct:.1f}%** "
             f"of sourced quarter-average assets across {int(row.fund_houses)} houses.")
    chart = make_subplots(rows=2, cols=2, specs=[[{"colspan": 2}, None], [{}, {}]],
                          subplot_titles=("REAL — Monthly SIP contributions", "REAL — Monthly share of year",
                                          "REAL — Top five AMC average AUM"))
    chart.add_trace(go.Scatter(x=monthly.month, y=monthly.sip_inflow_crore, mode="lines"), row=1, col=1)
    chart.add_trace(go.Bar(x=seasonal.calendar_month, y=seasonal.average_share_pct), row=2, col=1)
    chart.add_trace(go.Bar(x=leaders.aum_crore, y=leaders.fund_house, orientation="h"), row=2, col=2)
    chart.update_yaxes(title_text="₹ crore", row=1, col=1)
    chart.update_yaxes(title_text="Mean share (%)", row=2, col=1)
    chart.update_xaxes(type="category", row=2, col=1)
    chart.update_xaxes(title_text="₹ crore", row=2, col=2)
    chart.update_layout(showlegend=False, height=535, title="REAL — AMFI SIP flows, calendar pattern and AMC concentration")
    st.plotly_chart(chart)
    st.caption("SIP sample from January 2022 to December 2025. AUM uses October–December 2025 averages "
               "excluding domestic fund-of-funds assets. Monthly shares use four complete years.")
    st.write("Track same-month annual growth and concentration together when interpreting industry expansion.")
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
    st.caption("Scorecard horizons use dates shared with the Nifty 50 proxy and omit periods with insufficient history.")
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
                                             "cagr_since_inception", "sharpe_ratio", "fund_score"]],
          ["cagr_3y", "cagr_5y", "cagr_since_inception"])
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
