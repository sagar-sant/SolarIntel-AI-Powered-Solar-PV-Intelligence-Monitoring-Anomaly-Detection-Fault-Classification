"""Generate candidate fault-onset times for human review; never treat as ground truth."""
from pathlib import Path
import pandas as pd
import numpy as np
from preprocessing import load_recording, SIGNAL_COLUMNS

def candidate_onset(path, window_seconds=0.1, overlap=0.75):
    df = load_recording(path)
    dt = float(np.median(np.diff(df.Time.to_numpy())))
    n = max(10, int(round(window_seconds/dt)))
    step = max(1, int(round(n*(1-overlap))))
    rows, times = [], []
    for start in range(0, len(df)-n+1, step):
        w = df.iloc[start:start+n]
        row = {}
        for c in SIGNAL_COLUMNS:
            a = w[c].to_numpy(dtype=float)
            row[c+"_mean"] = np.mean(a)
            row[c+"_std"] = np.std(a)
        rows.append(row)
        times.append(float(w.Time.iloc[len(w)//2]))
    X = pd.DataFrame(rows)
    t = np.asarray(times)
    baseline = t <= t[0] + .30*(t[-1]-t[0])
    med = X.loc[baseline].median()
    mad = (X.loc[baseline]-med).abs().median()
    scale = (1.4826*mad).replace(0, np.nan)
    scale = scale.fillna(X.loc[baseline].std()).fillna(1e-9)
    z = ((X-med)/scale).abs().clip(upper=20)
    score = z.mean(axis=1).to_numpy()
    b = score[baseline]
    bmed = np.median(b)
    threshold = max(3.5, bmed + 6*1.4826*np.median(np.abs(b-bmed)))
    search = np.searchsorted(t, t[0]+.30*(t[-1]-t[0]))
    candidate = np.nan
    for i in range(search, len(score)-2):
        if np.all(score[i:i+3] > threshold):
            candidate = t[i]
            break
    return candidate, threshold

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--raw-dir",default="dataset/raw")
    p.add_argument("--out",default="results/metrics/candidate_transition_times.csv")
    a=p.parse_args()
    out=[]
    for f in sorted(Path(a.raw_dir).glob("*.csv")):
        if f.stem.startswith("F0"): 
            out.append({"file":f.name,"candidate_onset_s":np.nan,"status":"NORMAL RECORDING"})
        else:
            t,th=candidate_onset(f)
            out.append({"file":f.name,"candidate_onset_s":t,"threshold":th,
                        "status":"REVIEW REQUIRED" if np.isfinite(t) else "MANUAL REVIEW"})
    pd.DataFrame(out).to_csv(a.out,index=False)
