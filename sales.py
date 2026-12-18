from pathlib import Path

import numpy as np
import pandas as pd


DATA_DIR = Path(__file__).resolve().parent
INPUT_FILE = DATA_DIR / "sales_performance - sales_performance.csv"
OUTPUT_FILE = DATA_DIR / "sales_performance_analyzed.csv"

def add_performance_columns(sales):
    revenue = sales["Revenue_Generated"].to_numpy(dtype=float, na_value=np.nan)
    target = sales["Sales_Target"].to_numpy(dtype=float, na_value=np.nan)
    can_rate = np.isfinite(revenue) & np.isfinite(target) & (target > 0)

    attainment = np.divide(
        revenue, target, out=np.full(revenue.shape, np.nan), where=can_rate
    )
    sales["Sales_Efficiency_Pct"] = attainment * 100

    # Use whole percent bands, so 99.x% falls in the 99% band.
    performance = np.select(
        [can_rate & (revenue >= target), can_rate & (revenue >= 0.75 * target)],
        ["excellent", "good"],
        default="Needs improvement",
    )
    sales["Overall_Performance"] = pd.Series(
        performance, index=sales.index, dtype="string"
    ).where(can_rate)


def main():
    sales = pd.read_csv(INPUT_FILE)
    print(f"Dataset shape: {sales.shape[0]} rows, {sales.shape[1]} columns")
    print(sales.head().to_string(index=False))

    measures = ["Revenue_Generated", "Calls_Made", "Leads_Generated", "Sales_Target"]
    median_fill = ["Working_Hours_Per_Day", "Customer_Satisfaction"]
    for column in measures + median_fill:
        sales[column] = pd.to_numeric(sales[column], errors="coerce").replace(
            [np.inf, -np.inf], np.nan
        )

    print("\nMissing values before cleaning")
    print(sales.isna().sum().to_string())

    for column in median_fill:
        observed = sales[column].dropna()
        if not observed.empty:
            sales[column] = sales[column].fillna(observed.median())

    for column in ["Training_Level", "Access_to_Resources"]:
        sales[column] = sales[column].fillna("Unknown")

    print("\nMissing values after cleaning")
    print(sales.isna().sum().to_string())

    # Use available observations for totals and averages, especially revenue.
    summary = {}
    for column in measures:
        values = sales[column].dropna().to_numpy(dtype=float)
        summary[column] = {
            "Records": values.size,
            "Total": np.sum(values) if values.size else np.nan,
            "Mean": np.mean(values) if values.size else np.nan,
        }

    print("\nRevenue, sales activity, and target summary")
    summary_table = pd.DataFrame.from_dict(summary, orient="index")
    print(summary_table.to_string(float_format="{:,.2f}".format))

    add_performance_columns(sales)
    print("\nEmployee performance counts")
    print(sales["Overall_Performance"].fillna("Unrated").value_counts().to_string())

    sales.to_csv(OUTPUT_FILE, index=False)
    print(f"\nSaved {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
