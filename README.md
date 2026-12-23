# SolarIntel: AI-Based Monitoring, Fault Detection and Localization of Renewable Energy Systems

SolarIntel is a research-oriented platform for data-driven monitoring and analysis of photovoltaic (PV) systems. It combines signal processing, machine-learning experiments, temporal anomaly detection, a FastAPI backend, and a React-based web interface to support the investigation of abnormal operating behaviour in renewable-energy systems.

The project uses the GPVS-Faults dataset to explore two related but distinct tasks:

1. **Recording-scenario recognition:** evaluating whether window-level electrical features can distinguish the eight recording scenarios.
2. **Within-recording temporal monitoring:** identifying persistent deviations from a calibrated baseline in an individual recording and examining the affected electrical subsystem.

These tasks are evaluated separately. Scenario classification results should not be interpreted as validation of the temporal detector, and detected temporal events should not be treated as confirmed fault-onset ground truth.

---

## Table of contents

- [Project overview](#project-overview)
- [Objectives](#objectives)
- [Main capabilities](#main-capabilities)
- [System architecture](#system-architecture)
- [Technology stack](#technology-stack)
- [Dataset](#dataset)
- [Research methodology](#research-methodology)
- [Experimental results](#experimental-results)
- [Application interface](#application-interface)
- [Repository structure](#repository-structure)
- [Requirements](#requirements)
- [Installation and setup](#installation-and-setup)
- [Running the application](#running-the-application)
  - [1. Start the backend](#1-start-the-backend)
  - [2. Start the frontend](#2-start-the-frontend)
  - [3. Open the application](#3-open-the-application)
  - [4. Run the Streamlit dashboard](#4-run-the-streamlit-dashboard)
- [Running tests](#running-tests)
- [Reproducing the scenario-classification experiment](#reproducing-the-scenario-classification-experiment)
- [Runtime data and research result files](#runtime-data-and-research-result-files)
- [Limitations and future work](#limitations-and-future-work)
- [Dataset attribution](#dataset-attribution)

---

## Project overview

Renewable-energy systems produce multivariate electrical measurements and operational time-series data. Changes in these signals can provide useful evidence of abnormal operating conditions. However, reliable monitoring requires careful signal preprocessing, suitable feature representations, validation that respects the structure of the recordings, and clear separation between experimental detection and verified fault labels.

SolarIntel provides a software environment for exploring these aspects using PV recordings. The research workflow includes data inspection, window-based feature preparation, supervised scenario-classification baselines, and a separate temporal monitoring workflow. The application exposes selected analysis capabilities through a web interface and backend API.

## Objectives

The project focuses on the following objectives:

- Inspect and preprocess multivariate PV recordings, including their signal quality, timestamps, and scenario metadata.
- Construct a consistent window-level feature dataset from electrical measurements.
- Benchmark supervised machine-learning baselines for recording-scenario recognition using recording-wise validation.
- Develop and execute a temporal statistical monitoring workflow for persistent within-recording deviations.
- Present selected dataset and analysis information through a web-based application.
- Report experimental findings and limitations transparently, including cases where the evaluated models do not provide reliable discrimination.

## Main capabilities

- **Dataset handling:** backend endpoints for dataset-related operations and signal access.
- **Anomaly analysis:** API support for the implemented anomaly-analysis workflow.
- **Temporal anomaly analysis:** API support for the within-recording temporal monitoring workflow.
- **Research results:** API endpoints that expose selected saved model-evaluation and temporal-validation results.
- **Web interface:** React and TypeScript frontend for interacting with the platform.
- **Research dashboard:** Streamlit application for supplementary analysis and visualization.
- **Offline experiments:** Python scripts for feature-based scenario classification and related research comparisons.

The application is a research prototype. It should not be considered a certified PV protection, control, or industrial monitoring system.

## System architecture

```text
                 Research dataset and saved results
                              |
                              v
                 Python research and ML workflows
                              |
                  +-----------+-----------+
                  |                       |
                  v                       v
          Feature/model results     Temporal analysis
                  |                       |
                  +-----------+-----------+
                              |
                              v
                       FastAPI backend
                     (REST API, /api/v1)
                              |
                              v
                    React + TypeScript UI
                       (Vite dev server)

             Streamlit dashboard (separate entry point)
```

The FastAPI backend and React frontend run as separate local development processes. The frontend communicates with the backend through the API. The Streamlit dashboard is an additional application entry point.

## Technology stack

| Area | Technologies |
|---|---|
| Programming language and analysis | Python |
| Data processing | NumPy, pandas, SciPy |
| Machine learning | scikit-learn, XGBoost |
| Backend | FastAPI, Uvicorn |
| Frontend | React 19, TypeScript, Vite |
| Supplementary dashboard | Streamlit |
| Testing | pytest |
| Dataset | GPVS-Faults |

The exact Python package versions are specified in `requirements.txt`. Frontend dependency versions are recorded in `frontend/web/package-lock.json`.

## Dataset

The project uses the **GPVS-Faults** dataset, which contains PV system recordings covering fault-free and fault scenarios under two operating modes:

- **L:** IPPT
- **M:** MPPT

The recordings are identified from F0 to F7, giving 16 recording files in total (one L and one M recording for each scenario). F0 represents the fault-free scenario; F1–F7 represent fault scenarios.

**Dataset source:** [GPVS-Faults — Mendeley Data](https://data.mendeley.com/datasets/n76t439f65/1)  
**DOI:** `10.17632/n76t439f65.1`  
**Licence:** CC BY 4.0 (refer to the dataset record for the licence terms).

The original recordings are not required to be committed to this Git repository. Download them from the dataset source and place the CSV files in `dataset/raw/` if you intend to reproduce the raw-data workflow. The processed feature file used by the scenario-classification script is `dataset/processed/window_features_unlabeled.csv`.

## Research methodology

### 1. Data inspection and feature preparation

The PV recordings are inspected as multivariate time-series data. The project uses window-level numerical features derived from electrical signals. The processed scenario-classification dataset contains:

- 16 source recordings;
- 2,145 windows;
- eight scenario labels;
- 78 numerical feature columns; and
- operating-mode information.

The processed feature file is used by the scenario-classification experiment. It is distinct from the raw recordings and from any separately generated labelled feature dataset.

### 2. Supervised scenario classification

Three baseline models are evaluated:

- Random Forest;
- XGBoost; and
- Support Vector Machine (SVM).

The evaluation uses **Leave-One-Recording-Out** validation. In each fold, one complete source recording is held out, so overlapping windows from the same recording are not randomly distributed between training and test sets. Performance is assessed using accuracy, balanced accuracy, macro-F1, and recording-level accuracy.

### 3. Temporal statistical monitoring

A separate temporal workflow analyses each recording for persistent deviations from a calibrated baseline. The workflow groups detected behaviour into PV-side, DC-link, and grid-side categories. Its purpose is within-recording monitoring and event identification.

The current temporal workflow is experimental. Its execution and detected events are summarized in saved result files; they are not a supervised benchmark against a complete set of independently confirmed fault-onset labels.

## Experimental results

The recorded window-level classification results are:

| Model | Accuracy | Balanced accuracy | Macro-F1 |
|---|---:|---:|---:|
| Random Forest | 0.1296 | 0.1217 | 0.1123 |
| XGBoost | 0.0629 | 0.0612 | 0.0490 |
| SVM | 0.1198 | 0.1128 | 0.1291 |

Under the selected eight-scenario, leave-one-recording-out evaluation, none of the three models demonstrated consistent discrimination across all scenarios. These results are therefore reported as preliminary baseline findings rather than evidence of a reliable general-purpose classifier.

There are only two independent recordings per scenario in the dataset. This limits the amount of independent evidence available for assessing generalization. The results should be interpreted in the context of this dataset and validation design.

The temporal monitoring workflow is a separate experiment and is not represented by the classification metrics in the table.

## Application interface

The SolarIntel web interface provides pages for interacting with the platform and viewing available analysis information.

### Settings page

The Settings page displays the current local development connection configuration:

- **Backend API URL:** `http://127.0.0.1:8000/api/v1`
- **Frontend development server:** `http://localhost:5173`
- **Backend connectivity:** health-endpoint connection status.

The page also indicates that authentication, production deployment, database configuration, and hardware telemetry settings have not yet been implemented. These are not currently presented as supported platform capabilities.

To include a screenshot in the repository, save it as `docs/images/settings-page.png` and keep the following Markdown image reference:

![SolarIntel Settings Page](docs/images/settings-page.png)

## Repository structure

The following is a guide to the main project directories. The exact contents may evolve as the research implementation develops.

```text
Renewable_Energy_AI_Capstone/
├── backend/
│   └── app/
│       ├── api/
│       │   └── routes/
│       ├── core/
│       └── services/
├── dashboard/
│   └── app.py
├── dataset/
│   ├── raw/
│   └── processed/
├── docs/
│   └── images/
├── frontend/
│   └── web/
│       ├── public/
│       └── src/
├── results/
│   ├── metrics/
│   └── model_evaluation/
├── src/
│   ├── preprocessing.py
│   ├── train_scenario_models.py
│   └── ...
├── tests/
├── requirements.txt
└── README.md
```

## Requirements

Install the following before setting up the project:

- Python 3.12 (the project environment was developed with Python 3.12.4);
- Node.js and npm (use a version compatible with the installed Vite and React dependencies);
- Git; and
- PowerShell or another terminal.

## Installation and setup

The commands below use Windows PowerShell.

### 1. Clone the repository

```powershell
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Renewable_Energy_AI_Capstone
```

Replace `<YOUR_GITHUB_REPOSITORY_URL>` with the actual repository URL.

### 2. Create and activate a Python virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of the execution policy, use the activation method permitted by your system, or run the environment's Python executable directly.

### 3. Install Python dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install frontend dependencies

```powershell
cd frontend\web
npm ci
cd ..\..
```

`npm ci` installs the dependency versions recorded in `package-lock.json`.

## Running the application

Run the backend and frontend in **separate terminal windows**. Keep both processes running while using the web application.

### 1. Start the backend

From the repository root, activate the virtual environment if it is not already active, then run:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.app.main:app --reload
```

The backend should be available at:

- API base URL: `http://127.0.0.1:8000/api/v1`
- API documentation (Swagger UI): `http://127.0.0.1:8000/docs`
- Alternative API documentation (ReDoc): `http://127.0.0.1:8000/redoc`

The backend initializes its local storage directories when the application starts.

### 2. Start the frontend

Open a **second PowerShell window** and change to the repository's frontend directory:

```powershell
cd "C:\path\to\Renewable_Energy_AI_Capstone\frontend\web"
npm run dev
```

Replace the example path with the actual location of the cloned repository. Alternatively, if the terminal is already at the repository root:

```powershell
cd frontend\web
npm run dev
```

Vite normally serves the frontend at `http://localhost:5173`.

### 3. Open the application

Open the frontend address in a browser:

`http://localhost:5173`

The Settings page should show the local frontend and backend addresses. Its connectivity indicator depends on the backend health check succeeding. If the backend is not running or cannot be reached, start the backend and check the API URL and browser console.

### 4. Run the Streamlit dashboard

The Streamlit dashboard is a separate entry point. From the repository root, with the Python virtual environment active, run:

```powershell
streamlit run dashboard/app.py
```

Use the local URL printed by Streamlit in the terminal to open the dashboard.

## Running tests

From the repository root, activate the Python virtual environment and run:

```powershell
python -m pytest -v
```

To run a particular test module:

```powershell
python -m pytest tests/test_backend_api.py -v
python -m pytest tests/test_research_api.py -v
python -m pytest tests/test_temporal_anomaly.py -v
```

The test suite should be run in the same environment in which the project dependencies are installed.

## Reproducing the scenario-classification experiment

The scenario-classification script reads the processed feature dataset:

`dataset/processed/window_features_unlabeled.csv`

From the repository root, run:

```powershell
python src/train_scenario_models.py
```

The script performs recording-wise evaluation and writes model comparison and per-model evaluation outputs to its configured results directory. It creates the output directory when needed. The source feature dataset is not intended to be modified by this experiment.

Ensure that the processed feature file is present before running the script. The raw dataset download alone does not automatically create this processed file.

## Runtime data and research result files

The backend creates local runtime storage directories under `storage/` for uploaded and processed application data. These are runtime files and should not be treated as source code.

The research API also reads saved experiment outputs from the project `results/` directory. In particular, the research-results endpoints depend on the expected model-evaluation and temporal-validation result files being present at the paths configured by the backend. If these files are omitted from a repository checkout, the corresponding research-results endpoints may not return their expected summaries until the results are regenerated or restored.

Do not commit private uploads, credentials, virtual environments, dependency caches, or temporary runtime data.

## Limitations and future work

- The scenario-classification results are weak under the current validation protocol and should not be presented as a reliable eight-class fault classifier.
- Only two independent recordings are available per scenario, limiting the strength of generalization claims.
- The temporal monitoring workflow is experimental and has not been established as a supervised detector benchmarked against a complete set of confirmed onset labels.
- Authentication, production deployment, database configuration, and hardware telemetry integration are not currently implemented.
- Further work can investigate improved feature representations, additional independent recordings, stronger validation evidence, temporal detector calibration, and systematic validation against independently reviewed event-onset annotations.

## Dataset attribution

The GPVS-Faults dataset is provided through Mendeley Data:

- [GPVS-Faults dataset](https://data.mendeley.com/datasets/n76t439f65/1)
- DOI: `10.17632/n76t439f65.1`

Please consult the dataset record and comply with its CC BY 4.0 licence and attribution requirements when redistributing or using the original data.
