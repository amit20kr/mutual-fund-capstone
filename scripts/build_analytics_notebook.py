import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

code_cells = [
    """
# Fund Performance Analytics
This notebook calculates key performance metrics for 40 mutual fund schemes.
""",
    """
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import os
import warnings
warnings.filterwarnings('ignore')

# Set plotting style
sns.set_theme(style="whitegrid")
""",
    """
# 1. Load Data
data_dir = '../data/processed'
output_dir = '.'

nav_df = pd.read_csv(os.path.join(data_dir, '02_nav_history.csv'), parse_dates=['date'])
funds_df = pd.read_csv(os.path.join(data_dir, '01_fund_master.csv'))
benchmarks_df = pd.read_csv(os.path.join(data_dir, '10_benchmark_indices.csv'), parse_dates=['date'])

# Ensure data is sorted
nav_df = nav_df.sort_values(by=['amfi_code', 'date'])
benchmarks_df = benchmarks_df.sort_values(by=['index_name', 'date'])
""",
    """
# 2. Compute Daily Returns
nav_df['daily_return'] = nav_df.groupby('amfi_code')['nav'].pct_change()

# Validate distribution (quick descriptive stats)
print("Daily Return Distribution:")
print(nav_df['daily_return'].describe())
""",
    """
# 3. Compute CAGR for 1yr, 3yr, 5yr
end_date = nav_df['date'].max()

def calculate_cagr(df, periods_years):
    start_date = end_date - pd.DateOffset(years=periods_years)
    
    # Get NAV at start date (or closest after)
    start_navs = df[df['date'] >= start_date].groupby('amfi_code').first()[['date', 'nav']].rename(columns={'nav': f'nav_start_{periods_years}y', 'date': f'start_date_{periods_years}y'})
    
    # Get NAV at end date
    end_navs = df[df['date'] <= end_date].groupby('amfi_code').last()[['date', 'nav']].rename(columns={'nav': f'nav_end_{periods_years}y', 'date': f'end_date_{periods_years}y'})
    
    merged = start_navs.join(end_navs)
    
    merged['days'] = (merged[f'end_date_{periods_years}y'] - merged[f'start_date_{periods_years}y']).dt.days
    merged[f'cagr_{periods_years}y'] = (merged[f'nav_end_{periods_years}y'] / merged[f'nav_start_{periods_years}y']) ** (365.25 / merged['days']) - 1
    
    return merged[[f'cagr_{periods_years}y']]

cagr_1y = calculate_cagr(nav_df, 1)
cagr_3y = calculate_cagr(nav_df, 3)
cagr_5y = calculate_cagr(nav_df, 5)

cagr_df = cagr_1y.join(cagr_3y).join(cagr_5y).reset_index()
""",
    """
# 4. Risk Metrics: Sharpe Ratio & Sortino Ratio
risk_free_rate = 0.065 # 6.5% RBI repo rate proxy
daily_rf = (1 + risk_free_rate)**(1/252) - 1

def calc_risk_metrics(group):
    returns = group['daily_return'].dropna()
    if len(returns) == 0:
        return pd.Series({'sharpe_ratio': np.nan, 'sortino_ratio': np.nan})
    
    excess_returns = returns - daily_rf
    mean_excess_return = excess_returns.mean() * 252
    
    std_dev = returns.std() * np.sqrt(252)
    
    downside_returns = returns[returns < 0]
    downside_std = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else np.nan
    
    sharpe = mean_excess_return / std_dev if std_dev != 0 else np.nan
    sortino = mean_excess_return / downside_std if (not np.isnan(downside_std) and downside_std != 0) else np.nan
    
    return pd.Series({'sharpe_ratio': sharpe, 'sortino_ratio': sortino})

risk_metrics_df = nav_df.groupby('amfi_code').apply(calc_risk_metrics).reset_index()
""",
    """
# 5. Alpha and Beta (OLS regression vs Nifty 100)
nifty100 = benchmarks_df[benchmarks_df['index_name'] == 'NIFTY100'].copy()
if nifty100.empty:
    nifty100 = benchmarks_df[benchmarks_df['index_name'] == 'NIFTY50'].copy()

nifty100['bench_return'] = nifty100['close_value'].pct_change()
nifty100 = nifty100[['date', 'bench_return']].dropna()

def calc_alpha_beta(group):
    merged = pd.merge(group[['date', 'daily_return']], nifty100, on='date').dropna()
    if len(merged) < 2:
        return pd.Series({'alpha': np.nan, 'beta': np.nan})
    
    slope, intercept, r_value, p_value, std_err = stats.linregress(merged['bench_return'], merged['daily_return'])
    
    alpha = intercept * 252
    beta = slope
    return pd.Series({'alpha': alpha, 'beta': beta})

alpha_beta_df = nav_df.groupby('amfi_code').apply(calc_alpha_beta).reset_index()

alpha_beta_df.to_csv(os.path.join(output_dir, 'alpha_beta.csv'), index=False)
""",
    """
# 6. Maximum Drawdown
def calc_max_drawdown(group):
    group = group.sort_values('date')
    running_max = group['nav'].cummax()
    drawdown = (group['nav'] / running_max) - 1
    
    max_dd = drawdown.min()
    
    if pd.isna(max_dd) or len(drawdown) == 0:
        worst_date = pd.NaT
    else:
        # idxmin gives the index in the original dataframe
        worst_date = group.loc[drawdown.idxmin(), 'date']
        
    return pd.Series({'max_drawdown': max_dd, 'worst_dd_date': worst_date})

drawdown_df = nav_df.groupby('amfi_code').apply(calc_max_drawdown).reset_index()
""",
    """
# 7. Fund Scorecard
scorecard_df = funds_df[['amfi_code', 'scheme_name', 'category', 'expense_ratio_pct']].copy()
scorecard_df = scorecard_df.merge(cagr_df, on='amfi_code', how='left')
scorecard_df = scorecard_df.merge(risk_metrics_df, on='amfi_code', how='left')
scorecard_df = scorecard_df.merge(alpha_beta_df, on='amfi_code', how='left')
scorecard_df = scorecard_df.merge(drawdown_df, on='amfi_code', how='left')

scorecard_df['rank_3yr_ret'] = scorecard_df['cagr_3y'].rank(ascending=True, pct=True) * 100
scorecard_df['rank_sharpe'] = scorecard_df['sharpe_ratio'].rank(ascending=True, pct=True) * 100
scorecard_df['rank_alpha'] = scorecard_df['alpha'].rank(ascending=True, pct=True) * 100
scorecard_df['rank_expense'] = scorecard_df['expense_ratio_pct'].rank(ascending=False, pct=True) * 100 
scorecard_df['rank_max_dd'] = scorecard_df['max_drawdown'].rank(ascending=True, pct=True) * 100 

scorecard_df['fund_score'] = (
    0.30 * scorecard_df['rank_3yr_ret'] +
    0.25 * scorecard_df['rank_sharpe'] +
    0.20 * scorecard_df['rank_alpha'] +
    0.15 * scorecard_df['rank_expense'] +
    0.10 * scorecard_df['rank_max_dd']
)

scorecard_df.to_csv(os.path.join(output_dir, 'fund_scorecard.csv'), index=False)
""",
    """
# 8. Benchmark Comparison Chart
top_5_funds = scorecard_df.nlargest(5, 'fund_score')['amfi_code'].tolist()

start_date_3y = end_date - pd.DateOffset(years=3)

plot_navs = nav_df[(nav_df['amfi_code'].isin(top_5_funds)) & (nav_df['date'] >= start_date_3y)]
plot_benchmarks = benchmarks_df[(benchmarks_df['index_name'].isin(['NIFTY50', 'NIFTY100'])) & (benchmarks_df['date'] >= start_date_3y)].copy()

plt.figure(figsize=(14, 7))

for amfi in top_5_funds:
    fund_data = plot_navs[plot_navs['amfi_code'] == amfi].sort_values('date')
    if not fund_data.empty:
        scheme_name = funds_df[funds_df['amfi_code'] == amfi]['scheme_name'].iloc[0]
        fund_data['normalized'] = (fund_data['nav'] / fund_data['nav'].iloc[0]) * 100
        plt.plot(fund_data['date'], fund_data['normalized'], label=f"{scheme_name[:30]}...")

for b_name in plot_benchmarks['index_name'].unique():
    b_data = plot_benchmarks[plot_benchmarks['index_name'] == b_name].sort_values('date')
    if not b_data.empty:
        b_data['normalized'] = (b_data['close_value'] / b_data['close_value'].iloc[0]) * 100
        plt.plot(b_data['date'], b_data['normalized'], linewidth=2, linestyle='--', color='black' if '50' in b_name else 'grey', label=f"Benchmark: {b_name}")

plt.title('Top 5 Funds vs Benchmarks (3 Years) - Normalized to 100')
plt.xlabel('Date')
plt.ylabel('Normalized Value')
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'benchmark_comparison.png'), dpi=300)
plt.show()

te_results = []
for amfi in top_5_funds:
    f_data = nav_df[nav_df['amfi_code'] == amfi][['date', 'daily_return']].dropna()
    merged = pd.merge(f_data, nifty100, on='date').dropna()
    if not merged.empty:
        te = (merged['daily_return'] - merged['bench_return']).std() * np.sqrt(252)
        te_results.append({'amfi_code': amfi, 'tracking_error': te})

te_df = pd.DataFrame(te_results)
print("Tracking Error for Top 5 Funds:")
print(te_df.merge(funds_df[['amfi_code', 'scheme_name']], on='amfi_code'))
"""
]

for cell_content in code_cells:
    if cell_content.strip().startswith('# Fund Performance Analytics'):
        nb.cells.append(nbf.v4.new_markdown_cell(cell_content.strip()))
    else:
        nb.cells.append(nbf.v4.new_code_cell(cell_content.strip()))

with open('fund_performance/Performance_Analytics.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
