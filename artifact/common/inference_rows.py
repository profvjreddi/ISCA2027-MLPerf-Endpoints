"""The MLPerf Inference result rows every corpus-level count uses: one loader, so that units that cross-check
each other's counts (corpus, suites_state) read the same rows.

Rounds v0.7 to v6.1 come from the normalized public file. v0.5 comes from the MLCommons Tableau export: the public
file keeps only v0.5's Offline and Server rows (110), dropping its Single-stream and Multi-stream results. The Tableau
export holds every v0.5 row (654), of which 59 carry an accuracy value under a metric label (Top-1, mAP, BLEU) in
place of a model and are not performance results. The other 595 rows (166 Closed, 429 Open) are v0.5's published
results. Every public v0.5 public_id appears in the Tableau export (asserted).

Columns are renamed to the public schema. Model names follow the public file's rule (lowercase, spaces to hyphens);
scenario labels map Stream -> single_stream and MultiS -> multi_stream.

Hand-written content: the three metric labels and the scenario map below. It computes no paper number.
"""
import pandas as pd

PUBLIC = "inference/mlperf_inference_all_14_rounds_public.csv.gz"
V05_TABLEAU = "inference/inference_v0.5_tableau.csv"
V05_METRIC_LABELS = {"Top-1", "mAP", "BLEU"}
V05_SCENARIO = {"Offline": "offline", "Server": "server", "Stream": "single_stream", "MultiS": "multi_stream"}


def load_inference(raw):
    """Return (rows, record). raw is the data/raw folder path ending in '/'. record counts the v0.5 replacement."""
    d = pd.read_csv(raw + PUBLIC, low_memory=False)
    pub05 = d[d.release == "v0.5"]
    t_all = pd.read_csv(raw + V05_TABLEAU, low_memory=False)
    t = t_all[~t_all.model_mlc.isin(V05_METRIC_LABELS)].copy()
    assert set(pub05.public_id) <= set(t_all.public_id), "public v0.5 ids missing from the Tableau export"
    assert set(t.scenario) <= set(V05_SCENARIO), sorted(set(t.scenario) - set(V05_SCENARIO))
    t = t.rename(columns={"units": "unit"})
    t["canonical_model"] = t["model_raw"].str.strip().str.lower().str.replace(" ", "-", regex=False)
    t["scenario"] = t["scenario"].map(V05_SCENARIO)
    t["inferred"] = False
    t["source_url"] = "tableau:" + V05_TABLEAU
    record = {"public_rows": int(len(pub05)),
              "public_scenarios": sorted(pub05.scenario.dropna().unique().tolist()),
              "public_tracks": sorted(pub05.track.dropna().unique().tolist()),
              "tableau_rows": int(len(t_all)),
              "tableau_metric_label_rows": int(len(t_all) - len(t)),
              "rows_used": int(len(t)),
              "rows_used_by_division": {k: int(v) for k, v in t.division.value_counts().items()},
              "scenarios_used": {k: int(v) for k, v in t.scenario.value_counts().items()}}
    rows = pd.concat([d[d.release != "v0.5"], t[[c for c in d.columns if c in t.columns]]], ignore_index=True)
    return rows, record
