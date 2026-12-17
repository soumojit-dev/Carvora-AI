from pathlib import Path
import re

import pandas as pd


# ============================================================
# Configuration
# ============================================================

RAW_DATA_PATH = Path("ml/data/car_data.csv")
CLEANED_DATA_PATH = Path("ml/data/car_data_cleaned.csv")


# ============================================================
# Helper Functions
# ============================================================

def extract_first_number(value):
    """
    Extract the first numerical value from a string.

    Examples:
        '23.4 kmpl'       -> 23.4
        '1197 CC'         -> 1197.0
        '88.5 bhp'        -> 88.5
        '113Nm@4500rpm'   -> 113.0
    """

    if pd.isna(value):
        return None

    match = re.search(r"\d+(?:\.\d+)?", str(value))

    if match:
        return float(match.group())

    return None


def clean_text_column(series):
    """
    Standardize text values by:
    - converting to string
    - removing leading/trailing spaces
    - replacing repeated whitespace
    """

    return (
        series
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )


# ============================================================
# Load Raw Dataset
# ============================================================

if not RAW_DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found:\n{RAW_DATA_PATH.resolve()}"
    )

df = pd.read_csv(RAW_DATA_PATH)


print("\n" + "=" * 70)
print("RAW DATASET")
print("=" * 70)

print(f"Rows before cleaning    : {len(df)}")
print(f"Columns                 : {len(df.columns)}")
print(f"Duplicate rows          : {df.duplicated().sum()}")


# ============================================================
# Standardize Column Names
# ============================================================

df.columns = (
    df.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
)


# ============================================================
# Remove Duplicate Rows
# ============================================================

duplicates_before = df.duplicated().sum()

df = df.drop_duplicates().reset_index(drop=True)

print(f"\nDuplicates removed      : {duplicates_before}")
print(f"Rows after deduplication: {len(df)}")


# ============================================================
# Clean Text Columns
# ============================================================

text_columns = [
    "name",
    "fuel",
    "seller_type",
    "transmission",
    "owner",
]

for column in text_columns:
    if column in df.columns:
        df[column] = clean_text_column(df[column])


# ============================================================
# Create Brand Feature
# ============================================================

if "name" in df.columns:
    df["brand"] = (
        df["name"]
        .str.split()
        .str[0]
        .str.strip()
    )


# ============================================================
# Convert Numeric Columns
# ============================================================

# Simple numeric columns
numeric_columns = [
    "year",
    "selling_price",
    "km_driven",
    "seats",
]

for column in numeric_columns:
    if column in df.columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )


# ============================================================
# Extract Numbers From Vehicle Specification Columns
# ============================================================

specification_columns = [
    "mileage",
    "engine",
    "max_power",
    "torque",
]

for column in specification_columns:
    if column in df.columns:
        df[column] = df[column].apply(extract_first_number)


# ============================================================
# Remove Rows Without Target Price
# ============================================================

before_target_cleanup = len(df)

df = df.dropna(
    subset=["selling_price"]
).reset_index(drop=True)

removed_target_rows = (
    before_target_cleanup - len(df)
)

print(
    f"Rows removed due to missing selling price: "
    f"{removed_target_rows}"
)


# ============================================================
# Missing Value Report
# ============================================================

print("\n" + "=" * 70)
print("MISSING VALUES AFTER BASIC CLEANING")
print("=" * 70)

missing_report = pd.DataFrame({
    "Missing Values": df.isna().sum(),
    "Missing %": (
        df.isna().mean() * 100
    ).round(2),
})

print(
    missing_report[
        missing_report["Missing Values"] > 0
    ].to_string()
)


# ============================================================
# Dataset Summary
# ============================================================

print("\n" + "=" * 70)
print("CLEANED DATASET SUMMARY")
print("=" * 70)

print(f"Rows    : {df.shape[0]}")
print(f"Columns : {df.shape[1]}")


# ============================================================
# Save Cleaned Dataset
# ============================================================

df.to_csv(
    CLEANED_DATA_PATH,
    index=False
)


print("\n" + "=" * 70)
print("CLEANING COMPLETE")
print("=" * 70)

print(
    f"Cleaned dataset saved to:\n"
    f"{CLEANED_DATA_PATH.resolve()}"
)


# ============================================================
# Preview
# ============================================================

print("\n" + "=" * 70)
print("CLEANED DATA PREVIEW")
print("=" * 70)

print(df.head().to_string())