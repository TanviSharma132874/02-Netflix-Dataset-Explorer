# Netflix Dataset Explorer

**Live demo:** <!-- LIVE_DEMO -->[https://02-netflix-dataset-explorer-5vzdpeefy.vercel.app/](https://02-netflix-dataset-explorer-5vzdpeefy.vercel.app/)<!-- /LIVE_DEMO -->

An exploratory data analysis (EDA) project on the Netflix Movies and TV Shows catalog, with an **HTML/CSS/JS web app** (configured for Vercel) and an optional **Streamlit app** (`streamlit_app/app.py`).

## Problem

A raw streaming catalog table is hard to read at a glance. This project cleans the Netflix titles dataset, checks data quality issues, creates simple time and duration columns, and turns the catalog into clear charts and a searchable explorer.

Note: This is an EDA and visualization project. It does **not** include a machine learning prediction model.

## Dataset

- **Source:** [Netflix Movies and TV Shows on Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows)
- **Cleaned file used by the app:** `data/netflix_cleaned.csv` (`8,806` rows, `18` columns, ~3.59 MB)
- **Date range (`date_added`):** `2008-01-01` to `2021-09-25`
- **Release years:** `1925` to `2021` (median `2017`)

## Approach

All cleaning and initial EDA were done in [01b_netflix_dataset_explorer.py](01b_netflix_dataset_explorer.py) (exported from Google Colab):

1. Fixed rows where `rating` mistakenly contained a duration in minutes (`"min"`), moving those values to `duration` and setting `rating` to missing.
2. Stripped leading and trailing spaces from text columns.
3. Filled missing values in `director`, `cast`, `country`, and `rating` with `"Unknown"`.
4. Removed duplicate rows while ignoring `show_id`, keeping the first occurrence.
5. Converted `date_added` to datetime and created `year_added`, `month_added`, `month_name_added`, and `release_gap` (`year_added - release_year`).
6. Extracted numeric `duration_value` and `duration_unit` (`"Seasons"` normalized to `"Season"`).
7. Split comma-separated `listed_in` (genres) and `country` columns so each title is counted accurately per genre and country.

The static website lives in `web/` (configured for Vercel via `vercel.json`), with Overview, Insights, Explore titles (search titles, summaries, and directors), Method, and Limitations. The original Streamlit app is preserved at `streamlit_app/app.py`.

## Results

- **Content mix:** `6,130` Movies (`69.6%`) and `2,676` TV Shows (`30.4%`).
- **Yearly additions:** Additions peaked in `2019` (`2,015` titles), followed by `2020` (`1,879`), `2018` (`1,649`), and `2021` (`1,498`).
- **Top ratings:** `TV-MA` (`3,206`), `TV-14` (`2,160`), `TV-PG` (`863`), and `R` (`799`).
- **Genres:** `42` unique genres. Top 3 by unique titles: `International Movies` (`2,751`), `Dramas` (`2,426`), and `Comedies` (`1,674`).
- **Countries (excluding `"Unknown"`):** `122` unique countries. Top 3 by unique titles: `United States` (`3,690`), `India` (`1,046`), and `United Kingdom` (`806`).
- **Durations:** Movie lengths range from `3` to `312` minutes (median `98` min, mean `99.6` min). For TV shows, `1,793` (`67.0%`) have `1` season (maximum `17`).
- **Release gap (`year_added - release_year`):** Movies have a median gap of `2.0` years (mean `5.7`, max `75.0`). TV shows have a median gap of `0.0` years (mean `2.3`, max `93.0`).

### Limitations

- The catalog snapshot ends on `2021-09-25`, so newer Netflix releases are not included.
- `10` rows have a missing `date_added` (so `year_added`, `month_added`, `month_name_added`, and `release_gap` are also missing for those rows).
- `14` rows have a negative `release_gap` (`year_added < release_year`). These come from the source data and were kept as-is.
- Missing `director`, `cast`, `country`, and `rating` entries are filled with `"Unknown"`.
- The dataset has catalog metadata only — no user ratings, watch counts, or popularity data.

## Screenshots

Add screenshots here after running the app locally (for example, inside an `assets/` folder or from `outputs/`):

- Overview tab (`outputs/content_type_distribution.png` and `outputs/titles_added_per_year.png` are already saved from the notebook)
- Data insights tab (interactive charts)
- Try it tab (filtered search results and title detail view)
- About the method tab (cleaning steps and limitations)

## Folder Structure

```text
02_Netflix_Dataset_Explorer/
├── web/                                # Static HTML/CSS/JS website (Vercel)
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   ├── data/
│   │   ├── summary.json                # Precomputed stats & chart data (~6.5 KB)
│   │   └── titles.json                 # Compact title + summary index (~2.93 MB)
│   └── images/                         # Saved notebook plots for the site
├── vercel.json                         # Vercel static deployment config (outputDirectory: web)
├── .vercelignore                       # Excludes Python files from Vercel builds
├── streamlit_app/
│   └── app.py                          # Original Streamlit web app (unchanged)
├── 01b_netflix_dataset_explorer.py     # Original Colab-exported EDA & cleaning script
├── requirements.txt                    # Pinned Python dependencies
├── .gitignore                          # Git ignore rules
├── README.md                           # Project documentation
├── data/
│   └── netflix_cleaned.csv             # Cleaned dataset (8,806 rows)
├── notebooks/                          # Empty folder reserved for notebooks
└── outputs/
    ├── content_type_distribution.png   # Saved Movies vs TV Shows plot
    └── titles_added_per_year.png       # Saved yearly additions plot
```

## How to Run Locally

**HTML / CSS / JS web app (Vercel build):**

```bash
cd web
python -m http.server 8000
```

Then open `http://localhost:8000` in your browser.

**Streamlit app (optional, Python 3.10):**

```bash
pip install -r requirements.txt
streamlit run streamlit_app/app.py
```

### Deploying to Vercel (HTML / CSS / JS)

1. Push this folder to [02-Netflix-Dataset-Explorer](https://github.com/TanviSharma132874/02-Netflix-Dataset-Explorer) on GitHub.
2. On Vercel, import the repository. `vercel.json` serves `web/` as a static site (no Python build needed).
3. If your Vercel project was previously detected as Python, go to **Settings → Build & Deployment → Framework Preset**, select **Other**, set **Output Directory** to `web`, and redeploy the latest commit.

## Tech Stack

- HTML, CSS, JavaScript, Chart.js (Vercel static web app)
- Python 3.10, Streamlit, pandas, NumPy, Plotly (optional Streamlit app)
- Matplotlib & Seaborn (used in `01b_netflix_dataset_explorer.py`)

## What I Learned

- How to spot and fix misaligned values during data cleaning (such as durations placed inside the `rating` column).
- How to handle multi-value text columns (`listed_in` and `country`) with `str.split()` and `explode()` before counting unique titles.
- How to build time-based and duration features (`year_added`, `release_gap`, `duration_value`, `duration_unit`) from raw strings.
- How to turn a static notebook analysis into a clean, mobile-friendly Streamlit app with input handling and missing-file checks.
