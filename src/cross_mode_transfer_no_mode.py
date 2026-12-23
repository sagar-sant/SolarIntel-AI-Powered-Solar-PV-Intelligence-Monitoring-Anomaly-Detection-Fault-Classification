from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

from xgboost import XGBClassifier


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "dataset" / "processed" / "window_features_unlabeled.csv"
OUTPUT_DIR = ROOT / "results" / "cross_mode_transfer_no_mode"

SCENARIOS = [f"F{i}" for i in range(8)]
LABEL_MAP = {scenario: i for i, scenario in enumerate(SCENARIOS)}


def build_models():
    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_features="sqrt",
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "XGBoost": XGBClassifier(
            objective="multi:softprob",
            num_class=8,
            n_estimators=250,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            eval_metric="mlogloss",
            tree_method="hist",
            random_state=42,
            n_jobs=4,
            verbosity=0,
        ),
        "SVM": SVC(
            kernel="rbf",
            C=1.0,
            gamma="scale",
            class_weight="balanced",
        ),
    }


def validate_data(df):
    required = {
        "scenario",
        "mode",
        "source_file",
        "window_start_s",
        "window_end_s",
    }

    if not required.issubset(df.columns):
        raise ValueError(
            f"Missing required columns: {required - set(df.columns)}"
        )

    if df[list(required)].isna().any().any():
        raise ValueError("Required dataset fields contain missing values.")

    if set(df["scenario"].unique()) != set(SCENARIOS):
        raise ValueError("Expected all eight scenarios F0-F7.")

    if set(df["mode"].unique()) != {"L", "M"}:
        raise ValueError("Expected exactly operating modes L and M.")

    recordings = df.groupby("source_file").agg(
        scenario_count=("scenario", "nunique"),
        mode_count=("mode", "nunique"),
    )

    if len(recordings) != 16:
        raise ValueError(
            f"Expected 16 unique recordings, found {len(recordings)}."
        )

    if (recordings["scenario_count"] != 1).any():
        raise ValueError("A recording contains multiple scenario labels.")

    if (recordings["mode_count"] != 1).any():
        raise ValueError("A recording contains multiple operating modes.")

    counts = df.groupby(["scenario", "mode"])["source_file"].nunique()

    for scenario in SCENARIOS:
        for mode in ["L", "M"]:
            if counts.get((scenario, mode), 0) != 1:
                raise ValueError(
                    f"Expected exactly one {mode}-mode recording "
                    f"for {scenario}."
                )


