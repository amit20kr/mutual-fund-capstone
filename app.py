"""
Bluestock MF Analytics — Streamlit Web App (Bonus B2)
4-page dashboard: Overview | Fund Performance | SIP Analytics | Advanced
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
    page_title="Bluestock MF Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Canonical DB is data/db/bluestock_mf.db (normalized schema, fact_* / dim_* tables)
BASE_DIR = Path(__file__).resolve().parent
DB_PATH  = BASE_DIR / "data" / "db" / "bluestock_mf.db"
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
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"DB error: {e}")
        return pd.DataFrame()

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
    ["🏠 Overview", "📈 Fund Performance", "💸 SIP Analytics", "🔬 Advanced"],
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
    st.caption(f"Showing {len(filtered)} funds after filters · DB: `data/db/bluestock_mf.db`")

    if not filtered.empty:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Funds", len(filtered))
        c2.metric("Avg 3Y CAGR", f"{filtered['cagr_3y'].mean()*100:.1f}%")
        c3.metric("Avg Sharpe", f"{filtered['sharpe_ratio'].mean():.2f}")
        c4.metric("Avg Expense Ratio", f"{filtered['expense_ratio_pct'].mean():.2f}%")

        st.subheader("Fund Scorecard")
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

        st.subheader("Risk vs Return")
        fig = px.scatter(
            filtered, x="max_drawdown", y="cagr_3y", color="category",
            hover_name="scheme_name", size="sharpe_ratio",
            title="3Y CAGR vs Max Drawdown (bubble size = Sharpe Ratio)",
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
            st.subheader("Sharpe Ratio Comparison")
            top_sharpe = filtered.nlargest(15, "sharpe_ratio")
            fig = px.bar(
                top_sharpe, x="sharpe_ratio", y="scheme_name", orientation="h",
                color="category", title="Top 15 Funds by Sharpe Ratio"
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("3Y CAGR by Category")
            fig2 = px.box(
                filtered, x="category", y="cagr_3y",
                color="category", title="3Y CAGR Distribution by Category"
            )
            st.plotly_chart(fig2, use_container_width=True)

        st.subheader("NAV Trend (Filtered Date Range)")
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
                title=f"NAV Trend ({date_start} to {date_end})"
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
        st.subheader("Monthly SIP Inflows (₹ Crore)")
        fig = px.line(sip_df, x="month", y="sip_inflow_crore",
                      markers=True, title="Monthly SIP Inflows")
        st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Active SIP Accounts vs Inflows")
            fig2 = px.scatter(sip_df, x="active_sip_accounts_crore", y="sip_inflow_crore",
                              text="month", title="Accounts vs Inflows Correlation")
            st.plotly_chart(fig2, use_container_width=True)
        with c2:
            st.subheader("YoY SIP Growth %")
            fig3 = px.bar(sip_df.dropna(subset=["yoy_growth_pct"]),
                          x="month", y="yoy_growth_pct",
                          title="Year-on-Year SIP Growth")
            st.plotly_chart(fig3, use_container_width=True)

    if not cat_df.empty:
        st.subheader("Category-wise Net Inflows (Heatmap)")
        pivot = cat_df.pivot_table(index="category", columns="month",
                                   values="net_inflow_crore", aggfunc="sum")
        fig4 = px.imshow(
            pivot, color_continuous_scale="RdYlGn",
            title="Category Inflows by Month (₹ Crore)", aspect="auto"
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
        st.subheader("VaR / CVaR by Fund")
        var_sorted = var_df.sort_values("VaR_95")
        fig = px.bar(
            var_sorted, x="VaR_95", y="scheme_name", orientation="h",
            color="VaR_95", color_continuous_scale="RdBu",
            title="95% Daily VaR (Most Negative = Highest Risk)"
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    if not rs_df.empty:
        st.subheader("90-Day Rolling Sharpe Ratio (Top 5 Funds)")
        rs_df["date"] = pd.to_datetime(rs_df["date"])
        rs_melt = rs_df.melt(id_vars="date", var_name="AMFI Code", value_name="Rolling Sharpe")
        fig2 = px.line(rs_melt, x="date", y="Rolling Sharpe", color="AMFI Code",
                       title="90-Day Rolling Sharpe Ratio")
        fig2.add_hline(y=0, line_dash="dash", line_color="black")
        st.plotly_chart(fig2, use_container_width=True)

    if not hhi_df.empty:
        st.subheader("Sector Concentration (HHI) by Fund")
        fig3 = px.bar(
            hhi_df.sort_values("HHI", ascending=False),
            x="HHI", y="scheme_name", orientation="h",
            color="HHI", color_continuous_scale="Purples",
            title="HHI Score (Higher = More Sector Concentrated)"
        )
        fig3.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig3, use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption("Bluestock MF Capstone · Bonus B2 Streamlit App")
