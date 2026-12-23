# Dataset-Wide Temporal Anomaly Validation Report

**Project:** AI-Based Monitoring, Fault Detection, and Localization of Renewable Energy Systems  
**Dataset:** GPVS-Faults  
**Validation export:** `results/metrics/temporal_validation_20261219_142834`  
**Analysis type:** Experimental, within-recording temporal anomaly detection

## 1. Executive Summary

The selected temporal anomaly detection method was executed against all 16 GPVS-Faults recordings. All 16 analyses completed successfully, with 0 failures.

The exported event log contains **81 persistence-qualified event records**:
- PV-side: 15
- DC-link: 9
- Grid-side: 57

The sum of the recorded event durations is **91.38 seconds**. This is a sum across subsystem event records. Events in different subsystems may overlap in time, so this value must not be interpreted as unique elapsed recording time.

These results describe the behaviour of the selected experimental detector. They are not classification accuracy, fault-location accuracy, recall, precision, or false-alarm-rate measurements.

## 2. Dataset and Recording Labels

The dataset README describes 16 experimental recordings. Its naming convention is:
- `F0`: fault-free experiment.
- `F1` to `F7`: seven fault-scenario categories.
- `L`: Limited Power Point Tracking (IPPT) mode.
- `M`: Maximum Power Point Tracking (MPPT) mode.

The dataset includes PV-side, DC-link, three-phase grid, and estimated positive-sequence measurements. The README describes manually introduced faults, noisy high-frequency measurements, disturbances, and variations in temperature and insolation.

The detector was applied to the available CSV recordings. The results should be interpreted in the context of these experimental recordings, not as evidence of performance on arbitrary field installations.

## 3. Detection Method

The selected method is a statistical temporal-change detector. It evaluates changes within each recording rather than requiring a separate fault-free reference recording.

The provisional configuration used for this validation was:

| Parameter | Configuration |
|---|---|
| Time-bin width | 20 ms |
| Minimum samples per bin | 190 |
| Baseline interval | 1 to 3 s |
| Calibration interval | 3 to 5 s |
| Monitoring interval | 5 s onward |
| Features | Mean, standard deviation, RMS |
| Baseline centre | Median |
| Robust scale | MAD-based, with scale safeguards |
| Subsystem aggregation | 75th percentile (P75) |
| Threshold calibration | 99th percentile (P99) |
| Persistence requirement | 3 consecutive bins (60 ms) |

The PV-side subsystem uses `Ipv` and `Vpv`; the DC-link subsystem uses `Vdc`; the grid-side subsystem uses the available phase and estimated grid measurements.

The detector reports raw threshold exceedances separately from persistence-qualified windows and grouped event records. A qualified event is therefore not equivalent to a single raw threshold exceedance.

The configuration remains provisional and requires independent validation.

## 4. Recording-Level Results

The table below reports the monitoring-bin count, raw threshold exceedances, persistence-qualified bins, and grouped event records for each subsystem.

- **Raw:** number of monitoring bins exceeding the subsystem threshold.
- **Qualified bins:** bins retained after the persistence rule.
- **Events:** contiguous groups of qualified bins reported as event records.

| Recording | Monitoring bins | PV raw | PV qualified bins | PV events | DC raw | DC qualified bins | DC events | Grid raw | Grid qualified bins | Grid events | Total events |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F0L | 468 | 13 | 3 | 1 | 9 | 0 | 0 | 7 | 0 | 0 | 1 |
| F0M | 455 | 1 | 0 | 0 | 7 | 0 | 0 | 5 | 0 | 0 | 0 |
| F1L | 395 | 13 | 0 | 0 | 215 | 212 | 1 | 178 | 174 | 5 | 6 |
| F1M | 445 | 276 | 272 | 1 | 274 | 272 | 1 | 277 | 272 | 1 | 3 |
| F2L | 460 | 19 | 0 | 0 | 268 | 266 | 1 | 202 | 190 | 44 | 45 |
| F2M | 470 | 3 | 0 | 0 | 285 | 283 | 1 | 287 | 285 | 1 | 2 |
| F3L | 267 | 30 | 22 | 5 | 73 | 71 | 1 | 75 | 72 | 1 | 7 |
| F3M | 99 | 1 | 0 | 0 | 13 | 12 | 1 | 14 | 13 | 1 | 2 |
| F4L | 470 | 4 | 0 | 0 | 11 | 0 | 0 | 8 | 0 | 0 | 0 |
| F4M | 470 | 3 | 0 | 0 | 3 | 0 | 0 | 5 | 3 | 1 | 1 |
| F5L | 465 | 360 | 358 | 1 | 360 | 358 | 1 | 360 | 358 | 1 | 3 |
| F5M | 470 | 350 | 350 | 2 | 351 | 351 | 1 | 351 | 351 | 1 | 4 |
| F6L | 470 | 21 | 12 | 4 | 8 | 0 | 0 | 2 | 0 | 0 | 4 |
| F6M | 470 | 13 | 3 | 1 | 11 | 0 | 0 | 13 | 0 | 0 | 1 |
| F7L | 470 | 14 | 0 | 0 | 13 | 0 | 0 | 5 | 0 | 0 | 0 |
| F7M | 470 | 4 | 0 | 0 | 14 | 3 | 1 | 15 | 3 | 1 | 2 |

## 5. Event Distribution

### 5.1 Events by subsystem

| Subsystem | Qualified event records |
| --- | --- |
| PV_side | 15 |
| DC_link | 9 |
| Grid_side | 57 |

### 5.2 Events by recording