def run_transfer(df, train_mode, test_mode, output_dir):
    experiment_name = f"{train_mode}_to_{test_mode}"

    print("\n" + "=" * 85)
    print(f"EXPERIMENT: {experiment_name} (NO MODE FEATURE)")
    print("=" * 85)

    train_df = df[df["mode"] == train_mode].copy().reset_index(drop=True)
    test_df = df[df["mode"] == test_mode].copy().reset_index(drop=True)

    excluded = {
        "window_start_s",
        "window_end_s",
        "scenario",
        "source_file",
        "mode",
    }

    numeric_columns = [c for c in df.columns if c not in excluded]

    if len(numeric_columns) != 78:
        raise ValueError(
            f"Expected 78 numerical features, found {len(numeric_columns)}."
        )

    for name, subset in [("Training", train_df), ("Testing", test_df)]:
        values = subset[numeric_columns].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"{name} data contains NaN or infinite feature values."
            )

        if set(subset["scenario"].unique()) != set(SCENARIOS):
            raise ValueError(
                f"{name} data does not contain all eight scenarios."
            )

        if subset["source_file"].nunique() != 8:
            raise ValueError(
                f"{name} data must contain exactly eight recordings."
            )

    X_train = train_df[numeric_columns].copy()
    X_test = test_df[numeric_columns].copy()

    y_train = train_df["scenario"].map(LABEL_MAP).to_numpy()
    y_test = test_df["scenario"].map(LABEL_MAP).to_numpy()

    summary = []

    print("Training mode:", train_mode)
    print("Testing mode:", test_mode)
    print("Training windows:", len(train_df))
    print("Testing windows:", len(test_df))
    print("Training recordings:", train_df["source_file"].nunique())
    print("Testing recordings:", test_df["source_file"].nunique())
    print("Numerical features:", len(numeric_columns))
    print("Mode feature: EXCLUDED")
    print("Scenario classes:", SCENARIOS)

    for model_name, classifier in build_models().items():
        print(f"\nEvaluating {model_name}")

        pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", classifier),
        ])

        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)

        window_accuracy = accuracy_score(y_test, predictions)
        window_balanced_accuracy = balanced_accuracy_score(
            y_test, predictions
        )
        window_macro_f1 = f1_score(
            y_test, predictions, average="macro", zero_division=0
        )

        recording_results = []

        for source_file, group in test_df.groupby("source_file"):
            indices = group.index.to_numpy()
            actual = group["scenario"].iloc[0]

            predicted_index = np.bincount(
                predictions[indices], minlength=8
            ).argmax()

            predicted_scenario = SCENARIOS[predicted_index]

            recording_results.append({
                "experiment": experiment_name,
                "model": model_name,
                "source_file": source_file,
                "actual_scenario": actual,
                "predicted_scenario": predicted_scenario,
                "correct": actual == predicted_scenario,
            })

        recording_df = pd.DataFrame(recording_results)

        recording_accuracy = accuracy_score(
            recording_df["actual_scenario"],
            recording_df["predicted_scenario"],
        )

        summary.append({
            "experiment": experiment_name,
            "model": model_name,
            "window_accuracy": window_accuracy,
            "window_balanced_accuracy": window_balanced_accuracy,
            "window_macro_f1": window_macro_f1,
            "recording_accuracy": recording_accuracy,
        })

        model_slug = model_name.lower().replace(" ", "_")

        window_df = pd.DataFrame({
            "source_file": test_df["source_file"],
            "actual_scenario": test_df["scenario"],
            "predicted_scenario": [
                SCENARIOS[index] for index in predictions
            ],
        })

        window_df.to_csv(
            output_dir / f"{model_slug}_window_predictions.csv",
            index=False,
        )

        recording_df.to_csv(
            output_dir / f"{model_slug}_recording_predictions.csv",
            index=False,
        )

        cm = confusion_matrix(
            y_test, predictions, labels=np.arange(8)
        )

        pd.DataFrame(
            cm,
            index=SCENARIOS,
            columns=SCENARIOS,
        ).to_csv(
            output_dir / f"{model_slug}_confusion_matrix.csv"
        )

        report = classification_report(
            y_test,
            predictions,
            labels=np.arange(8),
            target_names=SCENARIOS,
            output_dict=True,
            zero_division=0,
        )

        pd.DataFrame(report).transpose().to_csv(
            output_dir / f"{model_slug}_classification_report.csv"
        )

        print(f"  Window accuracy:           {window_accuracy:.4f}")
        print(f"  Window balanced accuracy: {window_balanced_accuracy:.4f}")
        print(f"  Window macro-F1:           {window_macro_f1:.4f}")
        print(f"  Recording accuracy:       {recording_accuracy:.4f}")

    summary_df = pd.DataFrame(summary)

    summary_df.to_csv(
        output_dir / "model_comparison.csv",
        index=False,
    )

    metadata = {
        "experiment": experiment_name,
        "training_mode": train_mode,
        "testing_mode": test_mode,
        "training_recordings": int(train_df["source_file"].nunique()),
        "testing_recordings": int(test_df["source_file"].nunique()),
        "training_windows": int(len(train_df)),
        "testing_windows": int(len(test_df)),
        "scenarios": SCENARIOS,
        "numerical_features": numeric_columns,
        "categorical_features": [],
        "excluded_features": [
            "mode",
            "window_start_s",
            "window_end_s",
            "scenario",
            "source_file",
        ],
        "validation": "Cross-operating-mode transfer",
        "models": list(build_models().keys()),
        "limitations": [
            "Only one independent recording per scenario and mode.",
            "Scenario labels are inherited from recordings.",
            "Per-window fault transition labels are not confirmed.",
            "Results are exploratory and do not establish robust generalization.",
            "Overlapping windows are correlated and are not independent samples.",
        ],
    }

    with open(output_dir / "experiment_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    return summary_df


def main():
    print("\n========== CROSS-MODE TRANSFER: NO MODE FEATURE ==========")

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    if OUTPUT_DIR.exists():
        raise FileExistsError(
            f"Output directory already exists. Nothing was overwritten: "
            f"{OUTPUT_DIR}"
        )

    df = pd.read_csv(DATA_PATH)
    validate_data(df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=False)

    experiments = [
        ("L", "M"),
        ("M", "L"),
    ]

    summaries = []

    for train_mode, test_mode in experiments:
        name = f"{train_mode}_to_{test_mode}"
        experiment_dir = OUTPUT_DIR / name
        experiment_dir.mkdir(parents=True, exist_ok=False)

        result = run_transfer(
            df,
            train_mode,
            test_mode,
            experiment_dir,
        )

        summaries.append(result)

    final_summary = pd.concat(summaries, ignore_index=True)

    final_summary.to_csv(
        OUTPUT_DIR / "cross_mode_comparison.csv",
        index=False,
    )

    print("\n========== FINAL NO-MODE COMPARISON ==========")
    print(final_summary.to_string(index=False))

    print("\nResults saved to:", OUTPUT_DIR)
    print("Original script, dataset and baseline results were not modified.")


if __name__ == "__main__":
    main()
