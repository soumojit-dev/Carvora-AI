# CARVORA AI

**Machine learning–assisted used-car price estimation.**

CARVORA AI is a full-stack project that combines a vehicle price prediction model with a market reference experience. It includes a Next.js web interface, a FastAPI service, and a scikit-learn training pipeline.

> **Development status:** CARVORA AI is under active development. Deployment work is in progress, and the website is not currently available for public use. Local setup is intended for development and evaluation.

## Product overview

The application is designed to:

- Estimate a used vehicle's price from its specifications using a trained regression model.
- Present a separate market reference when comparable data is available, with the source and sample size shown in the application.
- Retrieve current CarWale listing comparables through ReefAPI when the backend is configured with an API key.
- Fall back to historical dataset information when live listing data is unavailable; historical references are not live quotes.
- Keep recent prediction history in the browser.

Predictions and market references are estimates for informational purposes. They are not appraisals, offers, or guaranteed transaction prices.

## Technology stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Frontend | Next.js 16, React 19 | Web application |
| Programming language | TypeScript | Frontend logic and type safety |
| Styling | CSS, Tailwind CSS 4 | Interface styling and responsive layouts |
| Backend | Python, FastAPI | API and application logic |
| Machine learning | scikit-learn | Model pipeline and price estimation |
| ML algorithm | Random Forest Regressor | Predicting used-car prices |
| Data processing | pandas, NumPy | Dataset cleaning and processing |
| Model storage | Joblib | Saving and loading trained model artifacts |
| External data API | ReefAPI / CarWale | Optional current used-car listing references |
| API communication | HTTP/REST | Frontend-to-backend communication |
| Configuration | `python-dotenv` | Loading backend environment variables |
| Prediction history | Browser `localStorage` | Storing recent predictions in the user's browser |
| Development environment | Visual Studio Code, PowerShell | Local development environment |

Live listing references require a configured ReefAPI key. The frontend and API communicate over HTTP; the API base URL can be set with `NEXT_PUBLIC_API_URL`.

## Repository structure

```text
.
├── backend/
│   ├── main.py                 # FastAPI application and prediction/market endpoints
│   └── requirements.txt        # Python dependencies
├── frontend/                   # Next.js application
├── ml/
│   ├── data/                   # Raw and cleaned vehicle datasets
│   ├── models/                 # Serialized model artifacts and comparison output
│   └── *.py                    # Data preparation, analysis, and training scripts
├── .gitattributes              # Git LFS configuration for model artifacts
└── .gitignore
```

## Getting started

### Prerequisites

- Python 3.10 or later
- Node.js 20 or later and npm
- Git and Git LFS

### 1. Clone the repository

```bash
git clone https://github.com/soumojit-dev/Carvora-AI.git
cd Carvora-AI
git lfs install
git lfs pull
```

Git LFS is required to retrieve the serialized model files.

### 2. Start the backend

From the repository root, create and activate a virtual environment, then install the pinned backend dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

macOS/Linux:

```bash
source .venv/bin/activate
pip install -r backend/requirements.txt
```

The backend can run without a ReefAPI key; live listing references will be unavailable. To enable them, create `backend/.env` and add your own provider key:

```dotenv
REEF_API_KEY=your_reefapi_key
```

Do not commit `.env` files or expose provider credentials in the frontend. Start the API from the repository root:

```bash
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The API documentation is available locally at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm ci
```

Optionally configure the API base URL in `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## API overview

The FastAPI service currently provides these routes:

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | Basic API status |
| `GET` | `/health` | Service and data availability status |
| `GET` | `/metadata` | Vehicle metadata used by the interface |
| `GET` | `/vehicle-details` | Dataset-backed details for a vehicle model |
| `GET` | `/market-value` | Market reference from live comparables or available historical data |
| `GET` | `/market-data-status` | Provider configuration status (does not return the API key) |
| `POST` | `/predict` | Generate a model-based price estimate |

Interactive request and response schemas are available from the local `/docs` page.

## Machine learning workflow

The scripts in `ml/` support dataset inspection, cleaning, exploratory analysis, model comparison, training, and prediction checks. The training pipeline uses vehicle attributes such as model name, year, distance driven, fuel, transmission, ownership, mileage, engine, power, torque, seats, and brand to estimate selling price.

To rebuild the cleaned dataset and train the model from the repository root:

```bash
python ml/clean_data.py
python ml/train_model.py
```

Training writes model artifacts under `ml/models/`. Retrain and review the resulting artifacts before using them in another environment.

## Data and estimate limitations

- Model estimates reflect the training data and may not represent current local market conditions.
- Live listing references depend on ReefAPI availability, credentials, provider limits, and comparable listing quality.
- When live data is unavailable, a historical dataset reference may be returned where supported. It is explicitly separate from a live quote.
- A market reference is withheld when the available comparable sample is below the backend's minimum threshold.
- Users should independently verify vehicle condition, ownership records, and current asking prices before making a purchase or sale decision.

## Development status and contributions

This repository is under development. Public deployment, production readiness, and general availability have not been announced. Interfaces, behavior, and deployment configuration may change as development continues.

For development, use a feature branch and open a pull request with a clear summary of the change. Do not include credentials, private environment files, or unapproved personal data in commits.

## License

No license is currently specified. Unless a license is added to this repository, all rights remain with the respective copyright holder and reuse is not granted by default.
