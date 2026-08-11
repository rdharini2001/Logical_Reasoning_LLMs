# Evaluation prompt

For each vignette, the model receives the allowed disease list together with the observed and explicitly absent findings, and returns its three most likely diagnoses using the exact ontology names.

```text
You are a diagnostic reasoning system. Given the clinical findings below,
provide your top 3 most likely diagnoses from this list:

DISEASES: <58 disease names from data/ontology_diseases.csv>

POSITIVE FINDINGS: <observed findings>
NEGATIVE/ABSENT FINDINGS: <explicitly absent findings>

Respond ONLY with:
1. [Disease]
2. [Disease]
3. [Disease]
```

The public release contains the saved model predictions used for the reported evaluation, so reproducing the paper statistics does not require paid API access.
