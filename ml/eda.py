from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


# ============================================================
# Configuration
# ============================================================

DATA_PATH = Path("ml/data/car_data_cleaned.csv")
OUTPUT_DIR = Path("ml/eda_outputs")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# Load Dataset
# ============================================================

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Cleaned dataset not found at:\n{DATA_PATH.resolve()}"
    )

df = pd.read_csv(DATA_PATH)


print("\n" + "=" * 70)
print("EXPLORATORY DATA ANALYSIS")
print("=" * 70)

print(f"Rows    : {df.shape[0]}")
print(f"Columns : {df.shape[1]}")


# ============================================================
# Target Statistics
# ============================================================

print("\n" + "=" * 70)
print("SELLING PRICE STATISTICS")
print("=" * 70)

print(df["selling_price"].describe().to_string())


# ============================================================
# 1. Selling Price Distribution
# ============================================================

plt.figure(figsize=(10, 6))

plt.hist(
    df["selling_price"].dropna(),
    bins=50,
    edgecolor="black"
)

plt.title("Distribution of Car Selling Prices")
plt.xlabel("Selling Price")
plt.ylabel("Number of Cars")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "price_distribution.png",
    dpi=150
)

plt.close()


# ============================================================
# 2. Year vs Selling Price
# ============================================================

plt.figure(figsize=(10, 6))

plt.scatter(
    df["year"],
    df["selling_price"],
    alpha=0.35
)

plt.title("Manufacturing Year vs Selling Price")
plt.xlabel("Manufacturing Year")
plt.ylabel("Selling Price")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "year_vs_price.png",
    dpi=150
)

plt.close()


# ============================================================
# 3. Kilometers Driven vs Selling Price
# ============================================================

plt.figure(figsize=(10, 6))

plt.scatter(
    df["km_driven"],
    df["selling_price"],
    alpha=0.35
)

plt.title("Kilometers Driven vs Selling Price")
plt.xlabel("Kilometers Driven")
plt.ylabel("Selling Price")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "km_vs_price.png",
    dpi=150
)

plt.close()


# ============================================================
# 4. Average Price by Fuel Type
# ============================================================

fuel_prices = (
    df.groupby("fuel")["selling_price"]
    .mean()
    .sort_values(ascending=False)
)

plt.figure(figsize=(9, 6))

plt.bar(
    fuel_prices.index.astype(str),
    fuel_prices.values
)

plt.title("Average Selling Price by Fuel Type")
plt.xlabel("Fuel Type")
plt.ylabel("Average Selling Price")

plt.xticks(rotation=30)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "fuel_vs_price.png",
    dpi=150
)

plt.close()


# ============================================================
# 5. Average Price by Transmission
# ============================================================

transmission_prices = (
    df.groupby("transmission")["selling_price"]
    .mean()
    .sort_values(ascending=False)
)

plt.figure(figsize=(8, 6))

plt.bar(
    transmission_prices.index.astype(str),
    transmission_prices.values
)

plt.title("Average Selling Price by Transmission")
plt.xlabel("Transmission")
plt.ylabel("Average Selling Price")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "transmission_vs_price.png",
    dpi=150
)

plt.close()


# ============================================================
# 6. Correlation Matrix
# ============================================================

numeric_columns = [
    "year",
    "selling_price",
    "km_driven",
    "mileage",
    "engine",
    "max_power",
    "torque",
    "seats",
]

numeric_columns = [
    column
    for column in numeric_columns
    if column in df.columns
]

correlation = df[numeric_columns].corr()

plt.figure(figsize=(11, 8))

plt.imshow(
    correlation,
    interpolation="nearest",
    aspect="auto"
)

plt.colorbar(label="Correlation")

plt.xticks(
    range(len(correlation.columns)),
    correlation.columns,
    rotation=45,
    ha="right"
)

plt.yticks(
    range(len(correlation.columns)),
    correlation.columns
)

plt.title("Numerical Feature Correlation Matrix")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "correlation_matrix.png",
    dpi=150
)

plt.close()


# ============================================================
# Print Correlations With Target
# ============================================================

print("\n" + "=" * 70)
print("CORRELATION WITH SELLING PRICE")
print("=" * 70)

target_correlation = (
    correlation["selling_price"]
    .sort_values(ascending=False)
)

print(target_correlation.to_string())


# ============================================================
# Dataset Information
# ============================================================

print("\n" + "=" * 70)
print("DATASET INFORMATION")
print("=" * 70)

print("\nMissing values:")

print(
    df.isna()
    .sum()
    .sort_values(ascending=False)
    .to_string()
)


# ============================================================
# Output
# ============================================================

print("\n" + "=" * 70)
print("EDA COMPLETE")
print("=" * 70)

print(
    f"Charts saved in:\n"
    f"{OUTPUT_DIR.resolve()}"
)

print("\nGenerated files:")

for file in sorted(OUTPUT_DIR.glob("*.png")):
    print(f" - {file.name}")