from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.model_selection import LeaveOneGroupOut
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
OUTPUT_DIR = ROOT / "results" / "mode_comparison"

SCENARIOS = [f"F{i}" for i in range(8)]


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


def run_experiment(df, experiment_name, output_dir):
    print("\n" + "=" * 85)
    print(f"EXPERIMENT: {experiment_name}")
    print("=" * 85)

    excluded = {
        "window_start_s",
        "window_end_s",
        "scenario",
        "source_file",
    }

    feature_columns = [c for c in df.columns if c not in excluded]
    numeric_columns = [c for c in feature_columns if c != "mode"]

    if len(numeric_columns) != 78:
        raise ValueError(
            f"Expected 78 numerical features, found {len(numeric_columns)}."
        )

    if not np.isfinite(df[numeric_columns].to_numpy(dtype=float)).all():
        raise ValueError("Numerical features contain NaN or infinite values.")

    if set(df["scenario"].unique()) != set(SCENARIOS):
        raise ValueError("Not all eight scenarios are represented.")

    recordings = df.groupby("source_file").agg(
        scenario_count=("scenario", "nunique"),
        mode_count=("mode", "nunique"),
    )

    if len(recordings) != 8:
        raise ValueError(
            f"Expected eight recordings, found {len(recordings)}."
        )

    if (recordings["scenario_count"] != 1).any():
        raise ValueError("A recording contains multiple scenario labels.")

    if (recordings["mode_count"] != 1).any():
        raise ValueError("A recording contains multiple operating modes.")

    class_counts = df.groupby("scenario")["source_file"].nunique()

    if len(class_counts) != 8 or (class_counts != 1).any():
        raise ValueError(
            "Expected exactly one independent recording per scenario."
        )

    X = df[feature_columns].copy()
    y = df["scenario"].map(
        {scenario: index for index, scenario in enumerate(SCENARIOS)}
    ).to_numpy()

    groups = df["source_file"].astype(str)

    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", StandardScaler(), numeric_columns),
            ("mode", OneHotEncoder(handle_unknown="ignore"), ["mode"]),
        ]
    )

    splitter = LeaveOneGroupOut()
    summary = []

    print("Windows:", len(df))
    print("Recordings:", groups.nunique())
    print("Numerical features:", len(numeric_columns))
    print("Operating modes:", sorted(df["mode"].unique()))
    print("Validation: Leave-One-Recording-Out (8 folds)")

    for model_name, classifier in build_models().items():
        print(f"\nEvaluating {model_name}")

        predictions = np.full(len(df), -1, dtype=int)

        for fold, (train_idx, test_idx) in enumerate(
            splitter.split(X, y, groups), start=1
        ):
            pipeline = Pipeline([
                ("preprocessing", preprocessor),
                ("classifier", classifier),
            ])

            pipeline.fit(X.iloc[train_idx], y[train_idx])
            predictions[test_idx] = pipeline.predict(X.iloc[test_idx])

            held_out = groups.iloc[test_idx].unique()[0]
            print(f"  Fold {fold}/8: {held_out}")

        if (predictions < 0).any():
            raise RuntimeError("Some windows did not receive predictions.")

        window_accuracy = accuracy_score(y, predictions)
        window_balanced_accuracy = balanced_accuracy_score(y, predictions)
        window_macro_f1 = f1_score(
            y, predictions, average="macro", zero_division=0
        )

        recording_results = []

        for source_file, indices in groups.groupby(groups).groups.items():
            idx = np.asarray(list(indices), dtype=int)

            actual = df.iloc[idx]["scenario"].iloc[0]

            predicted_index = np.bincount(
                predictions[idx], minlength=8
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

        pd.DataFrame({
            "source_file": groups,
            "actual_scenario": df["scenario"],
            "predicted_scenario": [
                SCENARIOS[index] for index in predictions
            ],
        }).to_csv(
            output_dir / f"{model_slug}_window_predictions.csv",
            index=False,
        )

        recording_df.to_csv(
            output_dir / f"{model_slug}_recording_predictions.csv",
            index=False,
        )

        cm = confusion_matrix(y, predictions, labels=np.arange(8))

        pd.DataFrame(
            cm,
            index=SCENARIOS,
            columns=SCENARIOS,
        ).to_csv(output_dir / f"{model_slug}_confusion_matrix.csv")

        report = classification_report(
            y,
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
        "windows": int(len(df)),
        "recordings": int(groups.nunique()),
        "scenarios": SCENARIOS,
        "numerical_features": numeric_columns,
        "categorical_features": ["mode"],
        "validation": "Leave-One-Recording-Out",
        "folds": 8,
        "models": list(build_models().keys()),
        "recording_label_limitation": (
            "Scenario labels are inherited from recordings. "
            "Per-window fault transition labels are not confirmed."
        ),
        "warning": (
            "Only one independent recording per scenario in this "
            "mode-specific experiment. Results are exploratory."
        ),
    }

    with open(output_dir / "experiment_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    return summary_df


def main():
    print("\n========== OPERATING MODE COMPARISON ==========")

    df = pd.read_csv(DATA_PATH)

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

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    experiments = {
        "L_only": df[df["mode"] == "L"].copy(),
        "M_only": df[df["mode"] == "M"].copy(),
        "Combined": df.copy(),
    }

    all_summaries = []

    for name, subset in experiments.items():
        experiment_dir = OUTPUT_DIR / name
        experiment_dir.mkdir(parents=True, exist_ok=True)

        result = run_experiment(
            subset.reset_index(drop=True),
            name,
            experiment_dir,
        )

        all_summaries.append(result)

    combined_summary = pd.concat(
        all_summaries,
        ignore_index=True,
    )

    combined_summary.to_csv(
        OUTPUT_DIR / "all_experiments_comparison.csv",
        index=False,
    )

    print("\n========== FINAL EXPERIMENT COMPARISON ==========")
    print(combined_summary.to_string(index=False))

    print("\nResults saved to:", OUTPUT_DIR)
    print("Original dataset and baseline results were not modified.")


if __name__ == "__main__":
    main()
