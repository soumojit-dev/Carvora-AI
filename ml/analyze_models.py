from pathlib import Path

import pandas as pd


DATA_PATH = Path("ml/data/car_data_cleaned.csv")


if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found at:\n{DATA_PATH.resolve()}"
    )


df = pd.read_csv(DATA_PATH)


print("\n" + "=" * 70)
print("CAR MODEL ANALYSIS")
print("=" * 70)

print(f"Total vehicles      : {len(df):,}")
print(f"Unique car names    : {df['name'].nunique():,}")
print(f"Unique brands       : {df['brand'].nunique():,}")


print("\n" + "=" * 70)
print("MOST COMMON CAR NAMES")
print("=" * 70)

print(
    df["name"]
    .value_counts()
    .head(20)
    .to_string()
)


print("\n" + "=" * 70)
print("NUMBER OF VEHICLE NAMES PER BRAND")
print("=" * 70)

brand_model_counts = (
    df.groupby("brand")["name"]
    .nunique()
    .sort_values(ascending=False)
)

print(
    brand_model_counts
    .head(20)
    .to_string()
)


print("\n" + "=" * 70)
print("AVERAGE PRICE BY TOP VEHICLE MODELS")
print("=" * 70)

top_models = (
    df["name"]
    .value_counts()
    .head(15)
    .index
)

model_prices = (
    df[df["name"].isin(top_models)]
    .groupby("name")["selling_price"]
    .agg(["count", "mean"])
    .sort_values("count", ascending=False)
)

model_prices["mean"] = model_prices["mean"].round(2)

print(model_prices.to_string())


print("\n" + "=" * 70)
print("MODEL ANALYSIS COMPLETE")
print("=" * 70)