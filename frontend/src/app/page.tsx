"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";

const API_URL =

  process.env.NEXT_PUBLIC_API_URL ||

  "http://127.0.0.1:8000";

const HISTORY_KEY =

  "carvora_prediction_history";

const MAX_HISTORY = 5;

const CURRENT_YEAR =

  new Date().getFullYear();

type PredictionResponse = {

  predicted_price: number;

  currency: string;

  brand: string;

  model: string;

};

type MarketValueResponse = {
  brand: string;
  model: string;
  market_value: number;
  market_low: number;
  market_high: number;
  sample_size: number;
  has_sufficient_data: boolean;
  minimum_required_samples: number;
  currency: string;
  source: string;
  source_type: string;
  is_live_market_data: boolean;
  price_column?: string;
  price_scale_to_inr?: number;
  dataset_file_modified_at?: string;
  interpretation?: string;
};

type VehicleDetails = {

  brand: string;

  name: string;

  fuel: string | null;

  transmission: string | null;

  mileage: number | null;

  engine: number | null;

  max_power: number | null;

  torque: number | null;

  seats: number | null;

};

type Metadata = {

  brands: string[];

  brand_models: Record<string, string[]>;

  vehicle_details: Record<

    string,

    VehicleDetails

  >;

  fuel_types: string[];

  transmissions: string[];

  seller_types: string[];

  owners: string[];

};

type FormData = {

  brand: string;

  name: string;

  year: string;

  km_driven: string;

  fuel: string;

  seller_type: string;

  transmission: string;

  owner: string;

  mileage: string;

  engine: string;

  max_power: string;

  torque: string;

  seats: string;

};

type FormErrors = Partial<

  Record<keyof FormData, string>

>;

type PredictionHistory = {

  id: number;

  model: string;

  brand: string;

  price: number;

  year: string;

  km_driven: string;

  fuel: string;

  transmission: string;

  timestamp: number;

};

const initialForm: FormData = {

  brand: "",

  name: "",

  year: "",

  km_driven: "",

  fuel: "",

  seller_type: "",

  transmission: "",

  owner: "",

  mileage: "",

  engine: "",

  max_power: "",

  torque: "",

  seats: "",

};

function formatPrice(price: number) {

  return new Intl.NumberFormat("en-IN", {

    style: "currency",

    currency: "INR",

    maximumFractionDigits: 0,

  }).format(price);

}

function formatNumber(value: string) {

  const number = Number(value);

  if (!Number.isFinite(number)) {

    return "—";

  }

  return new Intl.NumberFormat("en-IN").format(

    number

  );

}

function formatHistoryDate(timestamp: number) {

  return new Intl.DateTimeFormat("en-IN", {

    day: "2-digit",

    month: "short",

    year: "numeric",

  }).format(new Date(timestamp));

}

