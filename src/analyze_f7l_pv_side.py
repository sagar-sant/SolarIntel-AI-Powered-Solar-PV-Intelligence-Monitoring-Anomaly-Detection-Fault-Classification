import numpy as np

from backend.app.services.anomaly_service_experimental import (
    _load_recording,
    _extract_features,
    BIN_WIDTH_SECONDS,
)

DATASET_ID = "f72cbb1a-8f24-469d-b160-3634b4515641"

BASELINE_START = 0.20
BASELINE_END = 8.20

PERCENTILE = 99
MIN_CONSECUTIVE_BINS = 3
MERGE_GAP_BINS = 12

# Load the original stored recording and extract 20 ms features.
metadata, raw, time_column = _load_recording(DATASET_ID)
features = _extract_features(raw, time_column)

# Select the provisional baseline.
baseline = features[
    (features["time_s"] >= BASELINE_START) &
    (features["time_s"] < BASELINE_END)
].copy()

expected_bins = int(
    (BASELINE_END - BASELINE_START) / BIN_WIDTH_SECONDS
)
minimum_bins = int(np.ceil(expected_bins * 0.95))

if len(baseline) < minimum_bins:
    raise RuntimeError(
        f"Insufficient baseline windows: {len(baseline)} "
        f"(minimum required: {minimum_bins})"
    )

# Analyse PV-side current and voltage mean and population standard deviation.
feature_columns = [
    "Ipv_mean",
    "Ipv_std",
    "Vpv_mean",
    "Vpv_std",
]

parameters = {}

for column in feature_columns:
    values = baseline[column].to_numpy(dtype=float)

    center = float(np.median(values))
    mad = float(np.median(np.abs(values - center)))
    robust_scale = 1.4826 * mad
    standard_deviation = float(np.std(values, ddof=1))

    scale = max(
        robust_scale,
        0.1 * standard_deviation,
        0.01 * abs(center),
        1e-9,
    )

    parameters[column] = (center, scale)

# Calculate absolute normalized deviations.
deviations = []

for column in feature_columns:
    center, scale = parameters[column]

    deviation = (
        features[column].to_numpy(dtype=float) - center
    ) / scale

    deviations.append(np.abs(deviation))

deviation_matrix = np.column_stack(deviations)

# Use the same 75th-percentile aggregation.
scores = np.percentile(deviation_matrix, 75, axis=1)

# Calculate the threshold exclusively from baseline scores.
baseline_mask = (
    (features["time_s"].to_numpy() >= BASELINE_START) &
    (features["time_s"].to_numpy() < BASELINE_END)
)

threshold = float(
    np.percentile(scores[baseline_mask], PERCENTILE)
)

raw_flags = scores > threshold

# Apply three-consecutive-bin persistence.
active = np.zeros(len(raw_flags), dtype=bool)
run_start = None

for index, flag in enumerate(raw_flags):
    if flag and run_start is None:
        run_start = index

    if not flag and run_start is not None:
        if index - run_start >= MIN_CONSECUTIVE_BINS:
            active[run_start:index] = True
        run_start = None

if run_start is not None:
    if len(raw_flags) - run_start >= MIN_CONSECUTIVE_BINS:
        active[run_start:] = True

# Extract original persistence-qualified events.
original_events = []
event_start = None

for index, flag in enumerate(active):
    if flag and event_start is None:
        event_start = index

    if not flag and event_start is not None:
        original_events.append((event_start, index - 1))
        event_start = None

if event_start is not None:
    original_events.append((event_start, len(active) - 1))

# Merge nearby intervals for reporting only.
merged_events = []

for start, end in original_events:
    if not merged_events:
        merged_events.append([start, end])
    elif start - merged_events[-1][1] - 1 <= MERGE_GAP_BINS:
        merged_events[-1][1] = end
    else:
        merged_events.append([start, end])

print("F7L PV-SIDE ANOMALY ANALYSIS")
print("=" * 65)
print("Filename:", metadata["filename"])
print("Subsystem: PV side")
print("Signals:", ", ".join(feature_columns))
print("Recording windows:", len(features))
print("Recording duration:", f"{features['time_s'].max():.4f} s")
print("Baseline windows:", len(baseline))
print(
    f"Baseline interval: {BASELINE_START:.2f}–"
    f"{BASELINE_END:.2f} s"
)
print("Threshold:", f"{threshold:.6f}")
print("Raw above-threshold bins:", int(raw_flags.sum()))
print("Persistence-qualified bins:", int(active.sum()))
print("Original events:", len(original_events))
print("Merged events (240 ms):", len(merged_events))

print("\nORIGINAL EVENTS")
for number, (start, end) in enumerate(original_events, 1):
    start_time = (
        features["time_s"].iloc[start] - BIN_WIDTH_SECONDS / 2
    )
    end_time = (
        features["time_s"].iloc[end] + BIN_WIDTH_SECONDS / 2
    )

    print(
        f"{number}. {start_time:.2f}–{end_time:.2f} s "
        f"({end - start + 1} active bins)"
    )

print("\nMERGED REPORTING INTERVALS")
for number, (start, end) in enumerate(merged_events, 1):
    start_time = (
        features["time_s"].iloc[start] - BIN_WIDTH_SECONDS / 2
    )
    end_time = (
        features["time_s"].iloc[end] + BIN_WIDTH_SECONDS / 2
    )

    active_bins = int(active[start:end + 1].sum())
    span_bins = end - start + 1

    print(
        f"{number}. {start_time:.2f}–{end_time:.2f} s "
        f"(span: {span_bins} bins; active: {active_bins} bins)"
    )

print("\nNo source data or existing project files were modified.")
