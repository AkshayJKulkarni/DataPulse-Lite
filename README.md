# DataPulse Lite

**Data Quality Assessment and Monitoring Platform**

> Submitted to the **CloudCosmos Technologies LLP Hackathon** — Individual Project
> 
> GitHub: [https://github.com/AkshayJKulkarni/DataPulse-Lite](https://github.com/AkshayJKulkarni/DataPulse-Lite)

---

## Demo Video

> 📹 **YouTube Demo:** `<!-- ADD YOUTUBE URL HERE BEFORE SUBMISSION -->`

---

## Problem Statement

Data teams routinely receive updated datasets — refreshed exports, new pipeline outputs, versioned snapshots — and have no fast, reliable way to answer a simple question: **is this new data trustworthy?**

Missing values and duplicate rows are easy to spot. The harder problem is subtler: a dataset can be structurally clean yet statistically broken. If the average transaction value in a payments dataset silently shifts from ₹1,000 to ₹4,500 between versions, no null check or schema validator will catch it. By the time the anomaly surfaces in a downstream report or model, the damage is done.

DataPulse Lite addresses this gap by combining standard data quality checks with **statistical distribution monitoring**, making it possible to detect potentially problematic changes even when a dataset contains no missing values or duplicate records.

---

## Solution Summary

DataPulse Lite is a locally-runnable data quality platform with a FastAPI backend and a Streamlit dashboard. It ingests CSV and Parquet datasets, runs a suite of quality and statistical checks, and presents results through interactive Plotly visualisations.

Its core differentiator is **drift detection**: it applies the two-sample Kolmogorov-Smirnov test to numerical columns and the Chi-square goodness-of-fit test to categorical columns to identify statistically significant distribution changes between a reference dataset and a current one — regardless of whether either dataset has any surface-level quality issues.

---

## Features

| Feature | Implementation |
|---|---|
| CSV and Parquet ingestion | `core/loader.py` — Pandas + PyArrow |
| Comprehensive data profiling | `core/profiler.py` — per-column dtype, count, null %, unique count, min/max/mean/std/percentiles |
| Missing value detection | `core/quality.py` — count and percentage per column |
| Duplicate row detection | `core/quality.py` — exact row matching with index reporting |
| Schema validation | `core/quality.py` — user-supplied expected schema vs actual dtypes |
| IQR-based outlier detection | `core/outlier.py` — configurable multiplier, Q1/Q3/IQR/fence values, flagged row indices |
| Numerical drift detection | `core/drift.py` — two-sample Kolmogorov-Smirnov test |
| Categorical drift detection | `core/drift.py` — Chi-square goodness-of-fit (skipped when expected cell frequency < 5) |
| Dataset version comparison | `core/versioning.py` — schema diff (added/removed/type-changed columns) + distribution drift |
| Interactive visual analytics | `frontend/components/charts.py` — Plotly box plots, histograms, donuts, bar charts, p-value charts |
| Consolidated quality report | `api/routes/report.py` — profile + missing + duplicates + outliers in one response |
| Validated data export | `core/exporter.py` — CSV or Parquet, with optional outlier row exclusion |
| Dataset persistence across reloads | `api/routes/upload.py` — uploaded datasets cached to disk, restored on backend restart |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend framework | Python 3.11+, FastAPI 0.111, Uvicorn 0.29 |
| Data processing | Pandas 2.2, PyArrow 16.1 |
| Statistical tests | SciPy 1.13 (KS test, Chi-square) |
| Data validation | Pydantic 2.7 |
| File upload | python-multipart 0.0.9 |
| Frontend | Streamlit 1.35 |
| Visualisation | Plotly 7.1 |
| HTTP client | HTTPX 0.27 |
| Testing | Pytest 8.2, pytest-cov 5.0 |

---

## Architecture

```
DataPulse-Lite/                  ← repository root
└── datapulse-lite/              ← application root (all code lives here)
    ├── api/                     ← FastAPI backend
    │   ├── main.py              ← app entry point, router registration, lifespan startup
    │   ├── schemas.py           ← Pydantic request/response models
    │   └── routes/
    │       ├── upload.py        ← POST /upload, POST /upload/reference, disk cache
    │       ├── profile.py       ← POST /profile
    │       ├── quality.py       ← POST /quality/missing, /duplicates, /schema
    │       ├── outlier.py       ← POST /outlier
    │       ├── drift.py         ← POST /drift
    │       ├── version.py       ← POST /version
    │       ├── report.py        ← POST /report/quality, POST /report/export
    │       └── data.py          ← GET /data/values/{col}, /data/ref/values/{col}
    ├── core/                    ← business logic (no HTTP concerns)
    │   ├── loader.py            ← CSV / Parquet ingestion
    │   ├── profiler.py          ← statistical profiling
    │   ├── quality.py           ← missing values, duplicates, schema validation
    │   ├── outlier.py           ← IQR outlier detection
    │   ├── drift.py             ← KS test + Chi-square drift detection
    │   ├── versioning.py        ← schema diff + drift comparison
    │   └── exporter.py          ← CSV / Parquet export
    ├── frontend/                ← Streamlit dashboard
    │   ├── app.py               ← entry point, sidebar navigation, backend health check
    │   └── components/
    │       ├── charts.py        ← shared Plotly chart utilities
    │       ├── upload_view.py   ← dataset upload page
    │       ├── profile_view.py  ← profiling page with KPI cards and distributions
    │       ├── quality_view.py  ← quality checks with visual indicators
    │       ├── outlier_view.py  ← box plots, histograms, per-column drill-down
    │       ├── drift_view.py    ← drift summary, p-value chart, distribution comparison
    │       ├── version_view.py  ← schema diff table, row count comparison, drift charts
    │       └── report_view.py   ← quality scorecard and export
    ├── tests/                   ← Pytest unit tests
    ├── data/samples/            ← sample datasets for development and demo
    ├── requirements.txt
    └── pytest.ini
```

**How the layers interact:**

The Streamlit frontend communicates with the FastAPI backend exclusively over HTTP using HTTPX. The backend routes are thin — they validate inputs via Pydantic, delegate all computation to `core/` modules, and return JSON. The `core/` modules are pure Python functions with no HTTP or UI dependencies, making them independently testable. Uploaded datasets are stored in `app.state` (in-memory) and also persisted as Parquet files in a local `.dataset_cache/` directory so they survive backend reloads during development.

---

## Setup and Run Instructions

### Prerequisites

- Python 3.11 or higher
- pip

### 1. Clone the repository

```bash
git clone https://github.com/AkshayJKulkarni/DataPulse-Lite.git
cd DataPulse-Lite
```

### 2. Create and activate a virtual environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
cd datapulse-lite
pip install -r requirements.txt
```

### 4. Start the FastAPI backend

Run this from inside the `datapulse-lite/` directory:

```bash
uvicorn api.main:app --reload
```

The API will be available at `http://localhost:8000`  
Interactive API docs: `http://localhost:8000/docs`

### 5. Start the Streamlit frontend

Open a **second terminal**, activate the virtual environment, then:

```bash
cd datapulse-lite
streamlit run frontend/app.py
```

The dashboard will open at `http://localhost:8501`

> **Important:** Both commands must be run from inside the `datapulse-lite/` directory, not the repository root. This ensures Python can resolve the `api`, `core`, and `frontend` packages correctly.

---

## Sample Datasets

Four sample datasets are included in `datapulse-lite/data/samples/`:

| File | Rows | Description |
|---|---|---|
| `sample_clean.csv` | 500 | Clean dataset — no quality issues. Use for profiling. |
| `sample_dirty.csv` | 515 | Contains nulls, duplicate rows, and extreme outliers. |
| `sample_reference.parquet` | 500 | Baseline dataset — `amount` ≈ ₹1,000. Use as Reference. |
| `sample_current.csv` | 500 | Shifted dataset — `amount` ≈ ₹4,500. Use as Primary for drift demo. |

### Drift Detection Demo

1. Go to **Upload** — upload `sample_reference.parquet` as Reference (format: `parquet`)
2. Go to **Upload** — upload `sample_current.csv` as Primary (format: `csv`)
3. Go to **Drift Detection** → click **Run Drift Detection**
4. The `amount` column will show a KS test p-value ≈ 0.000 and be flagged as drifted
5. The `category` column will show Chi-square drift (Electronics proportion shifted from ~25% to ~70%)
6. Go to **Version Comparison** for a combined schema diff + distribution comparison view

---

## Testing

All tests are in `datapulse-lite/tests/`. Run from inside `datapulse-lite/`:

```bash
pytest
```

**Verified results (Python 3.13, all dependencies installed):**

```
33 passed in 5.01s

Name                 Stmts   Miss  Cover
----------------------------------------
core/__init__.py         0      0   100%
core/drift.py           42      4    90%
core/exporter.py        14     14     0%
core/loader.py          21      0   100%
core/outlier.py         18      0   100%
core/profiler.py        19      2    89%
core/quality.py         25      0   100%
core/versioning.py      13      0   100%
----------------------------------------
TOTAL                  152     20    87%
```

- 33 unit tests across 6 test modules
- 87% coverage of all `core/` modules
- Minimum coverage threshold: 80% (enforced in `pytest.ini`)

---

## Deployment

DataPulse Lite is designed for **local execution**. It has not been deployed to a cloud environment. All functionality is accessible by running the backend and frontend locally as described in the setup instructions above.

---

## Known Limitations

- **In-memory state:** The FastAPI backend stores active datasets in `app.state`. This is not suitable for concurrent multi-user deployments. Uploaded datasets are persisted to a local `.dataset_cache/` directory to survive backend reloads, but this cache is single-user and local only.
- **Chi-square validity:** Categorical drift detection is automatically skipped when any expected cell frequency falls below 5. This occurs with small datasets or high-cardinality categorical columns. The result is reported as `insufficient_data` rather than silently failing.
- **Schema validation:** The schema validation feature requires the user to manually supply the expected schema as `column:dtype` pairs. Automatic schema inference from a previous version is handled separately by the version comparison feature.
- **No authentication:** There is no user authentication or authorisation. The application is intended for local, single-user use.
- **Parquet export:** Mixed-type columns may require explicit casting before Parquet export due to PyArrow type enforcement.
- **Chart data volume:** The `/data/values/{col}` endpoint caps column value responses at 2,000 rows for chart rendering. Distributions are representative but not exhaustive for very large datasets.

---

## References and Resources

**Libraries and frameworks:**
- FastAPI — Sebastián Ramírez. https://fastapi.tiangolo.com/
- Pandas — The Pandas Development Team. https://pandas.pydata.org/
- PyArrow — Apache Arrow Project. https://arrow.apache.org/docs/python/
- SciPy — Virtanen et al. (2020). SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python. *Nature Methods*, 17, 261–272. https://scipy.org/
- Streamlit — Streamlit Inc. https://streamlit.io/
- Plotly — Plotly Technologies Inc. https://plotly.com/python/
- HTTPX — Encode. https://www.python-httpx.org/
- Pydantic — Samuel Colvin. https://docs.pydantic.dev/
- Pytest — Holger Krekel et al. https://pytest.org/

**Statistical methods:**
- Kolmogorov-Smirnov test — Massey, F.J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. *Journal of the American Statistical Association*, 46(253), 68–78.
- Chi-square test — Pearson, K. (1900). On the criterion that a given system of deviations from the probable in the case of a correlated system of variables is such that it can be reasonably supposed to have arisen from random sampling. *Philosophical Magazine*, 50(302), 157–175.
- Tukey, J.W. (1977). *Exploratory Data Analysis*. Addison-Wesley. (IQR fence method)

**Inspiration:**
- The concept of lightweight, developer-facing data quality monitoring was inspired by tools in the data observability space, including open-source projects discussed in the Velum Labs engineering blog. DataPulse Lite is an independent implementation with no affiliation or partnership with Velum Labs.

---

## AI Tools Used

- **Amazon Q Developer** (AWS) — used for code generation, architecture planning, debugging, and implementation guidance throughout the development of this project. Amazon Q is an AI coding assistant; it does not power any runtime feature of DataPulse Lite. The statistical algorithms, data processing logic, and API design are implemented using the libraries listed above.

---

## Acknowledgements

- **CloudCosmos Technologies LLP** — for organising the hackathon and providing the problem statement.
- The open-source maintainers of FastAPI, Pandas, SciPy, Streamlit, and Plotly whose libraries made this project possible.

---

## Author

**Akshay J Kulkarni**  
Individual submission — CloudCosmos Technologies LLP Hackathon  
GitHub: [https://github.com/AkshayJKulkarni/DataPulse-Lite](https://github.com/AkshayJKulkarni/DataPulse-Lite)