export default function Home() {

  const [form, setForm] =

    useState<FormData>(initialForm);

  const [errors, setErrors] =

    useState<FormErrors>({});

  const [metadata, setMetadata] =

    useState<Metadata | null>(null);

  const [metadataLoading, setMetadataLoading] =

    useState(true);

  const [loading, setLoading] =

    useState(false);

  const [prediction, setPrediction] =

    useState<number | null>(null);

  const [marketValue, setMarketValue] =
    useState<MarketValueResponse | null>(null);

  const [marketValueLoading, setMarketValueLoading] =
    useState(false);

  const [marketValueError, setMarketValueError] =
    useState("");

  const [predictedModel, setPredictedModel] =

    useState("");

  const [autoFilled, setAutoFilled] =

    useState(false);

  const [error, setError] =

    useState("");

  const [history, setHistory] =

    useState<PredictionHistory[]>([]);

  const [historyLoaded, setHistoryLoaded] =

    useState(false);

// ==========================================================

// Load prediction history

// ==========================================================

  useEffect(() => {

    try {

      const stored =

        localStorage.getItem(

          HISTORY_KEY

        );

      if (stored) {

        const parsed =

          JSON.parse(stored);

        if (Array.isArray(parsed)) {

          setHistory(

            parsed.slice(

              0,

              MAX_HISTORY

            )

          );

        }

      }

    } catch {

      console.warn(

        "Unable to load prediction history."

      );

    } finally {

      setHistoryLoaded(true);

    }

  }, []);

// ==========================================================

// Save prediction history

// ==========================================================

  useEffect(() => {

    if (!historyLoaded) {

      return;

    }

    try {

      localStorage.setItem(

        HISTORY_KEY,

        JSON.stringify(history)

      );

    } catch {

      console.warn(

        "Unable to save prediction history."

      );

    }

  }, [history, historyLoaded]);

// ==========================================================

// Load metadata

// ==========================================================

  useEffect(() => {

    async function loadMetadata() {

      try {

        setMetadataLoading(true);

        setError("");

        const response = await fetch(

          `${API_URL}/metadata`

        );

        if (!response.ok) {

          throw new Error(

            "Unable to load vehicle data."

          );

        }

        const data =

          (await response.json()) as Metadata;

        setMetadata(data);

      } catch (err) {

        setError(

          err instanceof Error

            ? err.message

            : "Unable to connect to the prediction server."

        );

      } finally {

        setMetadataLoading(false);

      }

    }

    loadMetadata();

  }, []);

// ==========================================================

// Clear one field error

// ==========================================================

  function clearFieldError(

    field: keyof FormData

  ) {

    setErrors((current) => {

      if (!current[field]) {

        return current;

      }

      const updated = {

        ...current,

      };

      delete updated[field];

      return updated;

    });

    setError("");

  }

function clearMarketReference() {
    setMarketValue(null);
    setMarketValueError("");
    setMarketValueLoading(false);
  }

// ==========================================================

// Brand change

// ==========================================================

  function handleBrandChange(

    value: string

  ) {

    setForm({

      ...initialForm,

      brand: value,

    });

    setErrors({});

    setAutoFilled(false);

    setPrediction(null);

    setPredictedModel("");

    clearMarketReference();

    setError("");

  }

// ==========================================================

// Model change

// ==========================================================

  function handleModelChange(

    value: string

  ) {

    if (!metadata) {

      return;

    }

    clearMarketReference();

    const key =

      `${form.brand}|||${value}`;

    const details =

      metadata.vehicle_details[key];

    if (!details) {

      setForm((current) => ({

        ...current,

        name: value,

      }));

      setAutoFilled(false);

      return;

    }

    setForm((current) => ({

      ...current,

      name: value,

      fuel:

        details.fuel ??

        current.fuel,

      transmission:

        details.transmission ??

        current.transmission,

      mileage:

        details.mileage !== null

          ? String(details.mileage)

          : current.mileage,

      engine:

        details.engine !== null

          ? String(details.engine)

          : current.engine,

      max_power:

        details.max_power !== null

          ? String(details.max_power)

          : current.max_power,

      torque:

        details.torque !== null

          ? String(details.torque)

          : current.torque,

      seats:

        details.seats !== null

          ? String(details.seats)

          : current.seats,

    }));

    setErrors({});

    setAutoFilled(true);

    setPrediction(null);

    setPredictedModel("");

    setError("");

  }

// ==========================================================

// Normal field change

// ==========================================================

  function updateField(

    field: keyof FormData,

    value: string

  ) {

    setForm((current) => ({

      ...current,

      [field]: value,

    }));

    clearFieldError(field);

    setPrediction(null);

    setPredictedModel("");

    clearMarketReference();

  }

// ==========================================================

// Form validation

// ==========================================================

  function validateForm(): boolean {

    const newErrors: FormErrors = {};

    if (!form.brand) {

      newErrors.brand =

        "Please select a brand.";

    }

    if (!form.name) {

      newErrors.name =

        "Please select a car model.";

    }

    if (!form.year) {

      newErrors.year =

        "Please enter the manufacturing year.";

    } else {

      const year = Number(form.year);

      if (

        !Number.isInteger(year) ||

        year < 1980 ||

        year > CURRENT_YEAR

      ) {

        newErrors.year =

          `Enter a year between 1980 and ${CURRENT_YEAR}.`;

      }

    }

    if (!form.km_driven) {

      newErrors.km_driven =

        "Please enter the kilometers driven.";

    } else {

      const km = Number(

        form.km_driven

      );

      if (

        !Number.isFinite(km) ||

        km < 0 ||

        km > 1_000_000

      ) {

        newErrors.km_driven =

          "Enter a value between 0 and 1,000,000 km.";

      }

    }

    if (!form.fuel) {

      newErrors.fuel =

        "Please select the fuel type.";

    }

    if (!form.transmission) {

      newErrors.transmission =

        "Please select the transmission.";

    }

    if (!form.owner) {

      newErrors.owner =

        "Please select the ownership status.";

    }

    if (!form.seller_type) {

      newErrors.seller_type =

        "Please select the seller type.";

    }

    if (!form.seats) {

      newErrors.seats =

        "Please enter the number of seats.";

    } else {

      const seats = Number(

        form.seats

      );

      if (

        !Number.isFinite(seats) ||

        seats < 1 ||

        seats > 20

      ) {

        newErrors.seats =

          "Enter a number of seats between 1 and 20.";

      }

    }

    if (!form.mileage) {

      newErrors.mileage =

        "Please enter the mileage.";

    } else {

      const mileage = Number(

        form.mileage

      );

      if (

        !Number.isFinite(mileage) ||

        mileage <= 0 ||

        mileage > 100

      ) {

        newErrors.mileage =

          "Enter a mileage between 0 and 100 kmpl.";

      }

    }

    if (!form.engine) {

      newErrors.engine =

        "Please enter the engine capacity.";

    } else {

      const engine = Number(

        form.engine

      );

      if (

        !Number.isFinite(engine) ||

        engine <= 0 ||

        engine > 10_000

      ) {

        newErrors.engine =

          "Enter an engine value between 1 and 10,000 cc.";

      }

    }

    if (!form.max_power) {

      newErrors.max_power =

        "Please enter the maximum power.";

    } else {

      const power = Number(

        form.max_power

      );

      if (

        !Number.isFinite(power) ||

        power <= 0 ||

        power > 2_000

      ) {

        newErrors.max_power =

          "Enter a power value between 1 and 2,000 bhp.";

      }

    }

    if (!form.torque) {

      newErrors.torque =

        "Please enter the torque.";

    } else {

      const torque = Number(

        form.torque

      );

      if (

        !Number.isFinite(torque) ||

        torque <= 0 ||

        torque > 5_000

      ) {

        newErrors.torque =

          "Enter a torque value between 1 and 5,000 Nm.";

      }

    }

    setErrors(newErrors);

    return Object.keys(newErrors).length === 0;

  }

// ==========================================================

// Prediction

// ==========================================================

  async function handleSubmit(

    event: FormEvent<HTMLFormElement>

  ) {

    event.preventDefault();

    setError("");

    const isValid =

      validateForm();

    if (!isValid) {

      return;

    }

    setLoading(true);

    setPrediction(null);

    setPredictedModel("");

    setMarketValue(null);
    setMarketValueError("");
    setMarketValueLoading(true);

    try {

      const response = await fetch(

        `${API_URL}/predict`,

        {

          method: "POST",

          headers: {

            "Content-Type":

              "application/json",

          },

          body: JSON.stringify({

            name: form.name,

            year: Number(

              form.year

            ),

            km_driven: Number(

              form.km_driven

            ),

            fuel: form.fuel,

            seller_type:

              form.seller_type,

            transmission:

              form.transmission,

            owner: form.owner,

            mileage: Number(

              form.mileage

            ),

            engine: Number(

              form.engine

            ),

            max_power: Number(

              form.max_power

            ),

            torque: Number(

              form.torque

            ),

            seats: Number(

              form.seats

            ),

            brand: form.brand,

          }),

        }

      );

      const data =

        await response.json();

      if (!response.ok) {

        throw new Error(

          data?.detail ||

            "Unable to generate prediction."

        );

      }

      const result =

        data as PredictionResponse;

      setPrediction(

        result.predicted_price

      );

      setPredictedModel(

        result.model

      );

      const historyItem: PredictionHistory = {

        id: Date.now(),

        model:

          result.model,

        brand:

          form.brand,

        price:

          result.predicted_price,

        year:

          form.year,

        km_driven:

          form.km_driven,

        fuel:

          form.fuel,

        transmission:

          form.transmission,

        timestamp:

          Date.now(),

      };

      setHistory(

        (current) =>

          [

            historyItem,

            ...current,

          ].slice(

            0,

            MAX_HISTORY

          )

      );

      // Retrieve a separate historical dataset market reference.
      // If it fails, keep the ML prediction visible.
      try {
        const marketParams = new URLSearchParams({
          brand: form.brand,
          name: form.name,
        });

        const marketResponse = await fetch(
          `${API_URL}/market-value?${marketParams.toString()}`
        );

        const marketData = await marketResponse.json();

        if (!marketResponse.ok) {
          throw new Error(
            marketData?.detail ||
              "The market reference is currently unavailable."
          );
        }

        setMarketValue(marketData as MarketValueResponse);
        setMarketValueError("");
      } catch (marketErr) {
        setMarketValue(null);
        setMarketValueError(
          marketErr instanceof Error
            ? marketErr.message
            : "The market reference is currently unavailable."
        );
      }

    } catch (err) {

      setError(

        err instanceof Error

          ? err.message

          : "Prediction failed."

      );

    } finally {

      setLoading(false);
      setMarketValueLoading(false);

    }

  }

// ==========================================================

// Reset

// ==========================================================

  function handleReset() {

    setForm(initialForm);

    setErrors({});

    setPrediction(null);

    setPredictedModel("");

    clearMarketReference();

    setAutoFilled(false);

    setError("");

  }

// ==========================================================

// Clear history

// ==========================================================

  function clearHistory() {

    setHistory([]);

  }

// ==========================================================

// Available models

// ==========================================================

  const marketDifference =
    prediction !== null &&
    marketValue !== null &&
    marketValue.has_sufficient_data
      ? prediction - marketValue.market_value
      : null;

  const marketDifferencePercentage =
    marketDifference !== null &&
    marketValue !== null &&
    marketValue.market_value > 0
      ? (Math.abs(marketDifference) / marketValue.market_value) * 100
      : null;

  const marketComparisonStatus =
    marketDifference === null || marketDifferencePercentage === null
      ? "unavailable"
      : marketDifferencePercentage <= 5
        ? "near"
        : marketDifference < 0
          ? "below"
          : "above";

  const availableModels =

    form.brand && metadata

      ? metadata.brand_models[

          form.brand

        ] ?? []

      : [];

// ==========================================================

// Render

// ==========================================================

  return (

    <main className="page-shell">

      <nav className="navbar">

        <div className="brand-logo">

          <div className="logo-mark">

            C

          </div>

          <span>

            CARVORA

          </span>

        </div>

        <div className="nav-links">

          <a href="#predict">

            Predict

          </a>

          <a href="#history">

            History

          </a>

          <a href="#how-it-works">

            How It Works

          </a>

        </div>

      </nav>

      <section className="hero">

        <div className="hero-badge">

          <span className="status-dot" />

          AI-Powered Vehicle Valuation

        </div>

        <h1>

          Know what your car

          <span>

            {" "}

            is really worth.

          </span>

        </h1>

        <p>

          Enter your vehicle details and

          get an estimated resale value

          powered by a machine learning

          model.

        </p>

      </section>

      <section

        id="predict"

        className="prediction-layout"

      >

        <div className="form-card">

          <div className="card-header">

            <div>

              <p className="eyebrow">

                VEHICLE DETAILS

              </p>

              <h2>

                Tell us about your car

              </h2>

            </div>

            <div className="step-indicator">

              01

            </div>

          </div>

          <form

            onSubmit={handleSubmit}

            noValidate

          >

            <div className="section-label">

              <span>

                01

              </span>

              Basic information

            </div>

            <div className="form-grid">

              <div className="field">

                <label htmlFor="brand">

                  Brand

                </label>

                <select

                  id="brand"

                  className={

                    errors.brand

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.brand

                  }

                  onChange={(e) =>

                    handleBrandChange(

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading

                  }

                >

                  <option value="">

                    {metadataLoading

                      ? "Loading brands..."

                      : "Select brand"}

                  </option>

                  {metadata?.brands.map(

                    (brand) => (

                      <option

                        key={brand}

                        value={brand}

                      >

                        {brand}

                      </option>

                    )

                  )}

                </select>

                {errors.brand && (

                  <span className="field-error">

                    {errors.brand}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="name">

                  Car Model

                </label>

                <select

                  id="name"

                  className={

                    errors.name

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.name

                  }

                  onChange={(e) =>

                    handleModelChange(

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading ||

                    !form.brand

                  }

                >

                  <option value="">

                    {!form.brand

                      ? "Select brand first"

                      : "Select car model"}

                  </option>

                  {availableModels.map(

                    (model) => (

                      <option

                        key={model}

                        value={model}

                      >

                        {model}

                      </option>

                    )

                  )}

                </select>

                {errors.name && (

                  <span className="field-error">

                    {errors.name}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="year">

                  Manufacturing Year

                </label>

                <input

                  id="year"

                  type="number"

                  min="1980"

                  max={CURRENT_YEAR}

                  placeholder="e.g. 2018"

                  className={

                    errors.year

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.year

                  }

                  onChange={(e) =>

                    updateField(

                      "year",

                      e.target.value

                    )

                  }

                />

                {errors.year && (

                  <span className="field-error">

                    {errors.year}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="fuel">

                  Fuel Type

                </label>

                <select

                  id="fuel"

                  className={

                    errors.fuel

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.fuel

                  }

                  onChange={(e) =>

                    updateField(

                      "fuel",

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading

                  }

                >

                  <option value="">

                    Select fuel

                  </option>

                  {metadata?.fuel_types.map(

                    (fuel) => (

                      <option

                        key={fuel}

                        value={fuel}

                      >

                        {fuel}

                      </option>

                    )

                  )}

                </select>

                {errors.fuel && (

                  <span className="field-error">

                    {errors.fuel}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="transmission">

                  Transmission

                </label>

                <select

                  id="transmission"

                  className={

                    errors.transmission

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.transmission

                  }

                  onChange={(e) =>

                    updateField(

                      "transmission",

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading

                  }

                >

                  <option value="">

                    Select transmission

                  </option>

                  {metadata?.transmissions.map(

                    (

                      transmission

                    ) => (

                      <option

                        key={

                          transmission

                        }

                        value={

                          transmission

                        }

                      >

                        {

                          transmission

                        }

                      </option>

                    )

                  )}

                </select>

                {errors.transmission && (

                  <span className="field-error">

                    {

                      errors.transmission

                    }

                  </span>

                )}

              </div>

            </div>

            <div className="section-label second-section">

              <span>

                02

              </span>

              Usage &amp; ownership

            </div>

            <div className="form-grid">

              <div className="field">

                <label htmlFor="km_driven">

                  Kilometers Driven

                </label>

                <div className="input-with-unit">

                  <input

                    id="km_driven"

                    type="number"

                    min="0"

                    max="1000000"

                    placeholder="e.g. 45000"

                    className={

                      errors.km_driven

                        ? "field-invalid"

                        : ""

                    }

                    value={

                      form.km_driven

                    }

                    onChange={(e) =>

                      updateField(

                        "km_driven",

                        e.target.value

                      )

                    }

                  />

                  <span>

                    km

                  </span>

                </div>

                {errors.km_driven && (

                  <span className="field-error">

                    {

                      errors.km_driven

                    }

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="owner">

                  Previous Owners

                </label>

                <select

                  id="owner"

                  className={

                    errors.owner

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.owner

                  }

                  onChange={(e) =>

                    updateField(

                      "owner",

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading

                  }

                >

                  <option value="">

                    Select ownership

                  </option>

                  {metadata?.owners.map(

                    (owner) => (

                      <option

                        key={owner}

                        value={owner}

                      >

                        {owner}

                      </option>

                    )

                  )}

                </select>

                {errors.owner && (

                  <span className="field-error">

                    {errors.owner}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="seller_type">

                  Seller Type

                </label>

                <select

                  id="seller_type"

                  className={

                    errors.seller_type

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.seller_type

                  }

                  onChange={(e) =>

                    updateField(

                      "seller_type",

                      e.target.value

                    )

                  }

                  disabled={

                    metadataLoading

                  }

                >

                  <option value="">

                    Select seller

                  </option>

                  {metadata?.seller_types.map(

                    (

                      sellerType

                    ) => (

                      <option

                        key={

                          sellerType

                        }

                        value={

                          sellerType

                        }

                      >

                        {

                          sellerType

                        }

                      </option>

                    )

                  )}

                </select>

                {errors.seller_type && (

                  <span className="field-error">

                    {

                      errors.seller_type

                    }

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="seats">

                  Number of Seats

                </label>

                <input

                  id="seats"

                  type="number"

                  min="1"

                  max="20"

                  placeholder="e.g. 5"

                  className={

                    errors.seats

                      ? "field-invalid"

                      : ""

                  }

                  value={

                    form.seats

                  }

                  onChange={(e) =>

                    updateField(

                      "seats",

                      e.target.value

                    )

                  }

                />

                {errors.seats && (

                  <span className="field-error">

                    {errors.seats}

                  </span>

                )}

              </div>

            </div>

            <div className="section-label second-section">

              <span>

                03

              </span>

              Vehicle specifications

            </div>

            {autoFilled && (

              <div className="autofill-message">

                <span>

                  ✓

                </span>

                Specifications auto-filled

                from the vehicle dataset.

                You can edit them if needed.

              </div>

            )}

            <div className="form-grid">

              <div className="field">

                <label htmlFor="mileage">

                  Mileage

                </label>

                <div className="input-with-unit">

                  <input

                    id="mileage"

                    type="number"

                    min="0"

                    max="100"

                    step="0.1"

                    placeholder="e.g. 20.0"

                    className={

                      errors.mileage

                        ? "field-invalid"

                        : ""

                    }

                    value={

                      form.mileage

                    }

                    onChange={(e) =>

                      updateField(

                        "mileage",

                        e.target.value

                      )

                    }

                  />

                  <span>

                    kmpl

                  </span>

                </div>

                {errors.mileage && (

                  <span className="field-error">

                    {

                      errors.mileage

                    }

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="engine">

                  Engine

                </label>

                <div className="input-with-unit">

                  <input

                    id="engine"

                    type="number"

                    min="1"

                    max="10000"

                    step="1"

                    placeholder="e.g. 1197"

                    className={

                      errors.engine

                        ? "field-invalid"

                        : ""

                    }

                    value={

                      form.engine

                    }

                    onChange={(e) =>

                      updateField(

                        "engine",

                        e.target.value

                      )

                    }

                  />

                  <span>

                    cc

                  </span>

                </div>

                {errors.engine && (

                  <span className="field-error">

                    {errors.engine}

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="max_power">

                  Max Power

                </label>

                <div className="input-with-unit">

                  <input

                    id="max_power"

                    type="number"

                    min="1"

                    max="2000"

                    step="0.1"

                    placeholder="e.g. 82"

                    className={

                      errors.max_power

                        ? "field-invalid"

                        : ""

                    }

                    value={

                      form.max_power

                    }

                    onChange={(e) =>

                      updateField(

                        "max_power",

                        e.target.value

                      )

                    }

                  />

                  <span>

                    bhp

                  </span>

                </div>

                {errors.max_power && (

                  <span className="field-error">

                    {

                      errors.max_power

                    }

                  </span>

                )}

              </div>

              <div className="field">

                <label htmlFor="torque">

                  Torque

                </label>

                <div className="input-with-unit">

                  <input

                    id="torque"

                    type="number"

                    min="1"

                    max="5000"

                    step="0.1"

                    placeholder="e.g. 113"

                    className={

                      errors.torque

                        ? "field-invalid"

                        : ""

                    }

                    value={

                      form.torque

                    }

                    onChange={(e) =>

                      updateField(

                        "torque",

                        e.target.value

                      )

                    }

                  />

                  <span>

                    Nm

                  </span>

                </div>

                {errors.torque && (

                  <span className="field-error">

                    {errors.torque}

                  </span>

                )}

              </div>

            </div>

            {error && (

              <div className="error-message">

                <strong>

                  Something went wrong

                </strong>

                <span>

                  {error}

                </span>

              </div>

            )}

            <div className="form-actions">

              <button

                type="button"

                className="reset-button"

                onClick={handleReset}

              >

                Reset

              </button>

              <button

                type="submit"

                className="predict-button"

                disabled={

                  loading ||

                  metadataLoading ||

                  !metadata

                }

              >

                {metadataLoading ? (

                  <>

                    <span className="spinner" />

                    Loading...

                  </>

                ) : loading ? (

                  <>

                    <span className="spinner" />

                    Predicting...

                  </>

                ) : (

                  <>

                    Predict Car Price

                    <span className="arrow">

                      →

                    </span>

                  </>

                )}

              </button>

            </div>

          </form>

        </div>

        <aside className="result-column">

          <div className="result-card">

            <div className="result-icon">

              ₹

            </div>

            <p className="eyebrow">

              CARVORA ML PREDICTION

            </p>

            {prediction !== null ? (

              <>

                <h2 className="price">

                  {formatPrice(

                    prediction

                  )}

                </h2>

                {predictedModel && (

                  <p className="result-model">

                    {predictedModel}

                  </p>

                )}

                <p className="result-description">

                  Estimated resale value based

                  on the vehicle information and

                  specifications provided.

                </p>

                <div className="valuation-summary">

                  <div className="summary-header">

                    Vehicle Summary

                  </div>

                  <div className="summary-grid">

                    <div className="summary-item">

                      <span>

                        Year

                      </span>

                      <strong>

                        {form.year || "—"}

                      </strong>

                    </div>

                    <div className="summary-item">

                      <span>

                        Driven

                      </span>

                      <strong>

                        {form.km_driven

                          ? `${formatNumber(

                              form.km_driven

                            )} km`

                          : "—"}

                      </strong>

                    </div>

                    <div className="summary-item">

                      <span>

                        Fuel

                      </span>

                      <strong>

                        {form.fuel || "—"}

                      </strong>

                    </div>

                    <div className="summary-item">

                      <span>

                        Transmission

                      </span>

                      <strong>

                        {form.transmission ||

                          "—"}

                      </strong>

                    </div>

                    <div className="summary-item">

                      <span>

                        Ownership

                      </span>

                      <strong>

                        {form.owner || "—"}

                      </strong>

                    </div>

                    <div className="summary-item">

                      <span>

                        Seller

                      </span>

                      <strong>

                        {form.seller_type ||

                          "—"}

                      </strong>

                    </div>

                  </div>

                </div>

                <div className="model-benchmark">

                  <div className="benchmark-header">

                    Model Benchmark

                  </div>

                  <div className="benchmark-row">

                    <div>

                      <span>

                        Validation R²

                      </span>

                      <strong>

                        0.9314

                      </strong>

                    </div>

                    <div>

                      <span>

                        Validation MAE

                      </span>

                      <strong>

                        ₹70,410

                      </strong>

                    </div>

                  </div>

                </div>

                <div className="result-line" />

                <div className="result-status">

                  <span className="status-dot" />

                  Prediction generated

                  successfully

                </div>

                <p className="result-note">

                  This estimate is produced by

                  the trained machine learning

                  model and should be treated as

                  an estimate rather than a

                  guaranteed selling price.

                </p>

              </>

            ) : (

              <>

                <h2 className="empty-price">

                  ₹ —

                </h2>

                <p className="result-description">

                  Complete the vehicle details

                  and we&apos;ll calculate an

                  estimated resale value.

                </p>

              </>

            )}

          </div>

          {prediction !== null && (
            <section
              className="market-reference-card"
              aria-live="polite"
              aria-busy={marketValueLoading}
            >
              <div className="market-reference-header">
                <div>
                  <p className="eyebrow">DATASET MARKET REFERENCE</p>
                  <h2 className="market-reference-title">
                    Historical model price
                  </h2>
                </div>
                <span className="market-reference-badge">
                  Dataset-based
                </span>
              </div>

              {marketValueLoading ? (
                <div className="market-reference-loading">
                  <span className="market-loading-spinner" />
                  <span>Retrieving market reference…</span>
                </div>
              ) : marketValue ? (
                <>
                  {marketValue.has_sufficient_data ? (
                    <>
                      <div className="market-value-main">
                        <span>Median recorded price</span>
                        <strong>{formatPrice(marketValue.market_value)}</strong>
                      </div>

                      <div className="market-range-grid">
                        <div className="market-range-item">
                          <span>Historical reference range</span>
                          <strong>
                            {formatPrice(marketValue.market_low)}
                            <span className="market-range-separator"> — </span>
                            {formatPrice(marketValue.market_high)}
                          </strong>
                        </div>
                        <div className="market-range-item">
                          <span>Valid price records</span>
                          <strong>
                            {marketValue.sample_size.toLocaleString("en-IN")}
                          </strong>
                        </div>
                      </div>

                      <div
                        className={`market-comparison market-comparison-${marketComparisonStatus}`}
                      >
                        <span className="market-comparison-label">
                          CARVORA prediction vs. dataset median
                        </span>
                        {marketDifference !== null &&
                        marketDifferencePercentage !== null ? (
                          <>
                            <strong>
                              {marketDifference === 0
                                ? "Matches the dataset median"
                                : `${formatPrice(Math.abs(marketDifference))} ${
                                    marketDifference < 0 ? "below" : "above"
                                  } the dataset median`}
                            </strong>
                            <span className="market-comparison-detail">
                              {marketDifferencePercentage.toFixed(1)}% difference
                              {marketDifferencePercentage <= 5
                                ? " · Within 5% of the reference"
                                : ""}
                            </span>
                          </>
                        ) : (
                          <strong>Comparison unavailable</strong>
                        )}
                      </div>
                    </>
                  ) : (
                    <div className="market-insufficient-data" role="status">
                      <div className="market-insufficient-data-icon" aria-hidden="true">
                        !
                      </div>
                      <div className="market-insufficient-data-content">
                        <strong>Insufficient market data</strong>
                        <p>
                          CARVORA found {marketValue.sample_size.toLocaleString("en-IN")} valid historical price {marketValue.sample_size === 1 ? "record" : "records"} for this model. At least {marketValue.minimum_required_samples.toLocaleString("en-IN")} records are required before we show a model-level reference or compare it with the ML prediction.
                        </p>
                        <span>
                          Your CARVORA ML prediction remains available above.
                        </span>
                      </div>
                    </div>
                  )}

                  <div className="market-reference-meta">
                    Source: {marketValue.source || "CARVORA cleaned dataset"}
                    <span className="market-sample-meta">
                      {" "}· {marketValue.sample_size.toLocaleString("en-IN")} valid {marketValue.sample_size === 1 ? "record" : "records"}
                    </span>
                  </div>
                  <p className="market-reference-disclaimer">
                    {marketValue.has_sufficient_data
                      ? marketValue.interpretation ||
                        "This is a historical dataset reference, not a live market quote."
                      : "No market comparison is shown because the sample is too small. This is historical dataset data, not live listings or a guaranteed transaction price."}
                    {" "}The dataset may not reflect current listings, the vehicle’s exact condition, or its eventual selling price.
                  </p>
                </>
              ) : (
                <div className="market-reference-error">
                  <strong>Market reference unavailable</strong>
                  <p>
                    {marketValueError ||
                      "CARVORA could not retrieve the dataset reference for this model."}
                  </p>
                  <span>
                    Your ML prediction is still available above.
                  </span>
                </div>
              )}
            </section>
          )}

          <div

            id="how-it-works"

            className="info-card"

          >

            <p className="eyebrow">

              HOW IT WORKS

            </p>

            <div className="info-step">

              <div className="info-number">

                01

              </div>

              <div>

                <h3>

                  Select your vehicle

                </h3>

                <p>

                  Choose the brand and exact

                  vehicle model.

                </p>

              </div>

            </div>

            <div className="info-step">

              <div className="info-number">

                02

              </div>

              <div>

                <h3>

                  Review specifications

                </h3>

                <p>

                  Specifications are

                  automatically loaded from

                  the vehicle dataset.

                </p>

              </div>

            </div>

            <div className="info-step">

              <div className="info-number">

                03

              </div>

              <div>

                <h3>

                  Get your estimate

                </h3>

                <p>

                  Our trained model calculates

                  the estimated resale value.

                </p>

              </div>

            </div>

          </div>

        </aside>

      </section>

      <section

        id="history"

        className="history-section"

      >

        <div className="history-header">

          <div>

            <p className="eyebrow">

              YOUR ACTIVITY

            </p>

            <h2>

              Recent predictions

            </h2>

            <p>

              Your latest vehicle valuations

              are saved locally in this browser.

            </p>

          </div>

          {history.length > 0 && (

            <button

              type="button"

              className="clear-history-button"

              onClick={

                clearHistory

              }

            >

              Clear history

            </button>

          )}

        </div>

        {history.length === 0 ? (

          <div className="history-empty">

            <div className="history-empty-icon">

              ↗

            </div>

            <div>

              <h3>

                No predictions yet

              </h3>

              <p>

                Your completed valuations will

                appear here automatically.

              </p>

            </div>

          </div>

        ) : (

          <div className="history-grid">

            {history.map(

              (item) => (

                <div

                  key={item.id}

                  className="history-card"

                >

                  <div className="history-card-top">

                    <div className="history-car-icon">

                      C

                    </div>

                    <span className="history-date">

                      {formatHistoryDate(

                        item.timestamp

                      )}

                    </span>

                  </div>

                  <div className="history-model">

                    {item.model}

                  </div>

                  <div className="history-price">

                    {formatPrice(

                      item.price

                    )}

                  </div>

                  <div className="history-details">

                    <span>

                      {item.year}

                    </span>

                    <span>

                      {formatNumber(

                        item.km_driven

                      )} km

                    </span>

                    <span>

                      {item.fuel}

                    </span>

                    <span>

                      {item.transmission}

                    </span>

                  </div>

                </div>

              )

            )}

          </div>

        )}

      </section>

      <footer className="footer">

        <span>

          CARVORA

        </span>

        <span>

          Machine Learning Car Valuation

        </span>

      </footer>

    </main>

  );

}
