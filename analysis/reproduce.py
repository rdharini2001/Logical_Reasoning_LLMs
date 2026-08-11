#!/usr/bin/env python3
"""Reproduce the released DiagRare benchmark statistics and model results."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import math

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"

MODEL_FILES = {
    "GPT-5.3 Instant": "gpt_5_3_instant.csv",
    "GPT-5.4 Thinking": "gpt_5_4_thinking.csv",
    "Gemini 3 Thinking": "gemini_3_thinking.csv",
    "Claude Sonnet 4.6": "claude_sonnet_4_6.csv",
    "DeepSeek-V3": "deepseek_v3.csv",
}


def split_findings(value: object) -> set[str]:
    if pd.isna(value) or str(value).strip() == "":
        return set()
    return {x.strip() for x in str(value).split(";") if x.strip()}


def shannon_entropy(values: pd.Series) -> float:
    p = values.value_counts(normalize=True, dropna=False).to_numpy(dtype=float)
    return float(-(p * np.log2(p)).sum())


def load_benchmark() -> tuple[pd.DataFrame, pd.DataFrame]:
    vignettes = pd.read_csv(DATA / "vignettes.csv")
    ontology = pd.read_csv(DATA / "ontology_diseases.csv")

    if vignettes["vignette_id"].duplicated().any():
        raise ValueError("vignette_id must be unique.")
    if ontology["disease"].duplicated().any():
        raise ValueError("disease names must be unique.")

    expected = set(ontology["disease"])
    observed = set(vignettes["target_disease"])
    if observed != expected:
        raise ValueError("Vignette targets and ontology diseases do not match.")

    return vignettes, ontology


def benchmark_summary(vignettes: pd.DataFrame, ontology: pd.DataFrame) -> dict[str, int]:
    findings: set[str] = set()
    for col in ["required_findings", "supporting_findings", "excluding_findings"]:
        for value in ontology[col]:
            findings |= split_findings(value)

    return {
        "vignettes": int(len(vignettes)),
        "diseases": int(len(ontology)),
        "rare_diseases": int(ontology["is_rare"].astype(bool).sum()),
        "organ_systems": int(ontology["organ_system"].nunique()),
        "unique_findings": int(len(findings)),
    }


def score_model(name: str, filename: str, vignettes: pd.DataFrame) -> pd.DataFrame:
    pred = pd.read_csv(DATA / "model_predictions" / filename)
    if pred["vignette_id"].duplicated().any():
        raise ValueError(f"Duplicate vignette IDs in {filename}.")

    d = vignettes.merge(pred, on="vignette_id", how="inner", validate="one_to_one")
    if len(d) != len(vignettes):
        raise ValueError(f"{name}: expected {len(vignettes)} predictions, found {len(d)}.")

    truth = d["target_disease"].astype(str).str.strip()
    p1 = d["prediction_1"].astype(str).str.strip()
    p2 = d["prediction_2"].astype(str).str.strip()
    p3 = d["prediction_3"].astype(str).str.strip()

    d["correct_top1"] = p1.eq(truth)
    d["correct_top3"] = p1.eq(truth) | p2.eq(truth) | p3.eq(truth)
    d["model"] = name
    return d


def model_summary(scored: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, d in scored.items():
        rare = d["is_rare"].astype(bool)
        rows.append({
            "model": name,
            "n": len(d),
            "top1_accuracy": d["correct_top1"].mean(),
            "top3_accuracy": d["correct_top3"].mean(),
            "common_top1": d.loc[~rare, "correct_top1"].mean(),
            "rare_top1": d.loc[rare, "correct_top1"].mean(),
            "rare_top3": d.loc[rare, "correct_top3"].mean(),
        })
    return pd.DataFrame(rows).sort_values("top1_accuracy").reset_index(drop=True)


def weakest_model_analysis(summary: pd.DataFrame, scored: dict[str, pd.DataFrame]) -> dict[str, object]:
    weakest = str(summary.iloc[0]["model"])
    d = scored[weakest]
    errors = d.loc[~d["correct_top1"]].copy()

    modal_prediction, modal_count = Counter(errors["prediction_1"]).most_common(1)[0]
    modal_errors = errors.loc[errors["prediction_1"] == modal_prediction]

    return {
        "model": weakest,
        "errors": int(len(errors)),
        "modal_prediction": modal_prediction,
        "modal_error_count": int(modal_count),
        "distinct_true_diseases_in_modal_errors": int(modal_errors["target_disease"].nunique()),
        "prediction_entropy_bits": shannon_entropy(d["prediction_1"]),
        "ground_truth_entropy_bits": shannon_entropy(d["target_disease"]),
    }


def claude_evidence_profile(claude: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for evidence, column in [("negative", "n_negative"), ("positive", "n_positive")]:
        grouped = claude.groupby(column, sort=True)["correct_top1"].agg(["sum", "count", "mean"])
        for level, row in grouped.iterrows():
            rows.append({
                "evidence": evidence,
                "count": int(level),
                "correct": int(row["sum"]),
                "n": int(row["count"]),
                "accuracy": float(row["mean"]),
            })
    return pd.DataFrame(rows)


def write_results(
    bench: dict[str, int],
    summary: pd.DataFrame,
    collapse: dict[str, object],
    evidence: pd.DataFrame,
) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    summary.to_csv(RESULTS / "model_summary.csv", index=False)
    evidence.to_csv(RESULTS / "claude_evidence_profile.csv", index=False)

    claude = summary.loc[summary["model"] == "Claude Sonnet 4.6"].iloc[0]
    paper_rows = [
        ("benchmark_vignettes", bench["vignettes"]),
        ("benchmark_diseases", bench["diseases"]),
        ("benchmark_rare_diseases", bench["rare_diseases"]),
        ("benchmark_organ_systems", bench["organ_systems"]),
        ("benchmark_unique_findings", bench["unique_findings"]),
        ("top1_min", float(summary["top1_accuracy"].min())),
        ("top1_max", float(summary["top1_accuracy"].max())),
        ("weakest_model_errors", collapse["errors"]),
        ("weakest_modal_error_count", collapse["modal_error_count"]),
        ("weakest_modal_error_true_diseases", collapse["distinct_true_diseases_in_modal_errors"]),
        ("weakest_prediction_entropy_bits", collapse["prediction_entropy_bits"]),
        ("ground_truth_entropy_bits", collapse["ground_truth_entropy_bits"]),
        ("claude_rare_top1", float(claude["rare_top1"])),
        ("claude_rare_top3", float(claude["rare_top3"])),
    ]
    pd.DataFrame(paper_rows, columns=["result", "value"]).to_csv(
        RESULTS / "paper_results.csv", index=False
    )


def main() -> None:
    vignettes, ontology = load_benchmark()
    bench = benchmark_summary(vignettes, ontology)
    scored = {name: score_model(name, fn, vignettes) for name, fn in MODEL_FILES.items()}
    summary = model_summary(scored)
    collapse = weakest_model_analysis(summary, scored)
    evidence = claude_evidence_profile(scored["Claude Sonnet 4.6"])
    write_results(bench, summary, collapse, evidence)

    claude = summary.loc[summary["model"] == "Claude Sonnet 4.6"].iloc[0]

    print("DiagRare")
    print("=" * 64)
    print(
        f"Benchmark: {bench['vignettes']} vignettes | {bench['diseases']} diseases | "
        f"{bench['rare_diseases']} rare | {bench['organ_systems']} systems | "
        f"{bench['unique_findings']} findings"
    )
    print("\nModel performance")
    for _, r in summary.iterrows():
        print(
            f"  {r['model']:<20} Top-1 {100*r['top1_accuracy']:5.1f}%  "
            f"Top-3 {100*r['top3_accuracy']:5.1f}%  Rare Top-1 {100*r['rare_top1']:5.1f}%"
        )

    print("\nPrevalence-driven mode collapse")
    print(
        f"  {collapse['model']}: {collapse['modal_error_count']} of {collapse['errors']} errors "
        f"-> {collapse['modal_prediction']} across "
        f"{collapse['distinct_true_diseases_in_modal_errors']} true diseases"
    )
    print(
        f"  Diagnostic entropy: {collapse['prediction_entropy_bits']:.2f} / "
        f"{collapse['ground_truth_entropy_bits']:.2f} bits"
    )

    print("\nClaude Sonnet 4.6 rare-disease ranking")
    print(f"  Top-1 {100*claude['rare_top1']:.1f}% | Top-3 {100*claude['rare_top3']:.1f}%")

    # Exact checks for the headline values available in the released prediction files.
    checks = [
        bench["vignettes"] == 696,
        bench["diseases"] == 58,
        bench["rare_diseases"] == 28,
        bench["organ_systems"] == 6,
        bench["unique_findings"] == 358,
        round(100 * summary["top1_accuracy"].min(), 1) == 31.6,
        round(100 * summary["top1_accuracy"].max(), 1) == 100.0,
        collapse["errors"] == 476,
        collapse["modal_error_count"] == 278,
        collapse["distinct_true_diseases_in_modal_errors"] == 45,
        round(collapse["prediction_entropy_bits"], 2) == 3.33,
        round(collapse["ground_truth_entropy_bits"], 2) == 5.86,
        round(100 * claude["rare_top1"], 1) == 86.3,
        round(100 * claude["rare_top3"], 1) == 99.7,
    ]
    if not all(checks):
        raise RuntimeError("A released headline statistic did not reproduce.")

    print("\nPASS: released DiagRare headline statistics reproduced.")


if __name__ == "__main__":
    main()
