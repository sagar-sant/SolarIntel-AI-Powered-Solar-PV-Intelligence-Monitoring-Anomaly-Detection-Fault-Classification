import { useState } from "react";

type ModelName = "Random Forest" | "XGBoost" | "SVM";

const classes = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7"];

const results: Record<ModelName, {
  accuracy: number;
  balanced: number;
  macroF1: number;
  recording: number;
  matrix: number[][];
}> = {
  "Random Forest": {
    accuracy: 0.1296037296037296,
    balanced: 0.12171052631578946,
    macroF1: 0.1123032904148784,
    recording: 0.1875,
    matrix: [
      [0,0,1,131,0,150,0,0],
      [0,0,68,150,0,48,0,0],
      [0,31,0,81,0,147,0,25],
      [9,83,1,0,0,74,0,3],
      [0,107,1,0,143,35,0,0],
      [14,2,40,24,0,135,32,38],
      [0,0,0,26,0,143,0,117],
      [0,0,1,119,0,148,18,0]
    ]
  },
  "XGBoost": {
    accuracy: 0.06293706293706294,
    balanced: 0.06118466157165848,
    macroF1: 0.049007094833406525,
    recording: 0,
    matrix: [
      [0,0,1,0,0,281,0,0],
      [25,0,18,177,8,37,0,1],
      [3,0,0,72,46,146,0,17],
      [20,120,4,7,0,19,0,0],
      [26,103,139,18,0,0,0,0],
      [84,4,5,5,35,61,45,46],
      [0,0,1,0,0,76,67,142],
      [0,5,2,0,0,124,155,0]
    ]
  },
  "SVM": {
    accuracy: 0.11981351981351981,
    balanced: 0.11281203316807031,
    macroF1: 0.1290661042984717,
    recording: 0.1875,
    matrix: [
      [0,74,14,175,0,19,0,0],
      [14,0,10,185,0,57,0,0],
      [0,14,0,135,1,110,0,24],
      [4,117,22,1,0,17,0,9],
      [8,3,11,130,133,0,1,0],
      [72,19,36,12,0,123,12,11],
      [0,0,0,0,0,2,0,284],
      [1,0,5,18,0,7,255,0]
    ]
  }
};

const modelNames: ModelName[] = ["Random Forest", "XGBoost", "SVM"];

const percent = (n: number) => `${(n * 100).toFixed(2)}%`;

