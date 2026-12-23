
# SolarIntel-AI

### AI-Powered Solar PV Intelligence, Monitoring, Anomaly Detection, Fault Classification & Subsystem-Level Localization

SolarIntel-AI is an AI-powered, research-oriented software platform developed for intelligent monitoring and analysis of Solar Photovoltaic (PV) systems. It integrates electrical signal processing, machine-learning-based scenario classification, temporal statistical anomaly detection, subsystem-level analysis, and interactive web-based visualization to investigate abnormal operating behaviour in photovoltaic systems.

The platform combines a Python-based research and analysis environment with a FastAPI backend and a React-based frontend. It is designed to support data-driven investigation of PV operating conditions, electrical signal deviations, potential fault scenarios, and subsystem-related abnormalities.

The project uses the **GPVS-Faults dataset** to investigate two distinct but complementary research tasks:

1. **Recording-Scenario Classification:** Evaluating whether window-level electrical features can distinguish between eight PV recording scenarios using supervised machine-learning models.
2. **Temporal Anomaly Detection and Subsystem-Level Analysis:** Identifying persistent deviations from calibrated electrical baselines within individual recordings and examining the affected electrical subsystems.

These research tasks are evaluated independently. Scenario-classification performance does not validate the temporal anomaly detector, and detected temporal events should not be treated as independently confirmed fault-onset ground truth.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Research Objectives](#2-research-objectives)
3. [Key Capabilities](#3-key-capabilities)
4. [System Architecture](#4-system-architecture)
5. [Technology Stack](#5-technology-stack)
6. [Dataset Description](#6-dataset-description)
7. [Research Methodology](#7-research-methodology)
8. [Experimental Results](#8-experimental-results)
9. [Application Interface](#9-application-interface)
10. [Repository Structure](#10-repository-structure)
11. [System Requirements](#11-system-requirements)
12. [Installation and Setup](#12-installation-and-setup)
13. [Running the Application](#13-running-the-application)
14. [Running Tests](#14-running-tests)
15. [Reproducing the Scenario-Classification Experiment](#15-reproducing-the-scenario-classification-experiment)
16. [Research Outputs and Runtime Data](#16-research-outputs-and-runtime-data)
17. [Limitations and Future Work](#17-limitations-and-future-work)
18. [Dataset Attribution](#18-dataset-attribution)

---

## 1. Project Overview

Solar photovoltaic systems generate multivariate electrical measurements and operational time-series data that can provide valuable information about system performance and abnormal operating conditions.

Changes in electrical characteristics, including photovoltaic voltage and current, DC-link behaviour, and grid-side measurements, can indicate deviations from expected operating behaviour. Analysing these signals requires appropriate preprocessing, feature extraction, statistical monitoring, machine-learning techniques, and validation strategies.

SolarIntel-AI provides a software environment for investigating these challenges through data-driven analysis of PV system recordings.

The platform incorporates:

- Electrical time-series data inspection and preprocessing.
- Window-based statistical feature extraction.
- Supervised machine-learning experiments for recording-scenario classification.
- Recording-wise model evaluation and performance assessment.
- Temporal statistical monitoring for persistent electrical deviations.
- PV-side, DC-link and grid-side subsystem-oriented analysis.
- Backend API services for dataset operations and analysis.
- An interactive web interface for accessing available platform functionality and research information.

The platform is developed as a research prototype. Its purpose is to support experimentation, analysis and evaluation rather than provide certified industrial protection, autonomous control or production-grade PV fault diagnosis.

## 2. Research Objectives

The project focuses on the following objectives:

**O1 – Electrical Data Acquisition and Preprocessing**

Inspect and preprocess multivariate photovoltaic recordings, assess signal quality and timestamp characteristics, and prepare consistent window-level numerical features for subsequent analysis.

**O2 – Machine-Learning-Based Scenario Classification**

Establish supervised learning baselines for identifying recording scenarios using electrical signal features and evaluate model generalization through recording-wise validation.

**O3 – Temporal Statistical Anomaly Monitoring**

Develop and execute a temporal monitoring workflow to identify persistent deviations from calibrated baseline electrical behaviour within individual recordings.

**O4 – Subsystem-Level Analysis**

Investigate detected electrical deviations in relation to PV-side, DC-link and grid-side subsystems.

**O5 – Interactive Application Development**

Develop an integrated software platform using FastAPI and React to expose selected dataset operations, analysis functionality and research information through a web interface.

**O6 – Experimental Evaluation**

Assess the implemented approaches using appropriate evaluation procedures and transparently report experimental findings, limitations and opportunities for improvement.

## 3. Key Capabilities

### 3.1 Electrical Signal Processing

- Inspection of multivariate PV electrical recordings.
- Processing of electrical time-series measurements.
- Window-based segmentation and statistical feature extraction.
- Analysis of electrical signal characteristics and operating behaviour.

### 3.2 Machine Learning and Scenario Classification

- Supervised classification using Random Forest, XGBoost and Support Vector Machine (SVM).
- Evaluation using Leave-One-Recording-Out validation.
- Assessment through accuracy, balanced accuracy, macro-F1 and recording-level accuracy.
- Comparative analysis of model performance.

### 3.3 Temporal Anomaly Detection

- Statistical monitoring of electrical signals within individual recordings.
- Identification of persistent deviations from calibrated baseline behaviour.
- Analysis of detected temporal events.
- Investigation of abnormal behaviour across relevant electrical subsystems.

### 3.4 Subsystem-Oriented Analysis

The research workflow considers three principal electrical subsystems:

- **PV Side:** Analysis of photovoltaic-side electrical behaviour.
- **DC Link:** Analysis of DC-link electrical characteristics.
- **Grid Side:** Analysis of grid-side electrical behaviour.

Subsystem-oriented analysis supports investigation of where abnormal electrical behaviour is observed. It should not be interpreted as proof of a confirmed physical fault location without independent validation.

### 3.5 Backend API and Web Application

- FastAPI-based backend services.
- REST API endpoints for health checks, dataset operations, anomaly analysis and temporal anomaly analysis.
- Research-result endpoints for exposing selected saved experimental outputs.
- React and TypeScript frontend.
- Local development configuration and backend connectivity monitoring.

### 3.6 Research and Experimental Evaluation

- Scenario-classification experiments using the processed feature dataset.
- Model comparison and saved evaluation outputs.
- Temporal monitoring result summaries.
- Transparent reporting of unsuccessful, weak or inconclusive experimental findings.

## 4. System Architecture

SolarIntel-AI follows a modular architecture that separates research workflows, backend services and the frontend application.

```text
                 GPVS-Faults Dataset
                          |
                          v
             Electrical Data Processing
                          |
                          v
             Window-Based Feature Dataset
                          |
                 +--------+--------+
                 |                 |
                 v                 v
          Machine Learning    Temporal Statistical
          Classification      Anomaly Monitoring
                 |                 |
                 v                 v
          Model Evaluation    Temporal Event Results
                 |                 |
                 +--------+--------+
                          |
                          v
                   FastAPI Backend
                    REST API Layer
                          |
                          v
                 React + TypeScript
                    Web Interface
```

The research scripts generate and evaluate experimental outputs separately from the application runtime. The FastAPI backend exposes selected application functionality and saved research information through REST endpoints.

The React frontend communicates with the backend through the configured API endpoint.

### Backend API

The backend is implemented using FastAPI and provides the following principal API areas:

| API area | Responsibility |
|---|---|
| Health | Backend availability and connectivity checks |
| Datasets | Dataset-related operations and signal access |
| Anomaly | Implemented anomaly-analysis functionality |
| Temporal Anomaly | Temporal monitoring and detected-event analysis |
| Research | Access to selected saved experimental results |

API documentation is available through the automatically generated Swagger UI and ReDoc interfaces.

## 5. Technology Stack

| Component | Technologies |
|---|---|
| Programming language | Python |
| Data processing | NumPy, pandas, SciPy |
| Machine learning | scikit-learn, XGBoost |
| Backend framework | FastAPI |
| Backend server | Uvicorn |
| Frontend framework | React 19 |
| Frontend language | TypeScript |
| Frontend development environment | Vite |
| Testing | pytest |
| Dataset | GPVS-Faults |
| Version control | Git and GitHub |

Python dependencies are specified in `requirements.txt`, while frontend dependency versions are recorded in `frontend/web/package-lock.json`.

## 6. Dataset Description

### 6.1 GPVS-Faults Dataset

SolarIntel-AI uses the GPVS-Faults dataset, available through Mendeley Data.

**Dataset source:** [GPVS-Faults Dataset – Mendeley Data](https://data.mendeley.com/datasets/n76t439f65/1)

**DOI:** `10.17632/n76t439f65.1`

**Licence:** CC BY 4.0, subject to the dataset record's attribution requirements.

The dataset contains 16 photovoltaic system recordings representing eight operating scenarios under two operating modes.

| Recording identifiers | Operating mode | Description |
|---|---|---|
| F0L–F7L | L – IPPT | Eight scenarios under IPPT operation |
| F0M–F7M | M – MPPT | Eight scenarios under MPPT operation |

F0 represents the fault-free scenario, while F1–F7 represent the fault scenarios described in the original dataset documentation.

### 6.2 Processed Feature Dataset

The processed feature dataset used by the scenario-classification experiment is:

`dataset/processed/window_features_unlabeled.csv`

Its recorded structure includes:

- 16 source recordings.
- 2,145 feature windows.
- Eight recording-scenario labels.
- 78 numerical feature columns.
- Operating-mode information.

The processed dataset is used directly by the scenario-classification experiment. It should be distinguished from the original raw recordings and from other separately generated or labelled feature datasets.

### 6.3 Raw Dataset Availability

The original GPVS-Faults recordings are not included in this repository because of their large file sizes.

To obtain the original data, download it from:

[Download GPVS-Faults from Mendeley Data](https://data.mendeley.com/datasets/n76t439f65/1)

If reproducing the raw-data processing workflow, place the downloaded CSV recordings under:

`dataset/raw/`

The processed feature dataset used by the supplied scenario-classification script is provided separately under `dataset/processed/`.

## 7. Research Methodology

### 7.1 Electrical Data Inspection and Feature Preparation

The research workflow begins with inspection of multivariate PV electrical recordings, including electrical signal characteristics, timestamps and scenario metadata.

The feature-based classification dataset contains numerical features extracted from segmented recording windows.

The resulting feature representation provides the input for the supervised scenario-classification experiments.

### 7.2 Supervised Scenario Classification

Three machine-learning algorithms are evaluated:

1. Random Forest
2. XGBoost
3. Support Vector Machine (SVM)

The objective is to investigate whether window-level electrical characteristics can distinguish between the eight recording scenarios.

#### Validation Strategy

The evaluation uses **Leave-One-Recording-Out (LORO) validation**, holding out one complete source recording per fold.

This approach avoids randomly distributing windows from the same recording across training and testing sets, providing a more appropriate assessment of generalization across the available recordings.

The evaluation uses:

- Accuracy.
- Balanced accuracy.
- Macro-F1 score.
- Recording-level accuracy based on majority voting across windows.

Sixteen recording-wise folds are used in the experiment.

### 7.3 Temporal Statistical Anomaly Monitoring

A separate temporal monitoring workflow investigates persistent deviations from calibrated baseline electrical behaviour within individual recordings.

The workflow analyses electrical signal behaviour over time and groups detected events into the following subsystem categories:

- PV Side.
- DC Link.
- Grid Side.

This workflow is intended to identify and summarize persistent deviations within individual recordings.

The current implementation is experimental. Its execution and detected events are summarized using saved result files. It has not been established as a supervised detector benchmark against a complete set of independently confirmed fault-onset labels.

### 7.4 Separation of Research Tasks

An important methodological distinction is maintained between the two research workflows:

| Research task | Evaluation focus |
|---|---|
| Scenario classification | Recognition of recording scenarios using window-level features |
| Temporal anomaly monitoring | Identification of persistent deviations within individual recordings |

The classification metrics do not evaluate the temporal detector. Similarly, temporal events are not automatically treated as confirmed fault classifications or verified physical fault locations.

## 8. Experimental Results

### 8.1 Scenario-Classification Performance

The supervised classification experiments were conducted using 2,145 feature windows, 78 numerical features, eight scenario labels and 16 Leave-One-Recording-Out folds.

The recorded window-level performance is summarized below.

| Model | Accuracy | Balanced Accuracy | Macro-F1 |
|---|---:|---:|---:|
| Random Forest | 0.1296 | 0.1217 | 0.1123 |
| XGBoost | 0.0629 | 0.0612 | 0.0490 |
| SVM | 0.1198 | 0.1128 | 0.1291 |

#### Interpretation

Under the selected eight-scenario, recording-wise evaluation protocol, none of the three evaluated models demonstrated consistent discrimination across all recording scenarios.

The results indicate that the current feature and label configuration does not provide sufficiently reliable performance for general-purpose eight-class scenario recognition.

These findings are reported as preliminary baseline results rather than evidence of a successful or production-ready fault classifier.

### 8.2 Experimental Limitations

Several factors should be considered when interpreting the classification results:

- The dataset contains only two independent recordings per scenario.
- The available number of independent recordings limits the strength of generalization evidence.
- Window-level samples from the same recording may share recording-specific characteristics.
- The current feature representation and scenario-label configuration require further investigation.

### 8.3 Temporal Monitoring Results

The temporal monitoring workflow was executed across the available recordings using the implemented monitoring configuration.

Detected events and recording-level summaries are retained in the corresponding research-result files.

These outputs document the execution and behaviour of the experimental temporal workflow. They should not be interpreted as a fully validated supervised fault-detection benchmark.

## 9. Application Interface

SolarIntel-AI provides a React-based web interface connected to the FastAPI backend.

The application exposes selected platform functionality and presents information about its local development configuration.

### Settings and Connection Configuration

The Settings page displays the current local development configuration, including:

| Configuration | Local address |
|---|---|
| Backend API | `http://127.0.0.1:8000/api/v1` |
| Frontend development server | `http://localhost:5173` |

The page also provides a backend connectivity indicator based on the health-endpoint check.

The current application is configured for local development. Authentication, production deployment, database configuration and hardware telemetry integration have not yet been implemented.

## Application Interface Screenshots

SolarIntel-AI features an interactive web interface for photovoltaic dataset management, electrical signal analysis, temporal anomaly monitoring, subsystem-level fault investigation, and machine-learning model evaluation.

The following screenshots illustrate the implemented application modules.

### 1. System Overview

The system overview provides a central view of the SolarIntel-AI platform and its monitoring capabilities.

<p align="center">
  <img src="docs/Images/System_Overview.png" alt="SolarIntel-AI System Overview" width="90%">
</p>

### 2. Dataset Management

The dataset management module provides an interface for uploading and inspecting photovoltaic recording datasets.

<p align="center">
  <img src="docs/Images/Dataset_Management.png" alt="Dataset Management Interface" width="90%">
</p>

### 3. Electrical Signal Analysis

The signal analysis module supports the inspection and visualisation of electrical measurements and time-series behaviour.

**Signal Analysis – Interface 1**

<p align="center">
  <img src="docs/Images/Signal_Analysis1/Signal_Analysis1-1.png" alt="Signal Analysis Interface 1" width="90%">
</p>

**Signal Analysis – Interface 2**

<p align="center">
  <img src="docs/Images/Signal_Analysis2/Signal_Analysis2-1.png" alt="Signal Analysis Interface 2" width="90%">
</p>

### 4. Fault Detection and Temporal Monitoring

The temporal monitoring module analyses electrical behaviour to identify persistent deviations from calibrated operating baselines and presents detected events for further investigation.

<p align="center">
  <img src="docs/Images/Fault_Detection/Fault_Detection-1.png" alt="Fault Detection Overview" width="90%">
</p>

<p align="center">
  <img src="docs/Images/Fault_Detection/Fault_Detection-2.png" alt="Fault Detection Analysis" width="90%">
</p>

<p align="center">
  <img src="docs/Images/Fault_Detection/Fault_Detection-3.png" alt="Additional Fault Detection View" width="90%">
</p>

### 5. Subsystem-Level Fault Localization

The subsystem analysis interface presents evidence associated with detected deviations across the PV Side, DC Link, and Grid Side.

<p align="center">
  <img src="docs/Images/Fault_Localization/Fault_Localization-1.png" alt="Fault Localization Overview" width="90%">
</p>

<p align="center">
  <img src="docs/Images/Fault_Localization/Fault_Localization-2.png" alt="Detailed Fault Localization Analysis" width="90%">
</p>

### 6. Machine Learning Model Evaluation

The model evaluation interface presents the experimental assessment of Random Forest, XGBoost, and Support Vector Machine (SVM) using Leave-One-Recording-Out validation.

<p align="center">
  <img src="docs/Images/Model_Evaluation/Model_Evaluation-1.png" alt="Model Evaluation Overview" width="90%">
</p>

<p align="center">
  <img src="docs/Images/Model_Evaluation/Model_Evaluation-2.png" alt="Model Evaluation Results" width="90%">
</p>

#### Confusion Matrices

The following matrices illustrate the window-level prediction distributions across the eight recording scenarios for the evaluated classification models.

**Random Forest**

<p align="center">
  <img src="docs/Images/Random_Forest_ConfusionMatrix.png" alt="Random Forest Confusion Matrix" width="85%">
</p>

**XGBoost**

<p align="center">
  <img src="docs/Images/XGBoost_ConfusionMatrix.png" alt="XGBoost Confusion Matrix" width="85%">
</p>

**Support Vector Machine (SVM)**

<p align="center">
  <img src="docs/Images/SVM_ConfusionMatrix.png" alt="SVM Confusion Matrix" width="85%">
</p>

### 7. Reports and Analytics

The reports and analytics interface provides access to analytical summaries and research-related information generated by the platform.

<p align="center">
  <img src="docs/Images/ReportsAnalytics/ReportsAnalytics-1.png" alt="Reports and Analytics Overview" width="90%">
</p>

<p align="center">
  <img src="docs/Images/ReportsAnalytics/ReportsAnalytics-2.png" alt="Reports and Analytics Detailed View" width="90%">
</p>

## 10. Repository Structure

The repository is organized into separate directories for backend services, frontend application code, datasets, research experiments, saved results and tests.

```text
SolarIntel-AI/
│
├── backend/
│   └── app/
│       ├── api/
│       │   └── routes/
│       ├── core/
│       ├── repositories/
│       ├── schemas/
│       ├── services/
│       ├── __init__.py
│       └── main.py
│
├── dashboard/
│   └── app.py
│
├── dataset/
│   ├── processed/
│   │   └── window_features_unlabeled.csv
│   ├── README
│   └── raw/                    # Original recordings downloaded separately
│
├── frontend/
│   └── web/
│       ├── public/
│       ├── src/
│       ├── index.html
│       ├── package.json
│       ├── package-lock.json
│       ├── tsconfig.app.json
│       ├── tsconfig.json
│       ├── tsconfig.node.json
│       └── vite.config.ts
│
├── results/
│   ├── metrics/
│   ├── model_evaluation/
│   └── ...
│
├── src/
│   ├── preprocessing.py
│   ├── train_scenario_models.py
│   ├── compare_operating_modes.py
│   ├── cross_mode_transfer.py
│   ├── cross_mode_transfer_no_mode.py
│   └── ...
│
├── tests/
│   ├── test_backend_api.py
│   ├── test_research_api.py
│   └── test_temporal_anomaly.py
│
├── test_preprocessing.py
├── requirements.txt
├── .gitignore
└── README.md
```

The structure above describes the principal project components. Additional research scripts and result files are retained in their respective directories.

## 11. System Requirements

The following software is required to set up the project:

- Python 3.12.
- Node.js and npm.
- Git.
- Windows PowerShell or another compatible terminal.
- A modern web browser.

The Python development environment used for the project was Python 3.12.4.

## 12. Installation and Setup

The following instructions use Windows PowerShell.

### 12.1 Clone the Repository

```powershell
git clone https://github.com/sagar-sant/SolarIntel-AI-Powered-Solar-PV-Intelligence-Monitoring-Anomaly-Detection-Fault-Classification.git

cd SolarIntel-AI-Powered-Solar-PV-Intelligence-Monitoring-Anomaly-Detection-Fault-Classification
```

### 12.2 Create a Python Virtual Environment

From the repository root:

```powershell
py -3.12 -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of its execution policy, use an activation method permitted by your system or invoke the virtual environment's Python executable directly.

### 12.3 Install Python Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 12.4 Install Frontend Dependencies

Navigate to the frontend application directory:

```powershell
cd frontend\web
```

Install the dependencies:

```powershell
npm ci
```

Return to the repository root:

```powershell
cd ..\..
```

The `npm ci` command installs the dependency versions recorded in `package-lock.json`.

## 13. Running the Application

The primary SolarIntel-AI web application requires two separate processes:

1. FastAPI backend.
2. React frontend development server.

Keep both running while using the application.

### 13.1 Start the Backend

Open PowerShell at the repository root.

Activate the virtual environment if it is not already active:

```powershell
.\.venv\Scripts\Activate.ps1
```

Start the FastAPI server:

```powershell
python -m uvicorn backend.app.main:app --reload
```

The backend should be available at:

**API Base URL:**

`http://127.0.0.1:8000/api/v1`

**Swagger API Documentation:**

`http://127.0.0.1:8000/docs`

**ReDoc API Documentation:**

`http://127.0.0.1:8000/redoc`

The backend initializes its required local storage directories when the application starts.

### 13.2 Start the Frontend

Open a second PowerShell window.

Navigate to the frontend application directory from the repository root:

```powershell
cd frontend\web
```

Start the Vite development server:

```powershell
npm run dev
```

Vite normally serves the application at:

`http://localhost:5173`

### 13.3 Build the Frontend for Production

To verify that the frontend can be compiled into a production-ready build, run the following command from the `frontend\web` directory:

```powershell
npm run build
```

### 13.4 Open SolarIntel-AI

Open the following address in your web browser:

`http://localhost:5173`

The frontend communicates with the locally running FastAPI backend.

The Settings page displays the configured frontend and backend addresses and reports backend connectivity based on the health-endpoint check.

If the backend is unavailable, verify that the backend process is running and that the configured API address is accessible.

## 14. Running Tests

The project includes tests for backend API functionality, research-result endpoints, temporal anomaly functionality and preprocessing.

From the repository root, activate the Python virtual environment and run:

```powershell
python -m pytest -v
```

Individual test modules can also be executed separately:

```powershell
python -m pytest tests/test_backend_api.py -v
```

```powershell
python -m pytest tests/test_research_api.py -v
```

```powershell
python -m pytest tests/test_temporal_anomaly.py -v
```

```powershell
python -m pytest test_preprocessing.py -v
```

The tests should be executed in an environment where the dependencies specified in `requirements.txt` are installed.

## 15. Reproducing the Scenario-Classification Experiment

The scenario-classification experiment uses the processed feature dataset:

```text
dataset/processed/window_features_unlabeled.csv
```

Ensure that this file is available before executing the experiment.

From the repository root, run:

```powershell
python src/train_scenario_models.py
```

The script performs recording-wise model evaluation for Random Forest, XGBoost and SVM.

It generates model comparison and per-model evaluation outputs in its configured results directory.

The experiment is designed to use the supplied processed feature dataset without modifying the source dataset.

**Note:** Downloading the original raw GPVS-Faults dataset does not automatically generate this processed feature file. The processed dataset is supplied separately in this repository.

## 16. Research Outputs and Runtime Data

### 16.1 Saved Research Results

The `results/` directory contains saved experimental outputs and supporting research artefacts.

These include model-evaluation results, temporal-monitoring summaries and other research analysis outputs.

The research API reads selected saved experiment results from configured paths under the `results/` directory.

In particular, the research-results endpoints depend on the expected model-evaluation and temporal-validation files being present. If these files are removed or relocated, the corresponding API endpoints may not return their expected summaries until the files are restored or the backend configuration is updated.

### 16.2 Runtime Storage

The backend creates local runtime directories under `storage/` for application-related uploads, metadata and processed data.

These directories are used during application execution and should be distinguished from the version-controlled research datasets and experiment outputs.

### 16.3 Repository Exclusions

The `.gitignore` file excludes local development environments, generated frontend dependencies, Python caches, temporary files and selected runtime data.

The original raw GPVS-Faults recordings are distributed separately through Mendeley Data because of their size.

## 17. Limitations and Future Work

SolarIntel-AI is an ongoing research-oriented prototype. The current implementation and experiments have several limitations.

### Research Limitations

- The evaluated scenario-classification models did not demonstrate reliable discrimination across all eight scenarios under the selected validation protocol.
- Only two independent recordings are available per scenario, limiting the strength of generalization claims.
- The current feature representation and label configuration require further investigation.
- The temporal monitoring workflow remains experimental and has not been established through a complete supervised benchmark against independently confirmed fault-onset labels.
- Subsystem-oriented event analysis should not be interpreted as independently verified physical fault localization.

### Application Limitations

- The application is currently configured for local development.
- Authentication and user-management functionality have not been implemented.
- Production deployment configuration has not been established.
- Database integration has not been implemented.
- Hardware telemetry integration is not currently available.

### Future Research Directions

Potential extensions include:

- Investigating improved electrical feature representations.
- Evaluating additional independent PV recordings.
- Exploring alternative machine-learning and temporal modelling approaches.
- Improving temporal anomaly calibration and event evaluation.
- Conducting systematic validation against independently reviewed fault-onset annotations.
- Strengthening subsystem-level fault localization through additional independent evidence.
- Extending the application architecture for deployment and integration with additional data sources.

## 18. Dataset Attribution

This project uses the GPVS-Faults dataset distributed through Mendeley Data.

**Dataset:** [GPVS-Faults](https://data.mendeley.com/datasets/n76t439f65/1)

**DOI:** `10.17632/n76t439f65.1`

**Licence:** CC BY 4.0.

The original dataset authors should be appropriately credited when the dataset or derived materials are used or redistributed. Please consult the original dataset record for its complete attribution and licensing requirements.

---

**SolarIntel-AI**

*AI-Powered Solar PV Intelligence, Monitoring, Anomaly Detection, Fault Classification & Subsystem-Level Localization*


---

# Author

**Sagar Sant**

BSc. (Hons.) Data Science & Artificial Intelligence  
Indian Institute of Technology Guwahati

---
