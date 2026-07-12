# Retrieval Quality Evaluation

RecallGraph AI includes a local retrieval quality gate for the in-memory hybrid
index.

This gate runs before answer generation. It measures whether the retrieval
layer ranks the expected source record for each labeled query.

## Command

```bash
PYTHONPATH=src python3 -m recallgraph_ai retrieval-report
```

The report returns:

- schema version
- suite name
- pass/fail gate status
- mean recall@k
- mean reciprocal rank
- first relevant rank per case
- missed expected records
- retrieved record IDs

## Current Gates

- `all_cases_pass`: every labeled retrieval case must pass.
- `mean_recall_at_k`: the expected records must appear in the top-k retrieved
  records.
- `mean_reciprocal_rank`: the first relevant expected record must rank first in
  the current sample suite.

## Current Baseline

The sample suite currently passes:

- cases: 4
- mean recall@k: 1.0
- mean reciprocal rank: 1.0
- missed records: 0

## Why This Matters

RAG systems can fail before the LLM sees anything:

- the correct document may not be retrieved
- the correct document may rank below weaker evidence
- source filters may hide relevant records
- answer-quality evals can mask retrieval failures if the writer compensates
  with generic language

This report isolates retrieval quality from answer quality and faithfulness.

## Production Target

Later versions should extend this into:

- larger labeled retrieval corpora
- recall@k and MRR by source
- recall@k and MRR by risk type
- vector similarity parity checks after embeddings are generated
- embedding model comparisons
- reranker regression tests
- drift reports after live-source ingestion

## Interview Explanation

"I separated retrieval evaluation from answer evaluation. The retrieval report
measures recall@k and MRR over labeled expected records before any answer is
generated. That lets me diagnose whether a bad answer came from retrieval,
evidence verification, or report writing."
