from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, LabelEncoder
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
OUTPUT_DIR = ROOT / "results" / "model_evaluation"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("\n========== SCENARIO CLASSIFICATION ==========")

    df = pd.read_csv(DATA_PATH)

    required = {"scenario", "mode", "source_file"}
    if not required.issubset(df.columns):
        raise ValueError(f"Missing required columns: {required - set(df.columns)}")

    if df["scenario"].isna().any() or df["mode"].isna().any():
        raise ValueError("Missing scenario or mode labels.")

    # Each recording must remain entirely within one validation fold.
    recordings = df.groupby("source_file").agg(
        scenario_count=("scenario", "nunique"),
        mode_count=("mode", "nunique"),
        window_count=("scenario", "size"),
    )

    if len(recordings) != 16:
        raise ValueError(
            f"Expected 16 unique recordings, found {len(recordings)}."
        )

    if (recordings["scenario_count"] != 1).any():
        raise ValueError("A recording contains more than one scenario label.")

    if (recordings["mode_count"] != 1).any():
        raise ValueError("A recording contains more than one operating mode.")

    class_counts = df.groupby("scenario")["source_file"].nunique()
    if len(class_counts) != 8 or (class_counts != 2).any():
        raise ValueError(
            "Expected eight scenarios with exactly two recordings per scenario."
        )

    excluded = {
        "window_start_s",
        "window_end_s",
        "scenario",
        "source_file",
    }

    feature_columns = [
        c for c in df.columns if c not in excluded
    ]

    numeric_columns = [
        c for c in feature_columns if c != "mode"
    ]

    if not numeric_columns:
        raise ValueError("No numerical feature columns found.")

    if not np.isfinite(df[numeric_columns].to_numpy(dtype=float)).all():
        raise ValueError("Numerical features contain NaN or infinite values.")

    X = df[feature_columns].copy()
    y_encoder = LabelEncoder()
    y = y_encoder.fit_transform(df["scenario"].astype(str))
    groups = df["source_file"].astype(str)

    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", StandardScaler(), numeric_columns),
            ("mode", OneHotEncoder(handle_unknown="ignore"), ["mode"]),
        ]
    )

    models = {
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_features="sqrt",
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "XGBoost": XGBClassifier(
            objective="multi:softprob",
            num_class=len(y_encoder.classes_),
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

    splitter = LeaveOneGroupOut()
    all_results = []
    summary = []

    print("Feature windows:", len(df))
    print("Unique recordings:", groups.nunique())
    print("Numerical features:", len(numeric_columns))
    print("Operating-mode feature: included")
    print("Validation: Leave-One-Recording-Out (16 folds)")
    print("Models:", ", ".join(models))

    for model_name, classifier in models.items():
        print(f"\nTraining and evaluating: {model_name}")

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

            held_out = groups.iloc[test_idx].unique()
            print(f"  Fold {fold:02d}/16: {held_out[0]}")

        if (predictions < 0).any():
            raise RuntimeError("Some windows did not receive predictions.")

        true_labels = y
        predicted_labels = predictions

        window_accuracy = accuracy_score(true_labels, predicted_labels)
        window_balanced_accuracy = balanced_accuracy_score(
            true_labels, predicted_labels
        )
        window_macro_f1 = f1_score(
            true_labels, predicted_labels, average="macro"
        )

        report = classification_report(
            true_labels,
            predicted_labels,
            labels=np.arange(len(y_encoder.classes_)),
            target_names=y_encoder.classes_,
            output_dict=True,
            zero_division=0,
        )

        cm = confusion_matrix(
            true_labels,
            predicted_labels,
            labels=np.arange(len(y_encoder.classes_)),
        )

        # One prediction per held-out recording, using majority vote.
        recording_results = []

        for source_file, indices in groups.groupby(groups).groups.items():
            idx = np.asarray(list(indices), dtype=int)
            actual = df.loc[idx, "scenario"].iloc[0]
            predicted_scenario = y_encoder.inverse_transform(
                [np.bincount(predictions[idx]).argmax()]
            )[0]

            recording_results.append({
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
            "model": model_name,
            "window_accuracy": window_accuracy,
            "window_balanced_accuracy": window_balanced_accuracy,
            "window_macro_f1": window_macro_f1,
            "recording_accuracy": recording_accuracy,
        })

        result_df = pd.DataFrame({
            "source_file": groups,
            "actual_scenario": df["scenario"],
            "predicted_scenario": y_encoder.inverse_transform(predictions),
        })
        result_df.to_csv(
            OUTPUT_DIR / f"{model_name.lower().replace(' ', '_')}_window_predictions.csv",
            index=False,
        )

        recording_df.to_csv(
            OUTPUT_DIR / f"{model_name.lower().replace(' ', '_')}_recording_predictions.csv",
            index=False,
        )

        pd.DataFrame(
            cm,
            index=y_encoder.classes_,
            columns=y_encoder.classes_,
        ).to_csv(
            OUTPUT_DIR / f"{model_name.lower().replace(' ', '_')}_confusion_matrix.csv"
        )

        pd.DataFrame(report).transpose().to_csv(
            OUTPUT_DIR / f"{model_name.lower().replace(' ', '_')}_classification_report.csv"
        )

        print(f"  Window accuracy:          {window_accuracy:.4f}")
        print(f"  Window balanced accuracy:{window_balanced_accuracy:.4f}")
        print(f"  Window macro-F1:          {window_macro_f1:.4f}")
        print(f"  Recording accuracy:      {recording_accuracy:.4f}")

    summary_df = pd.DataFrame(summary)
    summary_df.to_csv(OUTPUT_DIR / "model_comparison.csv", index=False)

    metadata = {
        "dataset": str(DATA_PATH.relative_to(ROOT)),
        "windows": int(len(df)),
        "recordings": int(groups.nunique()),
        "scenarios": list(y_encoder.classes_),
        "numerical_features": numeric_columns,
        "categorical_features": ["mode"],
        "validation": "Leave-One-Recording-Out",
        "folds": 16,
        "models": list(models.keys()),
        "warning": (
            "Only two independent recordings per scenario. "
            "Results are preliminary and require cautious interpretation."
        ),
    }

    with open(OUTPUT_DIR / "experiment_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n========== MODEL COMPARISON ==========")
    print(summary_df.to_string(index=False))
    print("\nResults saved to:", OUTPUT_DIR)
    print("Original feature dataset was not modified.")


if __name__ == "__main__":
    main()
