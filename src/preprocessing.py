from pathlib import Path
import pandas as pd
import numpy as np

EXPECTED_COLUMNS = ["Time","Ipv","Vpv","Vdc","ia","ib","ic","va","vb","vc","Iabc","If","Vabc","Vf"]
SIGNAL_COLUMNS = EXPECTED_COLUMNS[1:]

def load_recording(path):
    df = pd.read_csv(path)
    missing = sorted(set(EXPECTED_COLUMNS) - set(df.columns))
    if missing:
        raise ValueError(f"{path}: missing columns {missing}")
    df = df[EXPECTED_COLUMNS].copy()
    for c in EXPECTED_COLUMNS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if df.isna().any().any():
        raise ValueError(f"{path}: contains missing/non-numeric values; investigate before modeling")
    if not df["Time"].is_monotonic_increasing:
        raise ValueError(f"{path}: Time is not monotonically increasing")
    return df

def make_window_features(x, sample_interval_s, window_seconds=0.2, overlap=0.5):
    """Create statistical features for a single labeled recording segment."""
    if not 0 <= overlap < 1:
        raise ValueError("overlap must be in [0, 1)")
    n = max(2, int(round(window_seconds / sample_interval_s)))
    step = max(1, int(round(n * (1-overlap))))
    rows = []
    for start in range(0, len(x)-n+1, step):
        w = x.iloc[start:start+n]
        row = {"window_start_s": float(w.Time.iloc[0]),
               "window_end_s": float(w.Time.iloc[-1])}
        for col in SIGNAL_COLUMNS:
            a = w[col].to_numpy(dtype=float)
            row[f"{col}_mean"] = float(np.mean(a))
            row[f"{col}_std"] = float(np.std(a, ddof=1))
            row[f"{col}_rms"] = float(np.sqrt(np.mean(a*a)))
            row[f"{col}_min"] = float(np.min(a))
            row[f"{col}_max"] = float(np.max(a))
            row[f"{col}_ptp"] = float(np.ptp(a))
        rows.append(row)
    return pd.DataFrame(rows)

def build_labeled_features(raw_dir, confirmed_onsets_csv, output_csv,
                           window_seconds=0.2, overlap=0.5, guard_seconds=0.1):
    """
    confirmed_onsets_csv must contain columns:
      file, confirmed_onset_s
    F0 recordings are labeled normal throughout.
    Fault recordings are labeled pre-onset normal / post-onset fault.
    Windows overlapping the onset guard interval are discarded.
    """
    onsets = pd.read_csv(confirmed_onsets_csv).set_index("file")
    all_features = []
    for path in sorted(Path(raw_dir).glob("*.csv")):
        df = load_recording(path)
        scenario = int(path.stem[1])
        mode = path.stem[2]
        if scenario == 0:
            onset = np.inf
        else:
            if path.name not in onsets.index or pd.isna(onsets.loc[path.name, "confirmed_onset_s"]):
                raise ValueError(f"Missing manually confirmed onset for {path.name}")
            onset = float(onsets.loc[path.name, "confirmed_onset_s"])
        dt = float(np.median(np.diff(df.Time.to_numpy())))
        feats = make_window_features(df, dt, window_seconds, overlap)
        mid = (feats.window_start_s + feats.window_end_s)/2
        half = window_seconds/2
        labels = np.where(mid < onset-guard_seconds, 0, 1)
        if scenario == 0:
            labels[:] = 0
        keep = np.ones(len(feats), dtype=bool)
        if scenario != 0:
            keep = ~((feats.window_start_s <= onset+guard_seconds) &
                     (feats.window_end_s >= onset-guard_seconds))
        feats = feats.loc[keep].copy()
        labels = labels[keep]
        feats["label_binary"] = labels
        feats["label_multiclass"] = scenario
        feats["scenario"] = f"F{scenario}"
        feats["mode"] = mode
        feats["source_file"] = path.name
        all_features.append(feats)
    result = pd.concat(all_features, ignore_index=True)
    result.to_csv(output_csv, index=False)
    return result