| Recording | PV events | DC events | Grid events | Total |
| --- | --- | --- | --- | --- |
| F0L | 1 | 0 | 0 | 1 |
| F0M | 0 | 0 | 0 | 0 |
| F1L | 0 | 1 | 5 | 6 |
| F1M | 1 | 1 | 1 | 3 |
| F2L | 0 | 1 | 44 | 45 |
| F2M | 0 | 1 | 1 | 2 |
| F3L | 5 | 1 | 1 | 7 |
| F3M | 0 | 1 | 1 | 2 |
| F4L | 0 | 0 | 0 | 0 |
| F4M | 0 | 0 | 1 | 1 |
| F5L | 1 | 1 | 1 | 3 |
| F5M | 2 | 1 | 1 | 4 |
| F6L | 4 | 0 | 0 | 4 |
| F6M | 1 | 0 | 0 | 1 |
| F7L | 0 | 0 | 0 | 0 |
| F7M | 0 | 1 | 1 | 2 |

### 5.3 Longest reported events

| Recording | Subsystem | Start (s) | End (s) | Duration (s) | Bins |
| --- | --- | --- | --- | --- | --- |
| F5L | PV_side | 7.14 | 14.30 | 7.16 | 358 |
| F5L | DC_link | 7.14 | 14.30 | 7.16 | 358 |
| F5L | Grid_side | 7.14 | 14.30 | 7.16 | 358 |
| F5M | DC_link | 7.38 | 14.40 | 7.02 | 351 |
| F5M | Grid_side | 7.38 | 14.40 | 7.02 | 351 |
| F2M | Grid_side | 8.70 | 14.40 | 5.70 | 285 |
| F2M | DC_link | 8.74 | 14.40 | 5.66 | 283 |
| F1M | PV_side | 8.46 | 13.90 | 5.44 | 272 |
| F1M | DC_link | 8.46 | 13.90 | 5.44 | 272 |
| F1M | Grid_side | 8.46 | 13.90 | 5.44 | 272 |

The longest event records include sustained subsystem deviations in F5L and F5M. These are detector outputs and should not be interpreted as independently confirmed physical fault durations.

## 6. Important Observations

### 6.1 Fault-free controls

- **F0L:** one PV-side event was reported, lasting approximately 0.06 s. This is a nuisance-event candidate because the recording is labelled fault-free. It is not a confirmed physical fault.
- **F0M:** no persistence-qualified events were reported.

The F0L result demonstrates that the selected method can produce an event in a fault-free recording. The two controls are insufficient to establish a general false-alarm rate.

### 6.2 Fault-labelled recordings with no qualified events

F4L and F7L produced no persistence-qualified events. Their raw exceedances did not satisfy the three-consecutive-bin persistence requirement. This is a potential missed-detection concern, but without independent onset labels and confirmed event ground truth, these results cannot be designated confirmed false negatives.

F4M and other recordings also contain subsystem-level differences in the number of qualified events. The detector's output should not be treated as a definitive diagnosis of the scenario label.

### 6.3 F2L grid-side fragmentation

F2L contains 44 separate grid-side event records. The high number of separate records indicates fragmented threshold-qualified activity. It should be reported as observed rather than automatically merged. Changing persistence, smoothing, or event-merging rules without independent validation could alter the reported results and should be treated as a separate method change.

### 6.4 Shorter recordings

The monitoring-bin counts vary across recordings. In particular, F3M contains 99 monitoring bins in this export, while F3L contains 267. Comparisons of event counts should therefore consider the different monitoring durations.

## 7. Data and Sampling Documentation Caveat

The supplied GPVS-Faults README states an average sampling interval of 9.9989 microseconds, corresponding to approximately 100 kHz.

An earlier inspection of the supplied CSV timestamps estimated a median interval near 99.997 microseconds, corresponding to approximately 10 kHz. These two figures differ by approximately a factor of ten.

This discrepancy is recorded as an unresolved data-documentation issue. The report does not silently substitute one value for the other. Sampling-frequency-dependent claims should be treated cautiously until the raw timestamps and dataset documentation are reconciled.

## 8. Limitations

1. The recordings have scenario-level labels, but the validation export does not provide independently confirmed fault-onset labels for each event.
2. The reported event records are algorithm outputs, not verified physical fault events.
3. The results do not establish fault classification accuracy, fault localization accuracy, precision, recall, F1-score, or a general false-alarm rate.
4. A zero-event result does not prove that a recording contains no detectable or physical fault condition.
5. An event in a fault-free recording does not by itself identify the physical cause of the deviation.
6. The P75 aggregation, P99 threshold, baseline/calibration intervals, and persistence requirement are provisional design choices.
7. The method has been evaluated on historical CSV data. It has not been demonstrated as a live monitoring or protection system.
8. No industrial protection, operational safety, or certification claim is made.

## 9. Conclusions

The temporal anomaly analysis completed successfully for all 16 GPVS-Faults recordings and generated 81 persistence-qualified event records. The results show that the method produces different subsystem-level responses across the available scenarios and operating modes.

The fault-free controls, zero-event fault-labelled recordings, and fragmented F2L grid-side events are important findings and should remain visible in the evaluation. They demonstrate why event counts alone are insufficient to claim detection accuracy.

The current results support an experimental temporal anomaly detection workflow and a transparent dashboard demonstration. They do not yet establish verified fault diagnosis, fault localization, or generalizable detection performance.

## 10. Reproducibility and Source Files

The report was generated from the following existing validation exports:

- `recording_summary.csv`
- `detected_events.csv`
- `api_responses.json`

All three are retained in:

`results/metrics/temporal_validation_20261219_142834`

The report-generation step reads the summary and event CSV files and does not modify the original recordings, processed dataset, or API response archive.

---
**Status:** Experimental validation summary; independent ground-truth validation remains necessary.