export default function ModelEvaluation() {
  const [selected, setSelected] = useState<ModelName>("Random Forest");
  const model = results[selected];
  const matrixTotal = model.matrix.flat().reduce((a, b) => a + b, 0);
  const maxValue = Math.max(...model.matrix.flat());

  return (
    <div className="model-evaluation-page">
      <section className="panel me-intro">
        <div>
          <div className="me-eyebrow">SUPERVISED LEARNING / EXPERIMENTAL RESULTS</div>
          <h2>Scenario Classification Evaluation</h2>
          <p>
            Comparison of three supervised models using recording-independent
            validation on the GPVS-Faults dataset.
          </p>
        </div>
        <span className="me-status">Preliminary evaluation</span>
      </section>

      <section className="me-metric-grid">
        <article className="panel me-metric">
          <span>Window samples</span><strong>2,145</strong>
          <small>Evaluated feature windows</small>
        </article>
        <article className="panel me-metric">
          <span>Independent recordings</span><strong>16</strong>
          <small>Two recordings per scenario</small>
        </article>
        <article className="panel me-metric">
          <span>Scenario classes</span><strong>8</strong>
          <small>F0 through F7</small>
        </article>
        <article className="panel me-metric">
          <span>Numerical features</span><strong>78</strong>
          <small>13 signals × 6 features</small>
        </article>
      </section>

      <section className="panel me-section">
        <h3>Model comparison</h3>
        <p className="me-subtitle">
          Leave-One-Recording-Out cross-validation results.
        </p>
        <div className="me-table-wrap">
          <table className="me-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>Window accuracy</th>
                <th>Balanced accuracy</th>
                <th>Macro F1</th>
                <th>Recording accuracy</th>
              </tr>
            </thead>
            <tbody>
              {modelNames.map(name => {
                const item = results[name];
                return (
                  <tr key={name} className={selected === name ? "me-selected-row" : ""}>
                    <td>
                      <button className="me-model-button" onClick={() => setSelected(name)}>
                        {name}
                      </button>
                    </td>
                    <td>{percent(item.accuracy)}</td>
                    <td>{percent(item.balanced)}</td>
                    <td>{percent(item.macroF1)}</td>
                    <td>{percent(item.recording)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="me-footnote">
          The 12.50% reference is the expected accuracy of uniform random guessing
          across eight classes. It is not a separately trained baseline.
        </p>
      </section>

      <section className="panel me-section">
        <div className="me-section-heading">
          <div>
            <h3>Confusion matrix</h3>
            <p className="me-subtitle">
              Rows are actual scenarios; columns are predicted scenarios.
            </p>
          </div>
          <select value={selected} onChange={e => setSelected(e.target.value as ModelName)}>
            {modelNames.map(name => <option key={name}>{name}</option>)}
          </select>
        </div>
        <div className="me-matrix-scroll">
          <table className="me-matrix">
            <thead>
              <tr>
                <th>Actual / Predicted</th>
                {classes.map(c => <th key={c}>{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {model.matrix.map((row, ri) => (
                <tr key={classes[ri]}>
                  <th>{classes[ri]}</th>
                  {row.map((value, ci) => (
                    <td
                      key={`${ri}-${ci}`}
                      className={ri === ci ? "me-diagonal" : ""}
                      style={{
                        backgroundColor: value
                          ? `rgba(45,120,190,${0.06 + 0.48 * value / maxValue})`
                          : undefined
                      }}
                      title={`Actual ${classes[ri]}, predicted ${classes[ci]}: ${value}`}
                    >
                      {value}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="me-footnote">
          Matrix total: {matrixTotal.toLocaleString()} evaluated windows.
        </p>
      </section>

      <section className="panel me-section">
        <h3>Validation methodology</h3>
        <div className="me-method-grid">
          <div><span>Validation strategy</span><strong>Leave-One-Recording-Out</strong></div>
          <div><span>Cross-validation folds</span><strong>16</strong></div>
          <div><span>Input features</span><strong>78 numerical + operating mode</strong></div>
          <div><span>Models evaluated</span><strong>Random Forest, XGBoost, SVM</strong></div>
        </div>
        <p className="me-footnote">
          Preprocessing was fitted within each training fold. Each fold held out
          one complete recording for evaluation.
        </p>
      </section>

      <section className="panel me-section">
        <h3>Interpretation and limitations</h3>
        <ul className="me-limitations">
          <li>
            All three models show weak eight-class scenario classification
            performance. Random Forest and SVM are close to the 12.50% uniform
            random-guess reference; XGBoost is below it.
          </li>
          <li>
            Recording-level accuracy is 18.75% for Random Forest and SVM, and
            0% for XGBoost. These results do not demonstrate reliable
            scenario classification.
          </li>
          <li>
            Only two independent recordings are available per scenario,
            limiting the strength and generalisability of the evaluation.
          </li>
          <li>
            Scenario labels are inherited from each recording. They are not
            verified window-level fault-onset labels; some windows may represent
            periods before a fault transition.
          </li>
          <li>
            This experiment evaluates supervised scenario classification. It
            does not validate temporal anomaly detection, physical fault
            localization, or live-system performance.
          </li>
        </ul>
        <div className="me-conclusion">
          <strong>Research conclusion</strong>
          <p>
            The current results are preliminary and do not support a claim of
            reliable eight-class fault-scenario classification. The findings
            should be reported transparently and used to guide further dataset
            and label validation.
          </p>
        </div>
      </section>
    </div>
  );
}
