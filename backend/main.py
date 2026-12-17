from pathlib import Path
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Optional
import os
import re
import time

import joblib
import pandas as pd
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Load secrets from backend/.env without overriding environment variables
# already supplied by the shell or deployment platform.
load_dotenv(BASE_DIR / ".env")

MODEL_PATH = (
    BASE_DIR.parent
    / "ml"
    / "models"
    / "car_price_model.joblib"
)

DATA_PATH = (
    BASE_DIR.parent
    / "ml"
    / "data"
    / "car_data_cleaned.csv"
)


# ============================================================
# CHECK FILES
# ============================================================

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found at:\n{MODEL_PATH}")

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Cleaned dataset not found at:\n{DATA_PATH}"
    )


# ============================================================
# LOAD MODEL AND DATA
# ============================================================

model = joblib.load(MODEL_PATH)
metadata_df = pd.read_csv(DATA_PATH)


# ============================================================
# MARKET REFERENCE CONFIGURATION
# ============================================================

# Match common price-column names after normalizing punctuation and case.
# The two *_lakhs variants are converted to INR before returning results.
def normalize_column_name(column_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(column_name).strip().lower()).strip("_")


_NORMALIZED_COLUMNS = {
    normalize_column_name(column): column
    for column in metadata_df.columns
}

_PRICE_COLUMN_ALIASES = [
    "selling_price",
    "selling_price_inr",
    "selling_price_rupees",
    "price_inr",
    "price_rupees",
    "price",
    "selling_price_lakhs",
    "price_lakhs",
]

PRICE_COLUMN = next(
    (
        _NORMALIZED_COLUMNS[alias]
        for alias in _PRICE_COLUMN_ALIASES
        if alias in _NORMALIZED_COLUMNS
    ),
    None,
)

PRICE_SCALE_TO_INR = (
    100000.0
    if PRICE_COLUMN is not None
    and normalize_column_name(PRICE_COLUMN) in {
        "selling_price_lakhs",
        "price_lakhs",
    }
    else 1.0
)

# Require this many comparable listing records before presenting a live
# market median/range as sufficiently supported.
MIN_MARKET_SAMPLE_SIZE = 10

# ReefAPI / CarWale settings. Each uncached search call currently costs
# 3 credits. Keep page count bounded to control free-credit consumption.
REEF_API_KEY = os.getenv("REEF_API_KEY", "").strip()
REEF_API_BASE_URL = os.getenv(
    "REEF_API_BASE_URL", "https://api.reefapi.com"
).rstrip("/")
try:
    REEF_CARWALE_MAX_PAGES = max(
        1, min(5, int(os.getenv("REEF_CARWALE_MAX_PAGES", "3")))
    )
except ValueError:
    REEF_CARWALE_MAX_PAGES = 3

try:
    MARKET_CACHE_TTL_SECONDS = max(
        60, min(3600, int(os.getenv("MARKET_CACHE_TTL_SECONDS", "900")))
    )
except ValueError:
    MARKET_CACHE_TTL_SECONDS = 900

# In-process cache avoids repeated credit usage for repeated requests.
# Cache entries expire after MARKET_CACHE_TTL_SECONDS.
_live_market_cache: dict[tuple, tuple[float, dict[str, Any]]] = {}


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="CARVORA Car Price Prediction API",
    description=(
        "Machine learning car price prediction with a current used-listing "
        "reference through ReefAPI/CarWale and a clearly labelled historical "
        "dataset fallback."
    ),
    version="3.2.0",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# REQUEST MODEL
# ============================================================

class CarInput(BaseModel):
    name: str = Field(..., min_length=1)
    year: int = Field(..., ge=1980, le=2030)
    km_driven: float = Field(..., ge=0)

    fuel: str
    seller_type: str
    transmission: str
    owner: str

    mileage: float = Field(..., ge=0)
    engine: float = Field(..., ge=0)
    max_power: float = Field(..., ge=0)
    torque: float = Field(..., ge=0)
    seats: float = Field(..., ge=1, le=20)

    brand: str = Field(..., min_length=1)


# ============================================================
# SHARED DATA HELPERS
# ============================================================

def get_numeric_values(group: pd.DataFrame, column: str) -> pd.Series:
    values = pd.to_numeric(group[column], errors="coerce").dropna()
    return values


def get_median(group: pd.DataFrame, column: str):
    values = get_numeric_values(group, column)

    if values.empty:
        return None

    return round(float(values.median()), 2)


