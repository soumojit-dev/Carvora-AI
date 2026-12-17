from pathlib import Path

import joblib
import pandas as pd


# ============================================================
# Configuration
# ============================================================

MODEL_PATH = Path("ml/models/car_price_model.joblib")


# ============================================================
# Load Model
# ============================================================

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Model not found at:\n{MODEL_PATH.resolve()}"
    )

model = joblib.load(MODEL_PATH)


# ============================================================
# Sample Car
# ============================================================

sample_car = pd.DataFrame(
    [
        {
            "year": 2018,
            "km_driven": 45000,
            "fuel": "Petrol",
            "seller_type": "Individual",
            "transmission": "Manual",
            "owner": "First Owner",
            "mileage": 20.0,
            "engine": 1197.0,
            "max_power": 82.0,
            "torque": 113.0,
            "seats": 5.0,
            "brand": "Maruti",
        }
    ]
)


# ============================================================
# Predict
# ============================================================

prediction = model.predict(sample_car)[0]


# ============================================================
# Display Result
# ============================================================

print("\n" + "=" * 60)
print("CAR PRICE PREDICTION TEST")
print("=" * 60)

print("\nInput vehicle:")
print(sample_car.to_string(index=False))

print("\n" + "-" * 60)

print(
    f"Predicted selling price: ₹{prediction:,.0f}"
)

print("=" * 60)