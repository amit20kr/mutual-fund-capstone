import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

cells = []

# 1. Setup
cells.append(nbf.v4.new_markdown_cell("""# Day 6: Advanced Analytics & Financial Modeling
This notebook covers downside risk (VaR/CVaR), monthly cohort analysis, SIP continuity, fund concentration, a recommender demo, and advanced financial models (Monte Carlo, Markowitz)."""))

cells.append(nbf.v4.new_code_cell("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
import sys
sys.path.append('../scripts')
warnings.filterwarnings('ignore')

sns.set_theme(style="whitegrid")
data_dir = '../data/processed'
raw_dir = '../data/raw'
"""))

# 2. VaR / CVaR Analysis
cells.append(nbf.v4.new_markdown_cell("## 1. Downside Risk: Value at Risk (VaR) & CVaR"))
cells.append(nbf.v4.new_code_cell("""var_cvar = pd.read_csv(f'{data_dir}/var_cvar_report.csv')
var_cvar = var_cvar.sort_values('VaR_95')

plt.figure(figsize=(12, 6))
top_10 = var_cvar.head(10)
bottom_10 = var_cvar.tail(10)
plot_df = pd.concat([top_10, bottom_10])

sns.barplot(data=plot_df, x='VaR_95', y='scheme_name', palette='coolwarm')
plt.title('95% Daily VaR for Top/Bottom 10 Funds (Most Negative is Highest Risk)')
plt.xlabel('Daily Value at Risk (95%)')
plt.ylabel('')
plt.tight_layout()
plt.show()
"""))

# 3. Monthly Cohort Analysis
cells.append(nbf.v4.new_markdown_cell("## 2. Monthly Cohort Analysis (Retention / Acquisition)"))
cells.append(nbf.v4.new_code_cell("""# Rebuilding cohort analysis as monthly acquisition cohorts
txns = pd.read_csv(f'{raw_dir}/08_investor_transactions.csv')
txns['date'] = pd.to_datetime(txns['date'], format='mixed', dayfirst=True)

# Define acquisition month (first transaction month)
txns['txn_month'] = txns['date'].dt.to_period('M')
cohorts = txns.groupby('investor_id')['txn_month'].min().reset_index()
cohorts.columns = ['investor_id', 'acquisition_cohort']

txns = txns.merge(cohorts, on='investor_id')
txns['cohort_age_months'] = (txns['txn_month'] - txns['acquisition_cohort']).apply(lambda x: x.n)

# Build retention matrix
cohort_group = txns.groupby(['acquisition_cohort', 'cohort_age_months'])['investor_id'].nunique().reset_index()
cohort_pivot = cohort_group.pivot(index='acquisition_cohort', columns='cohort_age_months', values='investor_id')

# Convert to percentages
cohort_sizes = cohort_pivot.iloc[:, 0]
retention_matrix = cohort_pivot.divide(cohort_sizes, axis=0) * 100

plt.figure(figsize=(14, 8))
# Showing top 15 cohorts for visibility
sns.heatmap(retention_matrix.iloc[:15, :12], annot=True, fmt='.0f', cmap='Blues', vmin=0, vmax=100)
plt.title('Monthly Investor Retention Cohorts (First 12 Months)')
plt.ylabel('Acquisition Cohort (Month)')
plt.xlabel('Months Since Acquisition')
plt.show()
"""))

# 4. Rolling Sharpe
cells.append(nbf.v4.new_markdown_cell("## 3. Rolling Sharpe Ratio (90-day)"))
cells.append(nbf.v4.new_code_cell("""rolling_sharpe = pd.read_csv(f'{data_dir}/rolling_sharpe_90d.csv', parse_dates=['date'])
rolling_sharpe.set_index('date', inplace=True)
rolling_sharpe = rolling_sharpe.dropna(how='all')

plt.figure(figsize=(14, 6))
for col in rolling_sharpe.columns:
    plt.plot(rolling_sharpe.index, rolling_sharpe[col], label=f'AMFI {col}', alpha=0.8)
plt.axhline(0, color='black', linestyle='--')
plt.title('90-Day Rolling Sharpe Ratio (Top 5 Funds)')
plt.legend()
plt.show()
"""))

# 5. SIP Continuity
cells.append(nbf.v4.new_markdown_cell("## 4. SIP Continuity & At-Risk Investors"))
cells.append(nbf.v4.new_code_cell("""sip_cont = pd.read_csv(f'{data_dir}/sip_continuity.csv')

plt.figure(figsize=(8, 5))
sns.histplot(sip_cont['avg_gap_days'], bins=50, kde=True)
plt.axvline(30, color='g', linestyle='--', label='Monthly Target (30 days)')
plt.axvline(60, color='r', linestyle='--', label='At-Risk Threshold (60 days)')
plt.title('Distribution of Average Gap Days Between SIPs')
plt.legend()
plt.show()

print(f"Total SIP Investors: {len(sip_cont)}")
print(f"At-Risk Investors (>60 days gap): {sip_cont['at_risk'].sum()} ({(sip_cont['at_risk'].sum()/len(sip_cont))*100:.1f}%)")
"""))

# 6. HHI Sector Concentration
cells.append(nbf.v4.new_markdown_cell("## 5. Fund Sector Concentration (HHI)"))
cells.append(nbf.v4.new_code_cell("""hhi = pd.read_csv(f'{data_dir}/sector_hhi.csv')

plt.figure(figsize=(10, 6))
sns.histplot(hhi['HHI'], bins=20, kde=True, color='purple')
plt.title('Distribution of Herfindahl-Hirschman Index (HHI) for Sector Concentration')
plt.xlabel('HHI Score (Higher = More Concentrated)')
plt.show()
"""))

# 7. Recommender Demo
cells.append(nbf.v4.new_markdown_cell("## 6. Recommender Engine Demo"))
cells.append(nbf.v4.new_code_cell("""# Using the recommender.py module
from recommender import recommend_funds

print("Recommendations for LOW Risk Appetite:")
print(recommend_funds('Low', top_n=3).to_string(index=False))
print("\\nRecommendations for HIGH Risk Appetite:")
print(recommend_funds('High', top_n=3).to_string(index=False))
"""))

# 8. Monte Carlo
cells.append(nbf.v4.new_markdown_cell("""## 7. Monte Carlo Simulation (5-Year NAV Projection)
**DISCLAIMER**: Projected bands are artifacts of the simulated return distribution using Geometric Brownian Motion, not real forecasts. The underlying NAV data uses synthetic correlations."""))
cells.append(nbf.v4.new_code_cell("""returns_df = pd.read_csv(f'{data_dir}/returns_computed.csv', parse_dates=['date'])
sbi_bluechip = returns_df[returns_df['amfi_code'] == 119551]['daily_return'].dropna().values

n_days = 252 * 5
n_simulations = 1000
mu = np.mean(sbi_bluechip)
sigma = np.std(sbi_bluechip)

last_nav = 100 # Normalized to 100

simulated_paths = np.zeros((n_days, n_simulations))
simulated_paths[0] = last_nav

for t in range(1, n_days):
    random_shocks = np.random.normal(0, 1, n_simulations)
    simulated_paths[t] = simulated_paths[t-1] * np.exp((mu - 0.5 * sigma**2) + sigma * random_shocks)

percentile_10 = np.percentile(simulated_paths, 10, axis=1)
percentile_50 = np.percentile(simulated_paths, 50, axis=1)
percentile_90 = np.percentile(simulated_paths, 90, axis=1)

plt.figure(figsize=(12, 6))
plt.plot(percentile_50, color='blue', label='Median (50th Pctl)')
plt.fill_between(range(n_days), percentile_10, percentile_90, color='blue', alpha=0.2, label='10th-90th Pctl Band')
plt.title('Monte Carlo Simulation: 5-Year NAV Projection (SBI Bluechip - Normalized)')
plt.xlabel('Trading Days')
plt.ylabel('Simulated NAV')
plt.legend()
plt.show()
"""))

# 9. Markowitz Efficient Frontier
cells.append(nbf.v4.new_markdown_cell("""## 8. Markowitz Efficient Frontier (Portfolio Optimization)
**DISCLAIMER**: Optimized weights are artifacts of the simulated return distribution, not real forecasts.
*Note: Selected 5 diverse funds (Large Cap, Mid Cap, Small Cap, Short Term Debt, Gilt) to ensure a meaningful spread and covariance structure.*"""))
cells.append(nbf.v4.new_code_cell("""from scipy.optimize import minimize

# Diverse selection for correlation spread
diverse_funds = [100016, 119094, 119599, 100025, 118636] 
df_diverse = returns_df[returns_df['amfi_code'].isin(diverse_funds)]
wide_returns = df_diverse.pivot(index='date', columns='amfi_code', values='daily_return').dropna()

mean_returns = wide_returns.mean() * 252
cov_matrix = wide_returns.cov() * 252
num_assets = len(diverse_funds)
risk_free_rate = 0.065

def portfolio_performance(weights, mean_returns, cov_matrix):
    returns = np.sum(mean_returns * weights)
    std = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
    return returns, std

def neg_sharpe_ratio(weights, mean_returns, cov_matrix, risk_free_rate):
    p_ret, p_std = portfolio_performance(weights, mean_returns, cov_matrix)
    return -(p_ret - risk_free_rate) / p_std

constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
bounds = tuple((0.0, 1.0) for asset in range(num_assets))
init_guess = num_assets * [1. / num_assets]

opt_sharpe = minimize(neg_sharpe_ratio, init_guess, args=(mean_returns, cov_matrix, risk_free_rate), method='SLSQP', bounds=bounds, constraints=constraints)

def portfolio_volatility(weights, mean_returns, cov_matrix):
    return portfolio_performance(weights, mean_returns, cov_matrix)[1]

opt_var = minimize(portfolio_volatility, init_guess, args=(mean_returns, cov_matrix), method='SLSQP', bounds=bounds, constraints=constraints)

# Generate random portfolios for the plot
num_portfolios = 5000
results = np.zeros((3, num_portfolios))
for i in range(num_portfolios):
    weights = np.random.random(num_assets)
    weights /= np.sum(weights)
    p_ret, p_std = portfolio_performance(weights, mean_returns, cov_matrix)
    results[0,i] = p_std
    results[1,i] = p_ret
    results[2,i] = (p_ret - risk_free_rate) / p_std

plt.figure(figsize=(10, 7))
plt.scatter(results[0,:], results[1,:], c=results[2,:], cmap='viridis', marker='o', s=10, alpha=0.5)
plt.colorbar(label='Sharpe Ratio')
plt.scatter(portfolio_performance(opt_sharpe.x, mean_returns, cov_matrix)[1], portfolio_performance(opt_sharpe.x, mean_returns, cov_matrix)[0], marker='*', color='r', s=200, label='Max Sharpe')
plt.scatter(portfolio_performance(opt_var.x, mean_returns, cov_matrix)[1], portfolio_performance(opt_var.x, mean_returns, cov_matrix)[0], marker='*', color='g', s=200, label='Min Volatility')
plt.title('Efficient Frontier (5 Diverse Funds)')
plt.xlabel('Annualized Volatility (Std Dev)')
plt.ylabel('Annualized Return')
plt.legend()
plt.show()

print("Max Sharpe Portfolio Weights:")
for i, w in enumerate(opt_sharpe.x):
    print(f"AMFI {diverse_funds[i]}: {w*100:.1f}%")
"""))

for cell in cells:
    nb.cells.append(cell)

with open('notebooks/05_advanced_analytics.ipynb', 'w') as f:
    nbf.write(nb, f)
print("Notebook generated successfully.")