def get_mode(group: pd.DataFrame, column: str):
    values = group[column].dropna().astype(str)

    if values.empty:
        return None

    modes = values.mode()

    if modes.empty:
        return None

    return modes.iloc[0]


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():
    return {
        "message": "CARVORA Car Price Prediction API is running",
        "status": "success",
        "version": "3.2.0",
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": True,
        "model_version": "model-aware-v3",
        "market_reference_available": PRICE_COLUMN is not None,
        "live_market_provider": "ReefAPI CarWale",
        "live_market_api_key_configured": bool(REEF_API_KEY),
        "market_reference_type": (
            "live_listings_with_historical_fallback"
            if REEF_API_KEY
            else "historical_dataset_fallback_only"
        ),
    }


# ============================================================
# METADATA
# ============================================================

@app.get("/metadata")
def metadata():
    # Brand -> Models
    brand_models = {}

    for brand, group in metadata_df.groupby("brand"):
        models = (
            group["name"]
            .dropna()
            .astype(str)
            .drop_duplicates()
            .sort_values()
            .tolist()
        )
        brand_models[str(brand)] = models

    # Vehicle details. Key format: "Brand|||Model"
    vehicle_details = {}
    grouped = metadata_df.groupby(["brand", "name"], dropna=True)

    for (brand, name), group in grouped:
        key = f"{brand}|||{name}"
        vehicle_details[key] = {
            "brand": str(brand),
            "name": str(name),
            "fuel": get_mode(group, "fuel"),
            "transmission": get_mode(group, "transmission"),
            "mileage": get_median(group, "mileage"),
            "engine": get_median(group, "engine"),
            "max_power": get_median(group, "max_power"),
            "torque": get_median(group, "torque"),
            "seats": get_median(group, "seats"),
        }

    return {
        "brands": sorted(
            metadata_df["brand"].dropna().astype(str).unique().tolist()
        ),
        "brand_models": brand_models,
        "vehicle_details": vehicle_details,
        "fuel_types": sorted(
            metadata_df["fuel"].dropna().astype(str).unique().tolist()
        ),
        "transmissions": sorted(
            metadata_df["transmission"].dropna().astype(str).unique().tolist()
        ),
        "seller_types": sorted(
            metadata_df["seller_type"].dropna().astype(str).unique().tolist()
        ),
        "owners": sorted(
            metadata_df["owner"].dropna().astype(str).unique().tolist()
        ),
    }


# ============================================================
# VEHICLE DETAILS
# ============================================================

@app.get("/vehicle-details")
def vehicle_details(brand: str, name: str):
    matching_vehicle = metadata_df[
        (metadata_df["brand"].astype(str) == brand)
        & (metadata_df["name"].astype(str) == name)
    ]

    if matching_vehicle.empty:
        raise HTTPException(
            status_code=404,
            detail="Vehicle model not found.",
        )

    return {
        "brand": brand,
        "name": name,
        "fuel": get_mode(matching_vehicle, "fuel"),
        "transmission": get_mode(matching_vehicle, "transmission"),
        "mileage": get_median(matching_vehicle, "mileage"),
        "engine": get_median(matching_vehicle, "engine"),
        "max_power": get_median(matching_vehicle, "max_power"),
        "torque": get_median(matching_vehicle, "torque"),
        "seats": get_median(matching_vehicle, "seats"),
    }


# ============================================================
# MARKET VALUE HELPERS
# ============================================================

def _normalise_text(value: Any) -> str:
    """Normalise text for tolerant but conservative vehicle matching."""
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def _canonical_brand(value: Any) -> str:
    brand = _normalise_text(value)
    if brand in {"maruti", "maruti suzuki", "maruti suzuki india"}:
        return "maruti suzuki"
    if brand in {"mg", "mg motor", "mg motors"}:
        return "mg"
    if brand in {"mercedes", "mercedes benz", "mercedes benz india"}:
        return "mercedes benz"
    if brand in {"vw", "volkswagen"}:
        return "volkswagen"
    return brand


def _model_core(name: str, brand: str) -> str:
    """Strip a leading brand from a dataset model label when present."""
    result = _normalise_text(name)
    brand_words = _normalise_text(brand).split()
    words = result.split()
    if brand_words and words[:len(brand_words)] == brand_words:
        words = words[len(brand_words):]
    elif words and words[0] in {"maruti", "mg", "volkswagen", "vw"}:
        words = words[1:]
        if words and words[0] == "suzuki":
            words = words[1:]
    return " ".join(words).strip()


