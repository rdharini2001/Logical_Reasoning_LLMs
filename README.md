<div align="center">

# DiagRare

### Deductive Constraint Satisfaction vs. Prevalence Priors in Clinical LLM Reasoning

[![ICLR 2026](https://img.shields.io/badge/ICLR%202026-LLM%20Reasoning%20Workshop-6C5CE7)](https://iclr.cc/virtual/2026/10020150)
[![OpenReview](https://img.shields.io/badge/Paper-OpenReview-8C1D40)](https://openreview.net/forum?id=T1YN5DwRjI)
[![Benchmark](https://img.shields.io/badge/DiagRare-696%20Vignettes-1F6FEB)](#benchmark)
[![Python](https://img.shields.io/badge/Python-Reproducibility-3776AB)](#reproduce-the-results)

**[Paper](https://openreview.net/forum?id=T1YN5DwRjI)** ·
**[ICLR page](https://iclr.cc/virtual/2026/10020150)** ·
**[Workshop](https://iclr.cc/virtual/2026/workshop/10000797)** ·
**[Reproduce](#reproduce-the-results)** ·
**[Citation](#citation)**

</div>

---

<p align="center">
  <img src="figures/central_illustration.png" alt="Clinical LLM reasoning under conflicting priors" width="920">
</p>

<p align="center">
  <em>Central illustration. DiagRare tests whether explicit clinical evidence can override prevalence-driven diagnostic priors.</em>
</p>

---

## Why DiagRare?

High diagnostic accuracy can hide weak reasoning when the evidence and the prior point in the same direction.

DiagRare asks a harder question: **what happens when explicit clinical constraints support an uncommon diagnosis while prevalence favors a common alternative?**

The benchmark separates observed evidence from explicitly absent evidence so that diagnostic reasoning can be studied as a constraint-satisfaction problem rather than as pattern matching alone.

## Paper

**Deductive Constraint Satisfaction vs. Prevalence Priors: Benchmarking LLM Logic in Clinical Diagnostics**

**Dharini Raghavan**

*ICLR 2026 Workshop on Logical Reasoning of Large Language Models*

- **OpenReview:** https://openreview.net/forum?id=T1YN5DwRjI
- **ICLR virtual page:** https://iclr.cc/virtual/2026/10020150
- **Workshop:** https://iclr.cc/virtual/2026/workshop/10000797

## Benchmark

DiagRare contains **696 structured clinical vignettes** generated from a **58-disease biomedical ontology** spanning **6 organ systems**.

| Benchmark component | Count |
|---|---:|
| Clinical vignettes | 696 |
| Diseases | 58 |
| Rare diseases | 28 |
| Organ systems | 6 |
| Unique clinical findings | 358 |

Each vignette contains:

- **positive findings** representing observed evidence;
- **negative findings** representing explicit exclusions or absent findings;
- a single ground-truth diagnosis;
- controlled difficulty and disease-prevalence metadata.

This structure makes it possible to study both **modus ponens** support and **modus tollens** exclusion in the same diagnostic task.

## Main Results

The released predictions reproduce the large spread in model performance reported in the paper.

| Model | Top-1 | Top-3 | Rare Top-1 |
|---|---:|---:|---:|
| Gemini 3 Thinking | **100.0%** | **100.0%** | **100.0%** |
| DeepSeek-V3 | 96.6% | 96.6% | 92.9% |
| Claude Sonnet 4.6 | 89.4% | 99.6% | 86.3% |
| GPT-5.4 Thinking | 88.1% | 94.4% | 87.2% |
| GPT-5.3 Instant | 31.6% | 38.4% | 10.4% |

Two failure patterns are especially clear.

### Prevalence-driven mode collapse

For the lowest-performing model, **278 of 476 errors** collapse to a single common diagnosis across **45 different true diseases**. The entropy of the model's Top-1 diagnostic distribution falls to **3.33 bits**, compared with **5.86 bits** for the benchmark ground truth.

### Correct differential, wrong ranking

Claude Sonnet 4.6 reaches **99.7% Top-3 accuracy on rare diseases** but only **86.3% Top-1 accuracy**. The rare diagnosis is usually present in the differential, but it is not always ranked first.

The paper further analyzes how positive and explicitly absent evidence affect reasoning under conflicting priors. The per-vignette evidence counts needed to inspect these effects are included in `data/vignettes.csv`, with direct summaries written to `results/claude_evidence_profile.csv` by the reproduction script.

## Evaluation

The public release starts from the benchmark and the saved Top-3 predictions from the five evaluated models.

```text
Biomedical ontology
        │
        ▼
Structured clinical vignettes
        │
        ├── observed findings
        └── explicitly absent findings
        │
        ▼
Five LLM evaluations
        │
        ▼
Top-1 / Top-3 scoring
        │
        ├── common vs. rare disease performance
        ├── prevalence-driven error concentration
        ├── diagnostic entropy
        └── evidence-count analysis
```

Correctness is recomputed from the saved model predictions and `target_disease`; the repository does not rely on precomputed correctness flags.

## Reproduce the Results

Create a Python environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows:

```bash
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the complete analysis:

```bash
python analysis/reproduce.py
```

A successful run ends with:

```text
DiagRare
================================================================
Benchmark: 696 vignettes | 58 diseases | 28 rare | 6 systems | 358 findings
...
PASS: released DiagRare headline statistics reproduced.
```

No model API keys are required. The repository contains the saved predictions used for evaluation.

## Repository Structure

```text
.
├── README.md
├── CITATION.cff
├── requirements.txt
│
├── analysis/
│   └── reproduce.py
│
├── data/
│   ├── ontology_diseases.csv
│   ├── vignettes.csv
│   └── model_predictions/
│       ├── gpt_5_3_instant.csv
│       ├── gpt_5_4_thinking.csv
│       ├── gemini_3_thinking.csv
│       ├── claude_sonnet_4_6.csv
│       └── deepseek_v3.csv
│
├── figures/
│   └── central_illustration.png
│
├── notebooks/
│   └── reproduce.ipynb
│
├── prompts/
│   └── evaluation_prompt.md
│
└── results/
    ├── paper_results.csv
    ├── model_summary.csv
    └── claude_evidence_profile.csv
```

## Data and Scope

This repository is an **analysis and benchmark reproducibility release**. It contains the structured DiagRare ontology, generated vignettes, evaluation prompt, and saved model predictions required to reproduce the released summary statistics.

The repository does not require re-querying proprietary model APIs. Model outputs may vary if the benchmark is rerun against newer model versions or different inference settings.

DiagRare is a synthetic diagnostic-reasoning benchmark and is **not a clinical decision-support system**.

## Citation

If you use DiagRare, please cite:

> Raghavan D. Deductive Constraint Satisfaction vs. Prevalence Priors: Benchmarking LLM Logic in Clinical Diagnostics. ICLR 2026 Workshop on Logical Reasoning of Large Language Models. 2026.

```bibtex
@inproceedings{raghavan2026deductive,
  title     = {Deductive Constraint Satisfaction vs. Prevalence Priors: Benchmarking LLM Logic in Clinical Diagnostics},
  author    = {Raghavan, Dharini},
  booktitle = {ICLR 2026 Workshop on Logical Reasoning of Large Language Models},
  year      = {2026},
  url       = {https://openreview.net/forum?id=T1YN5DwRjI}
}
```

---

<div align="center">

**Large Language Models · Logical Reasoning · Clinical Diagnostics · Constraint Satisfaction · Rare Disease**

</div>
