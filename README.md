# Traffic Accident Data Analysis & Insights

A full-stack, responsive analytical web application built with **Python (FastAPI, Pandas, NumPy, Scikit-learn)** and **HTML/CSS/JavaScript (Plotly.js, Leaflet)** for exploring traffic accident datasets, identifying high-risk conditions and spatial hotspots, and evaluating severity prediction models.

---

## 1. Project Objective

Traffic Accident Data Analysis & Insights is designed for students, data analysts, researchers, and traffic-management authorities to:

- Track how accident volume changes across years, months, days of the week, and hours of the day.
- Identify high-frequency and high-severity locations (with interactive geographic mapping when coordinates exist).
- Analyze accident severity across time, location, weather, and road surface conditions.
- Examine vehicle involvement, driver demographics (age, gender, experience), and numeric variable correlations.
- Detect spatial hotspots (DBSCAN haversine clustering) or statistical frequency hotspots (Z-score ranking).
- Train and evaluate interpretable classification models for accident severity prediction when the dataset supports it.
- Inspect data quality transparently, clean records without mutating raw files, search/sort/paginate records, and export results.

---

## 2. Technology Stack

| Layer | Technologies |
| --- | --- |
| **Backend & API** | Python 3.11+, FastAPI, Uvicorn |
| **Data Processing** | Pandas, NumPy |
| **Machine Learning** | Scikit-learn (`LogisticRegression`, `DecisionTreeClassifier`, `RandomForestClassifier`, `DBSCAN`) |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+) |
| **Visualizations** | Plotly.js (interactive charts + PNG export), Leaflet (OpenStreetMap interactive mapping) |
| **Testing** | Pytest, FastAPI TestClient (`httpx`) |

---

## 3. Dataset Requirements

No data is fabricated or hardcoded. You can either:
1. Upload a **CSV (`.csv`)** or **Excel (`.xlsx`, `.xls`)** file directly in the **Dataset & Upload** tab.
2. Place a dataset file inside `data/raw/` before starting the server (the most recent file is loaded automatically).

The schema detector automatically recognizes common column aliases for:
- **Temporal:** `date`, `crash_date`, `timestamp`, `time`, `year`, `month`, `day_of_week`, `hour`
- **Location:** `location`, `city`, `district`, `street`, `latitude`, `longitude`
- **Severity:** `severity`, `accident_severity`, `crash_severity`
- **Conditions:** `weather`, `weather_condition`, `road_condition`, `road_surface`, `visibility`
- **Vehicles & Drivers:** `vehicle_type`, `vehicles_involved`, `driver_age`, `driver_gender`, `driver_experience`, `speed`, `traffic_volume`, `casualties`

If a column is absent, affected charts display `"Insufficient data for this analysis."` rather than inventing values.

---

## 4. Installation & Running (Windows PowerShell)

```powershell
# 1. Navigate to the project directory
cd "c:\Users\sidda\OneDrive\Desktop\SS project"

# 2. (Optional) Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

Open your browser to: `http://127.0.0.1:8000`

---

## 5. Data-Cleaning & Analysis Methodology

- **Non-destructive cleaning:** Raw files in `data/raw/` are never modified. Cleaning runs on an in-memory copy and writes a cleaned CSV to `data/processed/cleaned_dataset.csv`.
- **Operations performed:** Whitespace trimming, null-placeholder standardization (`""`, `"N/A"`, `"null"` → `NaN`), exact duplicate removal, safe numeric coercion, coordinate bounds checking (`lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`), and temporal feature extraction (`_year`, `_month`, `_day_of_week`, `_hour`, `_time_period`, `_is_weekend`).
- **Transparent Data Quality Score:**
  $$\text{Quality Score} = 0.70 \times \text{Completeness (\%)} + 0.30 \times \text{Uniqueness (\%)}$$
- **Hotspot Detection:**
  - *With coordinates:* **DBSCAN** using haversine distance (`eps = 1.0 km`, `min_samples = max(5, 1% of points)` bounded at 30).
  - *Without coordinates:* **Statistical Z-score** concentration (`z ≥ 1.0` standard deviations above mean location frequency).
- **Machine Learning:** Stratified 80/20 split, median/mode imputation, standard scaling, one-hot encoding (`max_categories=20`), balanced class weights, and comparison across Logistic Regression, Decision Tree, and Random Forest using Accuracy, Weighted Precision, Weighted Recall, Weighted F1-Score, and Confusion Matrix.

---

## 6. Project Structure

```text
├── backend/
│   ├── app.py                  # FastAPI entry point & static file serving
│   ├── config.py               # Paths, palette, column alias definitions
│   ├── routes/                 # REST API endpoints (data, analysis, ml)
│   ├── services/               # File loader, cleaner, quality inspector, cached store
│   ├── analysis/               # Overview, time, location, severity, conditions, vehicles, demographics, correlations, hotspots, insights
│   └── utils/                  # JSON sanitization & table pagination
├── ml/                         # Preprocessing, training, evaluation, prediction
├── data/
│   ├── raw/                    # Uploaded / source datasets
│   └── processed/              # Cleaned CSV output
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/                     # api.js, charts.js, filters.js, pages.js, app.js
├── tests/                      # Automated unit & API integration tests
├── requirements.txt
└── README.md
```

---

## 7. Running Tests

```powershell
pytest -v
```

---

## 8. Limitations & Future Improvements

- **Excel Support:** Requires `openpyxl` installed for `.xlsx`/`.xls` uploads.
- **Large Datasets:** Map rendering samples up to 2,500 points and ML training caps at 25,000 rows to keep browser interactions responsive.
- **Future Work:** Add spatial choropleth/polygon overlays for administrative boundaries and asynchronous background training for datasets exceeding 100,000 rows.
