# DataPulse Lite — Data Quality Assessment and Monitoring Platform

> Individual project submitted to **CloudCosmos Technologies LLP** Hackathon.

---

## Overview

DataPulse Lite detects data quality issues and distribution changes in CSV and Parquet datasets.
Its core differentiator is **statistical drift detection**: it identifies potentially problematic
distribution shifts (e.g. average transaction value rising from ₹1,000 to ₹4,500) even when
a dataset contains no missing values or duplicate records.

---

## Features

| Capability | Method |
|---|---|
| CSV & Parquet ingestion | Pandas + PyArrow |
| Data profiling | Per-column stats (min/max/mean/std/percentiles) |
| Missing value detection | Count + percentage per column |
| Duplicate row detection | Exact row matching |
| Schema validation | User-supplied expected schema vs actual dtypes |
| Outlier detection | IQR method (configurable multiplier) |
| Numerical drift detection | Two-sample Kolmogorov-Smirnov test |
| Categorical drift detection | Chi-square goodness-of-fit (when cell freq ≥ 5) |
| Dataset version comparison | Schema diff + distribution drift |
| Quality report | Consolidated JSON report |
| Validated data export | CSV or Parquet, with optional outlier row exclusion |

---

## Technology Stack

- **Backend**: Python 3.11+, FastAPI, Uvicorn
- **Data processing**: Pandas, PyArrow
- **Statistics**: SciPy (KS test, Chi-square)
- **Frontend**: Streamlit
- **HTTP client**: HTTPX
- **Testing**: Pytest, pytest-cov

---

## Project Structure

```
datapulse-lite/
├── api/            FastAPI backend (routes, schemas, app entry)
├── core/           Business logic (loader, profiler, quality, outlier, drift, versioning, exporter)
├── frontend/       Streamlit dashboard
├── tests/          Pytest unit tests
├── data/samples/   Sample datasets for development and demo
├── reports/        Runtime-generated report outputs (gitignored)
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.11 or higher
- pip

### 2. Install dependencies

```bash
cd datapulse-lite
pip install -r requirements.txt
```

### 3. Run the FastAPI backend

```bash
# From the datapulse-lite/ directory
uvicorn api.main:app --reload
```

API will be available at `http://localhost:8000`
Interactive docs at `http://localhost:8000/docs`

### 4. Run the Streamlit frontend

Open a second terminal:

```bash
# From the datapulse-lite/ directory
streamlit run frontend/app.py
```

Dashboard will open at `http://localhost:8501`

---

## Running Tests

```bash
# From the datapulse-lite/ directory
pytest
```

Coverage report is printed to the terminal. Minimum threshold: 80%.

---

## Sample Datasets

Located in `data/samples/`:

| File | Description |
|---|---|
| `sample_clean.csv` | 500 rows, no quality issues — use as primary dataset |
| `sample_dirty.csv` | 515 rows with nulls, duplicates, and outliers |
| `sample_reference.parquet` | 500 rows, amount ≈ ₹1,000 — use as reference for drift demo |
| `sample_current.csv` | 500 rows, amount ≈ ₹4,500 — use as current for drift demo |

### Drift Demo Walkthrough

1. Upload `sample_reference.parquet` as the **Reference Dataset**
2. Upload `sample_current.csv` as the **Primary Dataset**
3. Navigate to **Drift Detection** or **Version Comparison**
4. The `amount` column will show a KS test p-value ≈ 0.000 with drift flagged
5. The `category` column will show Chi-square drift (Electronics dominant in current)

---

## Known Limitations

- The FastAPI backend stores datasets in process memory (`app.state`). It does not persist across server restarts and is not suitable for concurrent multi-user deployments without a session store.
- Chi-square drift detection is skipped when any expected cell frequency is below 5. This can occur with small datasets or high-cardinality categorical columns.
- Schema validation requires the user to manually supply the expected schema. Automatic schema inference from a previous version is handled by the version comparison feature.
- Parquet export uses PyArrow engine; mixed-type columns may require explicit casting before export.
- No authentication or authorisation is implemented.

---

## References and Citations

- **FastAPI** — Sebastián Ramírez. https://fastapi.tiangolo.com/
- **Pandas** — The Pandas Development Team. https://pandas.pydata.org/
- **PyArrow** — Apache Arrow Project. https://arrow.apache.org/docs/python/
- **SciPy** — Virtanen et al. (2020). SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python. *Nature Methods*, 17, 261–272. https://scipy.org/
- **Streamlit** — Streamlit Inc. https://streamlit.io/
- **HTTPX** — Encode. https://www.python-httpx.org/
- **Pytest** — Holger Krekel et al. https://pytest.org/
- **Kolmogorov-Smirnov test** — Massey, F.J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. *Journal of the American Statistical Association*, 46(253), 68–78.
- **Chi-square test** — Pearson, K. (1900). On the criterion that a given system of deviations from the probable in the case of a correlated system of variables is such that it can be reasonably supposed to have arisen from random sampling. *Philosophical Magazine*, 50(302), 157–175.
- **AI Assistance** — Amazon Q Developer (AWS) was used for code generation, architecture planning, and implementation guidance during development.

---

## Demo Video

> 📹 YouTube demo URL: *(to be added before submission)*

---

## Author

**Akshay J Kulkarni**
Submitted to CloudCosmos Technologies LLP Hackathon
GitHub: https://github.com/AkshayJKulkarni/DataPulse-Lite
