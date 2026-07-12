import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

def run_eda_workflow():
    print("Starting EDA Workflow...")
    os.makedirs('../reports/charts', exist_ok=True)
    
    print("Loading data...")
    nav = pd.read_csv('../data/processed/02_nav_history.csv')
    nav['date'] = pd.to_datetime(nav['date'])
    master = pd.read_csv('../data/processed/01_fund_master.csv')
    
    # T1: NAV Trend
    print("Generating T1: NAV Trend...")
    nav_merged = nav.merge(master[['amfi_code', 'scheme_name']], on='amfi_code')
    funds_10 = master['amfi_code'].head(10).tolist()
    nav_10 = nav_merged[nav_merged['amfi_code'].isin(funds_10)]

    plt.figure(figsize=(14, 7))
    sns.lineplot(data=nav_10, x='date', y='nav', hue='scheme_name')
    plt.title('NAV Trend — 10 Representative Schemes (Jan 2022–May 2026)')
    for label, date, y_pos in [
        ('COVID recovery', '2022-03-01', 50),
        ('2023 bull run', '2023-06-01', 150),
        ('2024 correction', '2024-04-01', 250),
    ]:
        plt.axvline(pd.to_datetime(date), color='gray', linestyle='--', alpha=0.5)
        plt.text(pd.to_datetime(date), y_pos, label, fontsize=10)

    plt.tight_layout()
    plt.savefig('../reports/charts/nav_trend.png', dpi=150)
    plt.close()

    # T2: AUM Growth
    print("Generating T2: AUM Growth...")
    aum = pd.read_csv('../data/processed/03_aum_by_fund_house.csv')
    aum['year'] = pd.to_datetime(aum['date']).dt.year
    aum_yearly = aum.groupby(['fund_house', 'year'])['aum_crore'].mean().reset_index()

    plt.figure(figsize=(14, 6))
    sns.barplot(
        data=aum_yearly, x='fund_house', y='aum_crore',
        hue='year', palette='Blues_d'
    )
    plt.xticks(rotation=30, ha='right')
    plt.title('AUM by Fund House, 2022–2025')
    plt.ylabel('AUM (Rs. Crore)')
    plt.annotate('₹12.5L Cr\\nSBI dominance', xy=(0, 1250000), xytext=(1, 1300000),
                 arrowprops=dict(facecolor='black', shrink=0.05))
    plt.tight_layout()
    plt.savefig('../reports/charts/aum_growth.png', dpi=150)
    plt.close()

    # T3: SIP Inflow
    print("Generating T3: SIP Inflow...")
    sip = pd.read_csv('../data/processed/04_monthly_sip_inflows.csv')
    sip['month'] = pd.to_datetime(sip['month'])

    plt.figure(figsize=(12, 6))
    sns.lineplot(data=sip, x='month', y='sip_inflow_crore', marker='o')
    plt.title('Monthly SIP Inflows — Jan 2022 to Dec 2025')

    peak_row = sip.loc[sip['sip_inflow_crore'].idxmax()]
    plt.annotate('ATH: ₹31,002 Cr\\nDec 2025', 
                 xy=(peak_row['month'], peak_row['sip_inflow_crore']),
                 xytext=(peak_row['month'] - pd.DateOffset(months=6), peak_row['sip_inflow_crore'] - 2000),
                 arrowprops=dict(facecolor='black', shrink=0.05))

    plt.tight_layout()
    plt.savefig('../reports/charts/sip_trend.png', dpi=150)
    plt.close()

    # T4: Category Heatmap
    print("Generating T4: Category Heatmap...")
    cat = pd.read_csv('../data/processed/05_category_inflows.csv')
    cat['month'] = pd.to_datetime(cat['month'])
    cat['month_str'] = cat['month'].dt.strftime('%b %Y')
    pivot = cat.pivot_table(
        index='category',
        columns='month_str',
        values='net_inflow_crore',
        aggfunc='sum'
    )

    plt.figure(figsize=(16, 8))
    sns.heatmap(
        pivot,
        cmap='RdYlGn',
        annot=True, fmt='.0f',
        linewidths=0.5,
        center=0
    )
    plt.title('Category-wise Net Inflows by Month (Rs. Crore)')
    plt.tight_layout()
    plt.savefig('../reports/charts/category_heatmap.png', dpi=150)
    plt.close()

    # T5 & T6: Demographics and Geography
    print("Generating T5 & T6: Demographics and Geography...")
    txns = pd.read_csv('../data/processed/08_investor_transactions.csv')
    sip_only = txns[txns['transaction_type'].str.upper() == 'SIP']

    age_counts = txns['age_group'].value_counts()
    plt.figure(figsize=(7, 7))
    plt.pie(age_counts, labels=age_counts.index, autopct='%1.1f%%', startangle=90)
    plt.title('Investor Distribution by Age Group')
    plt.savefig('../reports/charts/age_pie.png', dpi=150)
    plt.close()

    plt.figure(figsize=(10, 5))
    sns.boxplot(data=sip_only, x='age_group', y='amount_inr',
                order=['18-25','26-35','36-45','46-55','56+'],
                palette='viridis')
    plt.title('SIP Amount Distribution by Age Group')
    plt.savefig('../reports/charts/sip_box_age.png', dpi=150)
    plt.close()

    gender_sip = sip_only.groupby('gender')['amount_inr'].sum()
    plt.figure(figsize=(6, 6))
    plt.pie(gender_sip, labels=gender_sip.index, autopct='%1.1f%%')
    plt.title('SIP Amount: Male vs Female')
    plt.savefig('../reports/charts/gender_split.png', dpi=150)
    plt.close()

    state_sip = sip_only.groupby('state')['amount_inr'].sum().sort_values(ascending=True)
    plt.figure(figsize=(10, 8))
    state_sip.plot(kind='barh', color='steelblue')
    plt.title('Total SIP Amount by State')
    plt.xlabel('Amount (INR)')
    plt.tight_layout()
    plt.savefig('../reports/charts/state_bar.png', dpi=150)
    plt.close()

    tier_split = sip_only.groupby('city_tier')['amount_inr'].sum()
    plt.figure(figsize=(6, 6))
    plt.pie(tier_split, labels=tier_split.index, autopct='%1.1f%%',
            colors=['#2196F3', '#FF9800'])
    plt.title('SIP Amount: T30 vs B30 Cities')
    plt.savefig('../reports/charts/t30_b30_pie.png', dpi=150)
    plt.close()

    # T7: Folio Count Growth
    print("Generating T7: Folio Growth...")
    folio = pd.read_csv('../data/processed/06_industry_folio_count.csv')
    folio['month'] = pd.to_datetime(folio['month'])

    plt.figure(figsize=(12, 6))
    sns.lineplot(data=folio, x='month', y='total_folios_crore', marker='o')
    plt.title('Industry Folio Count Growth (Jan 2022 – Dec 2025)')

    plt.annotate('13.26 Cr\\nJan 2022', xy=(pd.to_datetime('2022-01-01'), 13.26), 
                 xytext=(pd.to_datetime('2022-01-01'), 15), arrowprops=dict(arrowstyle='->'))
    plt.annotate('26.12 Cr\\nDec 2025', xy=(pd.to_datetime('2025-12-01'), 26.12), 
                 xytext=(pd.to_datetime('2025-06-01'), 24), arrowprops=dict(arrowstyle='->'))

    plt.tight_layout()
    plt.savefig('../reports/charts/folio_growth.png', dpi=150)
    plt.close()

    # T8: Correlation Matrix
    print("Generating T8: Correlation Matrix...")
    nav_wide = nav_10.pivot(index='date', columns='amfi_code', values='nav')
    returns_wide = nav_wide.pct_change().dropna()
    corr = returns_wide.corr()
    name_map = master.set_index('amfi_code')['scheme_name'].to_dict()
    corr.columns = [name_map.get(c, c)[:15] for c in corr.columns]
    corr.index = corr.columns

    plt.figure(figsize=(12, 10))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm',
                center=0, vmin=-1, vmax=1,
                square=True, linewidths=0.5)
    plt.title('NAV Daily Return Correlation — 10 Selected Funds')
    plt.tight_layout()
    plt.savefig('../reports/charts/correlation_matrix.png', dpi=150)
    plt.close()

    # T9: Sector Donut
    print("Generating T9: Sector Donut...")
    holdings = pd.read_csv('../data/processed/09_portfolio_holdings.csv')
    sector_weights = holdings.groupby('sector')['weight_pct'].sum()
    sector_weights = sector_weights.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(9, 9))
    wedges, texts, autotexts = ax.pie(
        sector_weights,
        labels=sector_weights.index,
        autopct='%1.1f%%',
        pctdistance=0.8,
        wedgeprops=dict(width=0.5)
    )
    ax.set_title('Sector Allocation Across Equity Funds\\n(Aggregate, Dec 2025)')
    plt.savefig('../reports/charts/sector_donut.png', dpi=150)
    plt.close()

    print("EDA Workflow completed successfully. All charts saved to reports/charts/")

if __name__ == "__main__":
    run_eda_workflow()