def _model_matches(requested_name: str, brand: str, listing: dict[str, Any]) -> bool:
    candidate_brand = listing.get("brand") or listing.get("make") or ""
    if _canonical_brand(candidate_brand) != _canonical_brand(brand):
        return False

    requested_core = _model_core(requested_name, brand)
    if not requested_core:
        return False

    model = str(listing.get("model") or "")
    variant = str(listing.get("variant") or "")
    generation = str(listing.get("model_generation") or "")
    title = str(listing.get("title") or "")
    candidate_core = _normalise_text(" ".join([model, variant]))
    candidate_all = _normalise_text(" ".join([model, variant, generation, title]))

    # Exact inclusion is the strongest match and supports dataset labels that
    # include a variant while CarWale separates model and variant fields.
    if requested_core in candidate_all:
        return True
    if candidate_core and candidate_core in requested_core:
        return True

    ignored = {
        "bhp", "hp", "ps", "cc", "litre", "liter", "diesel", "petrol",
        "cng", "lpg", "automatic", "manual", "amt", "cvt", "dct", "at", "mt",
    }
    requested_tokens = {
        token for token in requested_core.split()
        if token not in ignored and not token.isdigit()
    }
    candidate_tokens = {
        token for token in candidate_all.split()
        if token not in ignored and not token.isdigit()
    }
    if not requested_tokens:
        return False

    overlap = len(requested_tokens & candidate_tokens) / len(requested_tokens)
    similarity = SequenceMatcher(None, requested_core, candidate_core).ratio()
    return overlap >= 0.70 and similarity >= 0.42


