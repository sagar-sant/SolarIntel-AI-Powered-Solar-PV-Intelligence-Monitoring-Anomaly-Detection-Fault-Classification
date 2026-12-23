# Multi-Subsystem Anomaly Detection Methodology

## 1. Purpose and scope

This document records the provisional methodology selected for the
Solar PV AI Intelligence Platform capstone.

The detector analyses historical GPVS-Faults CSV recordings and identifies
unusual temporal changes in three electrical measurement subsystems:

1. PV-side measurements
2. DC-link measurement
3. Grid-side measurements

The method is intended for research and experimental monitoring. It is
not a certified protection system, a validated industrial fault detector,
or a live hardware monitoring system.

## 2. Input data and subsystem definitions

The input consists of time-stamped electrical measurements from the
GPVS-Faults dataset.

| Subsystem | Signals |
|---|---|
| PV side | Ipv, Vpv |
| DC link | Vdc |
| Grid side | ia, ib, ic, va, vb, vc, Iabc, If, Vabc, Vf |

The detector processes each recording independently using an internal
historical baseline. It does not require a separate fault-free recording
to calculate the temporal baseline.

## 3. Signal binning and feature extraction

The recording is divided into consecutive 20 ms bins.

A bin is retained only when it contains at least 190 valid samples.
For every signal in each retained bin, the following features are calculated:

- Mean
- Population standard deviation (ddof = 0)
- Root mean square (RMS)

For a signal x with N samples:

    mean(x) = (1/N) * sum(x_i)

    std(x) = sqrt((1/N) * sum((x_i - mean(x))^2))

    RMS(x) = sqrt((1/N) * sum(x_i^2))

## 4. Baseline estimation

The baseline estimation interval is 1.0–3.0 seconds.

For each feature, the baseline centre is its median:

    centre = median(baseline feature values)

The robust scale is:

    scale = max(
        1.4826 * MAD,
        0.1 * standard_deviation,
        0.01 * abs(centre),
        1e-9
    )

where MAD is the median absolute deviation from the median.

The normalized deviation of feature j at time t is:

    deviation_j(t) = abs(feature_j(t) - centre_j) / scale_j

This measures deviation from the recording's own baseline. It does not
identify the physical cause of a change.

## 5. Subsystem anomaly score

For each subsystem, normalized feature deviations are aggregated using
the 75th percentile:

    subsystem_score(t) = percentile_75(deviations(t))

The three subsystem scores are evaluated independently.

P75 is retained as the provisional primary configuration. P80 and P90
were evaluated as sensitivity alternatives, but their behaviour was
inconsistent across recordings. They changed event fragmentation and
introduced or removed events in some recordings.

P75 is an engineering selection for the current implementation, not a
proven optimal aggregation method.

## 6. Threshold calibration

Threshold calibration uses the interval 3.0–5.0 seconds.

For each subsystem independently:

    threshold = percentile_99(calibration subsystem scores)

The monitoring interval begins at 5.0 seconds.

The threshold is recording-specific and subsystem-specific. Threshold
values should not be compared directly between recordings as if they
were a common physical measurement.

Calibration and monitoring intervals belong to the same recording.
This is retrospective within-recording calibration, not independent
cross-recording validation.

## 7. Alarm persistence and event reporting

A bin is marked anomalous when:

    subsystem_score(t) > threshold

An event is reported when at least three consecutive bins exceed the
threshold. With 20 ms bins, this corresponds to a nominal persistence
duration of 60 ms.

The primary event output preserves contiguous alarm intervals. A single
inactive bin separates two events under this definition.

Optional event-gap consolidation may be used for supplementary reporting,
but must not replace or overwrite the original alarm trace or event
boundaries. Consolidated intervals must be identified as post-processing
and must not be interpreted as confirmed physical faults.

## 8. Selected provisional configuration

| Parameter | Selected value |
|---|---|
| Bin duration | 20 ms |
| Minimum samples per bin | 190 |
| Features | Mean, population standard deviation, RMS |
| Baseline interval | 1.0–3.0 s |
| Calibration interval | 3.0–5.0 s |
| Monitoring start | 5.0 s |
| Feature normalization | Median and robust scale |
| Subsystem aggregation | P75 |
| Threshold | P99 of calibration scores |
| Persistence | 3 consecutive bins |
| Score smoothing | Disabled |
| Primary event gap merging | Disabled |

## 9. Experimental findings and limitations

P75, P80 and P90 aggregation methods were compared across all 16
recordings. Persistence and smoothing alternatives were also investigated.

The experiments revealed that:

- P75 can produce fragmented event intervals in some recordings,
  particularly F2L.
- P80 reduces some fragmentation but does not behave consistently across
  all recordings.
- P90 can reduce fragmentation but also changes event behaviour in
  other recordings.
- Longer persistence and score smoothing can reduce fragmentation, but
  may also change alarm duration and detection start time.
- The two fault-free recordings used as controls did not produce
  qualifying three-bin events in the P75 experiment. This is a limited
  sanity check, not a general false-alarm-rate validation.
- Some fault-labelled recordings do not produce qualifying events under
  the selected configuration.
- Recording-level scenario labels do not establish exact fault onset
  times for individual windows.

The detector identifies statistical changes in measured signals. An
alarm is not, by itself, proof of a physical fault, its cause, severity,
or location.

## 10. Validation still required

Before making performance claims, the following work remains necessary:

1. Verify implementation consistency between this methodology and the
   integrated backend service.
2. Test all 16 recordings through the final API.
3. Check repeatability of scores, thresholds and event boundaries.
4. Compare detections against independently confirmed transition labels
   where defensible labels are available.
5. Report missed detections, nuisance detections and limitations.
6. Evaluate performance at recording level and avoid treating overlapping
   windows as statistically independent observations.

No validated detection accuracy, false-alarm rate, fault-localization
accuracy, or real-time performance is claimed by this document.

## 11. Implementation status

This document records the selected provisional research configuration.
It does not establish that the multi-subsystem detector is already
integrated into the API or dashboard.

Integration and end-to-end validation are separate development tasks.
