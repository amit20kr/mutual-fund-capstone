"""
recommender.py — Risk-based mutual fund recommendation engine.

Reads fund_scorecard.csv and fund_master.csv to recommend funds based on
the investor's risk tolerance (Low / Moderate / High).

Logic:
    - Low risk:  Debt funds + low-volatility equity (top Sharpe, lowest drawdown)
    - Moderate:  Balanced mix — mid-range Sharpe, moderate drawdown
    - High risk: Small/Mid Cap equity funds — highest CAGR, accepts high drawdown
"""

import pandas as pd
from pathlib import Path
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
PERF_DIR = BASE_DIR / "fund_performance"


def load_data():
    """Load scorecard and fund master, merge them."""
    scorecard = pd.read_csv(PERF_DIR / "fund_scorecard.csv")
    fund_master = pd.read_csv(DATA_DIR / "01_fund_master.csv")

    # Merge to get risk_category and sub_category
    merged = scorecard.merge(
        fund_master[["amfi_code", "risk_category", "sub_category", "fund_house"]],
        on="amfi_code",
        how="left",
    )
    return merged


def recommend_funds(risk_level: str, top_n: int = 5) -> pd.DataFrame:
    """
    Recommend top N funds for a given risk level.

    Parameters:
        risk_level: One of 'Low', 'Moderate', 'High'
        top_n: Number of funds to recommend (default 5)

    Returns:
        DataFrame with recommended funds and key metrics
    """
    df = load_data()

    if risk_level == "Low":
        # Prefer Debt funds, then lowest-drawdown equity
        candidates = df[
            (df["category"] == "Debt")
            | (df["risk_category"] == "Low")
        ].copy()
        # Sort by Sharpe (high is good) and max_drawdown (close to 0 is good)
        candidates = candidates.sort_values(
            ["sharpe_ratio", "max_drawdown"],
            ascending=[False, False],
        )

    elif risk_level == "Moderate":
        # Balanced: moderate risk, decent returns
        candidates = df[
            (df["risk_category"].isin(["Moderate", "Low"]))
        ].copy()
        candidates = candidates.sort_values("fund_score", ascending=False)

    elif risk_level == "High":
        # Aggressive: Small/Mid Cap equity, highest CAGR
        candidates = df[
            (df["category"] == "Equity") &
            df["sub_category"].str.contains(r"small|mid", case=False, na=False)
        ].copy()
        candidates = candidates.sort_values("cagr_3y", ascending=False)

    else:
        logging.error(f"Invalid risk level: {risk_level}. Use Low, Moderate, or High.")
        return pd.DataFrame()

    result = candidates.head(top_n)[
        [
            "scheme_name",
            "category",
            "cagr_3y",
            "sharpe_ratio",
            "sortino_ratio",
            "max_drawdown",
            "fund_score",
        ]
    ].copy()

    return result


def main():
    """Run the recommender for all three risk levels and print results."""
    for level in ["Low", "Moderate", "High"]:
        logging.info(f"\n{'='*60}")
        logging.info(f"  SIMULATED ranking for the {level.upper()} risk profile")
        logging.info(f"{'='*60}")
        recs = recommend_funds(level)
        if recs.empty:
            logging.info("  No suitable funds found.")
        else:
            for i, (_, row) in enumerate(recs.iterrows(), 1):
                logging.info(
                    f"  {i}. {row['scheme_name']}\n"
                    f"     Category: {row['category']} | "
                    f"3Y CAGR: {row['cagr_3y']:.1%} | "
                    f"Sharpe: {row['sharpe_ratio']:.3f} | "
                    f"Max DD: {row['max_drawdown']:.1%}"
                )
    logging.info("\nSimulated ranking completed.")


if __name__ == "__main__":
    main()