def _parse_listing_price(listing: dict[str, Any]) -> Optional[float]:
    """Read only the used asking-price field, never EMI/new-car valuation."""
    basis = str(listing.get("price_basis") or "").strip().lower()
    surface = str(listing.get("vehicle_surface") or "").strip().lower()
    if basis and basis != "used_asking":
        return None
    if surface and surface != "used_listing":
        return None
    if listing.get("is_nearby") is True or listing.get("is_similar") is True:
        return None
    if listing.get("price_mismatch") is True:
        return None

    raw = listing.get("price_inr")
    if raw is None:
        raw = listing.get("price_display_inr")
    try:
        price = float(str(raw).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    if not (price > 0 and price < float("inf")):
        return None
    return price


def _filter_comparables(
    listings: list[dict[str, Any]],
    brand: str,
    name: str,
    year: Optional[int],
    fuel: Optional[str],
    transmission: Optional[str],
) -> list[dict[str, Any]]:
    matches = [
        item for item in listings
        if isinstance(item, dict) and _model_matches(name, brand, item)
    ]

    # Prefer vehicles close to the selected car's year/fuel/transmission when
    # a sufficiently large subset exists. Otherwise retain broader model-level
    # matches instead of silently dropping useful observations.
    if year is not None:
        year_subset = []
        for item in matches:
            try:
                listing_year = int(item.get("model_year") or item.get("year"))
            except (TypeError, ValueError):
                continue
            if abs(listing_year - year) <= 3:
                year_subset.append(item)
        if len(year_subset) >= MIN_MARKET_SAMPLE_SIZE:
            matches = year_subset

    if fuel:
        wanted_fuel = _normalise_text(fuel)
        fuel_subset = [
            item for item in matches
            if _normalise_text(item.get("fuel")) == wanted_fuel
        ]
        if len(fuel_subset) >= MIN_MARKET_SAMPLE_SIZE:
            matches = fuel_subset

    if transmission:
        wanted_transmission = _normalise_text(transmission)
        wanted_auto = any(x in wanted_transmission for x in ("auto", "amt", "cvt", "dct"))
        wanted_manual = "manual" in wanted_transmission
        trans_subset = []
        for item in matches:
            listing_trans = _normalise_text(item.get("transmission"))
            is_auto = any(x in listing_trans for x in ("auto", "amt", "cvt", "dct"))
            is_manual = "manual" in listing_trans
            if (wanted_auto and is_auto) or (wanted_manual and is_manual):
                trans_subset.append(item)
        if len(trans_subset) >= MIN_MARKET_SAMPLE_SIZE:
            matches = trans_subset

    # Deduplicate using the source listing id. Rows without ids are deduped by
    # URL/title/price so a promoted duplicate does not inflate the sample count.
    unique = {}
    for item in matches:
        price = _parse_listing_price(item)
        if price is None:
            continue
        identity = str(
            item.get("id")
            or item.get("url")
            or f"{item.get('title', '')}|{price}|{item.get('model_year', '')}"
        )
        unique.setdefault(identity, {**item, "_parsed_price_inr": price})
    return list(unique.values())


def _fetch_live_comparables(
    brand: str,
    name: str,
    year: Optional[int] = None,
    fuel: Optional[str] = None,
    transmission: Optional[str] = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fetch bounded live CarWale search pages via ReefAPI."""
    if not REEF_API_KEY:
        raise RuntimeError("REEF_API_KEY is not configured in backend/.env")

    endpoint = f"{REEF_API_BASE_URL}/carwale/v1/search"
    all_listings: list[dict[str, Any]] = []
    provider_meta: dict[str, Any] = {}
    request_count = 0

    for page_number in range(1, REEF_CARWALE_MAX_PAGES + 1):
        # Omitting city_id asks for broader all-India inventory. The API accepts
        # at most 50 local results per source page; each successful call uses
        # 3 credits. Pages are bounded by REEF_CARWALE_MAX_PAGES.
        payload: dict[str, Any] = {
            "page": page_number,
            "max_results": 50,
        }
        if fuel and _normalise_text(fuel) in {"petrol", "diesel"}:
            payload["fuel"] = _normalise_text(fuel)
        if transmission:
            trans_norm = _normalise_text(transmission)
            if any(term in trans_norm for term in ("auto", "amt", "cvt", "dct")):
                payload["transmission"] = "automatic"
            elif "manual" in trans_norm:
                payload["transmission"] = "manual"

        response = requests.post(
            endpoint,
            headers={
                "x-api-key": REEF_API_KEY,
                "content-type": "application/json",
                "accept": "application/json",
            },
            json=payload,
            timeout=25,
        )
        request_count += 1

        if response.status_code in (401, 403):
            raise RuntimeError(
                "ReefAPI rejected the API key. Check the rotated key in backend/.env."
            )
        if response.status_code == 429:
            raise RuntimeError(
                "ReefAPI rate limit or credit limit was reached. Check the ReefAPI dashboard."
            )
        response.raise_for_status()

        try:
            envelope = response.json()
        except ValueError as exc:
            raise RuntimeError("ReefAPI returned a non-JSON response.") from exc

        if not isinstance(envelope, dict) or envelope.get("ok") is not True:
            provider_error = envelope.get("error") if isinstance(envelope, dict) else None
            message = "ReefAPI search failed"
            if isinstance(provider_error, dict):
                message = str(provider_error.get("message") or provider_error.get("code") or message)
            elif provider_error:
                message = str(provider_error)
            raise RuntimeError(message[:300])

        data = envelope.get("data") or {}
        if isinstance(data, list):
            page_listings = data
        elif isinstance(data, dict):
            page_listings = data.get("listings") or data.get("results") or []
        else:
            page_listings = []

        if isinstance(page_listings, list):
            all_listings.extend(item for item in page_listings if isinstance(item, dict))

        if isinstance(envelope.get("meta"), dict):
            provider_meta = envelope["meta"]

        # Check each page as soon as possible; stop early once we have enough
        # valid comparable listings to support a model-level reference.
        matched = _filter_comparables(
            all_listings, brand, name, year, fuel, transmission
        )
        if len(matched) >= MIN_MARKET_SAMPLE_SIZE:
            break

        if not page_listings or len(page_listings) < 1:
            break

        # If provider metadata explicitly indicates no further page, stop.
        pagination = provider_meta.get("pagination", {}) if provider_meta else {}
        if isinstance(pagination, dict) and pagination.get("has_more") is False:
            break

    comparable = _filter_comparables(
        all_listings, brand, name, year, fuel, transmission
    )
    provider_meta = {
        **provider_meta,
        "request_count": request_count,
    }
    return comparable, provider_meta


def _summarise_prices(prices: list[float]) -> dict[str, float]:
    series = pd.Series(prices, dtype="float64")
    return {
        "market_value": round(float(series.median()), 2),
        "market_low": round(float(series.quantile(0.25)), 2),
        "market_high": round(float(series.quantile(0.75)), 2),
    }


def _historical_reference(brand: str, name: str, status: str, message: str) -> dict[str, Any]:
    """Return a separately labelled local dataset fallback."""
    base: dict[str, Any] = {
        "brand": brand,
        "model": name,
        "market_value": None,
        "market_low": None,
        "market_high": None,
        "sample_size": 0,
        "has_sufficient_data": False,
        "minimum_required_samples": MIN_MARKET_SAMPLE_SIZE,
        "currency": "INR",
        "source": "CARVORA cleaned dataset",
        "source_type": "historical_dataset_reference",
        "is_live_market_data": False,
        "live_market_status": status,
        "live_market_message": message,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_file_modified_at": datetime.fromtimestamp(
            DATA_PATH.stat().st_mtime, tz=timezone.utc
        ).isoformat(),
        "listings": [],
    }

    if PRICE_COLUMN is None:
        base["interpretation"] = (
            "Live comparable listings were unavailable and no recognized historical "
            "price column exists in the local dataset. The ML prediction remains available."
        )
        return base

    group = metadata_df[
        (metadata_df["brand"].astype(str) == brand)
        & (metadata_df["name"].astype(str) == name)
    ]
    raw_prices = pd.to_numeric(group[PRICE_COLUMN], errors="coerce").dropna()
    raw_prices = raw_prices[(raw_prices > 0) & (raw_prices != float("inf"))]
    prices = (raw_prices.astype(float) * PRICE_SCALE_TO_INR).tolist()
    base["sample_size"] = len(prices)
    base["price_column"] = PRICE_COLUMN
    base["price_scale_to_inr"] = PRICE_SCALE_TO_INR
    base["has_sufficient_data"] = len(prices) >= MIN_MARKET_SAMPLE_SIZE

    if prices:
        base.update(_summarise_prices(prices))

    if base["has_sufficient_data"]:
        base["interpretation"] = (
            "Live listing data could not be used for this request. This is a historical "
            "dataset fallback, not a current asking-price estimate. " + message
        )
    else:
        base["interpretation"] = (
            f"Insufficient current listing data and only {len(prices)} valid historical "
            f"price record(s) are available; at least {MIN_MARKET_SAMPLE_SIZE} are required. "
            "The ML prediction remains available. " + message
        )
    return base


# ============================================================
# LIVE MARKET VALUE ENDPOINT
# ============================================================

@app.get("/market-value")
def market_value(
    brand: str = Query(..., min_length=1),
    name: str = Query(..., min_length=1),
    year: Optional[int] = Query(default=None, ge=1980, le=2030),
    km_driven: Optional[float] = Query(default=None, ge=0),
    fuel: Optional[str] = Query(default=None),
    transmission: Optional[str] = Query(default=None),
):
    """Prefer current CarWale asking-price listings; clearly label any fallback."""
    cache_key = (
        brand.strip().lower(), name.strip().lower(), year,
        round(km_driven) if km_driven is not None else None,
        _normalise_text(fuel), _normalise_text(transmission),
    )
    now = time.time()
    cached = _live_market_cache.get(cache_key)
    if cached and now - cached[0] < MARKET_CACHE_TTL_SECONDS:
        cached_result = dict(cached[1])
        cached_result["cache_hit"] = True
        return cached_result

    if not REEF_API_KEY:
        result = _historical_reference(
            brand,
            name,
            "api_key_missing",
            "REEF_API_KEY is not configured; add it to backend/.env and restart FastAPI.",
        )
        _live_market_cache[cache_key] = (now, result)
        return result

    try:
        comparable, provider_meta = _fetch_live_comparables(
            brand, name, year, fuel, transmission
        )
    except requests.Timeout:
        result = _historical_reference(
            brand, name, "provider_timeout",
            "ReefAPI timed out while searching current CarWale listings.",
        )
        _live_market_cache[cache_key] = (now, result)
        return result
    except requests.RequestException as exc:
        # Do not expose request headers or the API key to the client.
        result = _historical_reference(
            brand, name, "provider_network_error",
            f"ReefAPI could not be reached ({exc.__class__.__name__}).",
        )
        _live_market_cache[cache_key] = (now, result)
        return result
    except RuntimeError as exc:
        result = _historical_reference(
            brand, name, "provider_error", str(exc),
        )
        _live_market_cache[cache_key] = (now, result)
        return result

    if not comparable:
        result = _historical_reference(
            brand,
            name,
            "no_matching_live_listings",
            (
                "The retrieved CarWale pages did not contain a sufficiently matched "
                "listing for this brand/model. This does not prove that no listings exist; "
                "the search is bounded to avoid excessive credit use."
            ),
        )
        result["provider"] = "ReefAPI / CarWale"
        result["provider_mode"] = provider_meta.get("mode", "live")
        result["provider_request_count"] = provider_meta.get("request_count", 0)
        result["cache_hit"] = False
        _live_market_cache[cache_key] = (now, result)
        return result

    prices = [float(item["_parsed_price_inr"]) for item in comparable]
    sufficient = len(prices) >= MIN_MARKET_SAMPLE_SIZE
    summary = _summarise_prices(prices)
    listing_summaries = []
    for item in comparable[:6]:
        location = item.get("location") if isinstance(item.get("location"), dict) else {}
        listing_summaries.append({
            "id": item.get("id"),
            "title": item.get("title") or "Used car listing",
            "price_inr": item.get("_parsed_price_inr"),
            "year": item.get("model_year") or item.get("year"),
            "km_driven": item.get("mileage"),
            "fuel": item.get("fuel"),
            "transmission": item.get("transmission"),
            "city": location.get("city"),
            "url": item.get("url"),
        })

    result: dict[str, Any] = {
        "brand": brand,
        "model": name,
        **summary,
        "sample_size": len(prices),
        "has_sufficient_data": sufficient,
        "minimum_required_samples": MIN_MARKET_SAMPLE_SIZE,
        "currency": "INR",
        "source": "CarWale via ReefAPI — current used-car asking-price listings",
        "source_type": "live_used_listing_asking_prices",
        "is_live_market_data": True,
        "live_market_status": "success",
        "live_market_message": (
            "Current used-car asking prices were retrieved from CarWale through ReefAPI."
        ),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "provider": "ReefAPI / CarWale",
        "provider_mode": provider_meta.get("mode", "live"),
        "provider_request_count": provider_meta.get("request_count", 0),
        "provider_charged_credits": provider_meta.get("charged_credits"),
        "cache_hit": False,
        "listings": listing_summaries,
        "interpretation": (
            "This is a summary of current observed asking prices, not verified completed-sale "
            "prices or a guaranteed valuation."
            if sufficient
            else (
                f"Only {len(prices)} comparable current listing(s) were found; at least "
                f"{MIN_MARKET_SAMPLE_SIZE} are required before presenting this as a "
                "sufficiently supported market reference. The ML prediction remains available."
            )
        ),
    }
    _live_market_cache[cache_key] = (now, result)
    return result


@app.get("/market-data-status")
def market_data_status():
    """Report provider configuration without revealing the stored API key."""
    return {
        "provider": "ReefAPI / CarWale",
        "api_key_configured": bool(REEF_API_KEY),
        "api_key_value_exposed": False,
        "endpoint": f"{REEF_API_BASE_URL}/carwale/v1/search",
        "max_pages_per_uncached_request": REEF_CARWALE_MAX_PAGES,
        "maximum_search_credits_per_uncached_request": REEF_CARWALE_MAX_PAGES * 3,
        "cache_ttl_seconds": MARKET_CACHE_TTL_SECONDS,
        "minimum_comparable_listings": MIN_MARKET_SAMPLE_SIZE,
    }


# ============================================================
# PREDICT
# ============================================================

@app.post("/predict")
def predict(car: CarInput):
    try:
        matching_vehicle = metadata_df[
            (metadata_df["brand"].astype(str) == car.brand)
            & (metadata_df["name"].astype(str) == car.name)
        ]

        if matching_vehicle.empty:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"The selected model '{car.name}' "
                    f"does not belong to brand '{car.brand}'."
                ),
            )

        input_data = pd.DataFrame(
            [
                {
                    "name": car.name,
                    "year": car.year,
                    "km_driven": car.km_driven,
                    "fuel": car.fuel,
                    "seller_type": car.seller_type,
                    "transmission": car.transmission,
                    "owner": car.owner,
                    "mileage": car.mileage,
                    "engine": car.engine,
                    "max_power": car.max_power,
                    "torque": car.torque,
                    "seats": car.seats,
                    "brand": car.brand,
                }
            ]
        )

        prediction = model.predict(input_data)[0]
        prediction = max(0, float(prediction))

        return {
            "predicted_price": round(prediction, 2),
            "currency": "INR",
            "brand": car.brand,
            "model": car.name,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {str(exc)}",
        ) from exc
