from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# ============================================================
# Configuration
# ============================================================

DATA_PATH = Path("ml/data/car_data_cleaned.csv")
MODEL_DIR = Path("ml/models")

MODEL_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# Load Dataset
# ============================================================

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Cleaned dataset not found at:\n{DATA_PATH.resolve()}"
    )

df = pd.read_csv(DATA_PATH)

print("\n" + "=" * 70)
print("CAR PRICE MODEL TRAINING - MODEL AWARE VERSION")
print("=" * 70)

print(f"Dataset shape : {df.shape}")
print(f"Unique names  : {df['name'].nunique():,}")
print(f"Unique brands : {df['brand'].nunique():,}")


# ============================================================
# Features
# ============================================================

features = [
    "name",
    "year",
    "km_driven",
    "fuel",
    "seller_type",
    "transmission",
    "owner",
    "mileage",
    "engine",
    "max_power",
    "torque",
    "seats",
    "brand",
]

target = "selling_price"


# ============================================================
# Validate Columns
# ============================================================

missing_features = [
    column
    for column in features
    if column not in df.columns
]

if missing_features:
    raise ValueError(
        f"Missing feature columns: {missing_features}"
    )

if target not in df.columns:
    raise ValueError(
        f"Target column '{target}' not found."
    )


# ============================================================
# Create X and y
# ============================================================

X = df[features].copy()
y = df[target].copy()


# ============================================================
# Remove Invalid Target Values
# ============================================================

valid_target_mask = (
    y.notna()
    & np.isfinite(y)
    & (y > 0)
)

X = X.loc[valid_target_mask].reset_index(drop=True)
y = y.loc[valid_target_mask].reset_index(drop=True)


print(f"Rows used for training: {len(X):,}")


# ============================================================
# Train/Test Split
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
)


print(f"Training rows: {len(X_train):,}")
print(f"Testing rows : {len(X_test):,}")


# ============================================================
# Feature Groups
# ============================================================

numeric_features = [
    "year",
    "km_driven",
    "mileage",
    "engine",
    "max_power",
    "torque",
    "seats",
]

categorical_features = [
    "name",
    "fuel",
    "seller_type",
    "transmission",
    "owner",
    "brand",
]


# ============================================================
# Numeric Preprocessing
# ============================================================

numeric_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="median"),
        ),
    ]
)


# ============================================================
# Categorical Preprocessing
# ============================================================

categorical_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="most_frequent"),
        ),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore",
                min_frequency=5,
                sparse_output=True,
            ),
        ),
    ]
)


# ============================================================
# Combined Preprocessor
# ============================================================

preprocessor = ColumnTransformer(
    transformers=[
        (
            "numeric",
            numeric_pipeline,
            numeric_features,
        ),
        (
            "categorical",
            categorical_pipeline,
            categorical_features,
        ),
    ]
)


# ============================================================
# Models
# ============================================================

models = {
    "Random Forest": RandomForestRegressor(
        n_estimators=300,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42,
        n_jobs=-1,
    ),

    "Extra Trees": ExtraTreesRegressor(
        n_estimators=300,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42,
        n_jobs=-1,
    ),
}


# ============================================================
# Train Models
# ============================================================

results = []
trained_pipelines = {}


for model_name, model in models.items():

    print("\n" + "-" * 70)
    print(f"Training: {model_name}")
    print("-" * 70)

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor,
            ),
            (
                "model",
                model,
            ),
        ]
    )

    # --------------------------------------------------------
    # Train
    # --------------------------------------------------------

    pipeline.fit(
        X_train,
        y_train,
    )

    # --------------------------------------------------------
    # Predict
    # --------------------------------------------------------

    predictions = pipeline.predict(
        X_test
    )

    # --------------------------------------------------------
    # Metrics
    # --------------------------------------------------------

    mae = mean_absolute_error(
        y_test,
        predictions,
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions,
        )
    )

    r2 = r2_score(
        y_test,
        predictions,
    )

    results.append(
        {
            "Model": model_name,
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2,
        }
    )

    trained_pipelines[model_name] = pipeline

    print(f"MAE  : ₹{mae:,.2f}")
    print(f"RMSE : ₹{rmse:,.2f}")
    print(f"R²   : {r2:.4f}")


# ============================================================
# Model Comparison
# ============================================================

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    by="MAE",
    ascending=True,
).reset_index(drop=True)


print("\n" + "=" * 70)
print("MODEL COMPARISON")
print("=" * 70)

print(results_df.to_string(index=False))


# ============================================================
# Select Best Model
# ============================================================

best_model_name = results_df.iloc[0]["Model"]

best_pipeline = trained_pipelines[
    best_model_name
]


print("\n" + "=" * 70)
print("SELECTED MODEL")
print("=" * 70)

print(
    f"Best model by MAE: {best_model_name}"
)


# ============================================================
# Save Production Pipeline
# ============================================================

model_path = (
    MODEL_DIR
    / "car_price_model.joblib"
)

joblib.dump(
    best_pipeline,
    model_path,
)


# ============================================================
# Save Comparison
# ============================================================

results_path = (
    MODEL_DIR
    / "model_comparison.csv"
)

results_df.to_csv(
    results_path,
    index=False,
)


# ============================================================
# Save Feature Configuration
# ============================================================

feature_config = {
    "features": features,
    "target": target,
    "numeric_features": numeric_features,
    "categorical_features": categorical_features,
    "model": best_model_name,
    "name_min_frequency": 5,
}

joblib.dump(
    feature_config,
    MODEL_DIR / "feature_config.joblib",
)


# ============================================================
# Final Summary
# ============================================================

best_row = results_df.iloc[0]


print("\n" + "=" * 70)
print("MODEL SAVED")
print("=" * 70)

print(
    f"Pipeline:\n"
    f"{model_path.resolve()}"
)

print(
    f"\nComparison:\n"
    f"{results_path.resolve()}"
)

print("\n" + "=" * 70)
print("FINAL RESULTS")
print("=" * 70)

print(f"Best model : {best_model_name}")
print(f"MAE        : ₹{best_row['MAE']:,.2f}")
print(f"RMSE       : ₹{best_row['RMSE']:,.2f}")
print(f"R²         : {best_row['R2']:.4f}")

print("\n" + "=" * 70)
print("TRAINING COMPLETE")
print("=" * 70)