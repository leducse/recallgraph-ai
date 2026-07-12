# Citation Faithfulness Evaluation

RecallGraph AI includes a local citation faithfulness gate for generated risk
briefs.

This is intentionally deterministic. It is not a full LLM judge yet. The goal
is to create a CI-safe baseline before adding model-written reports or
vendor-backed eval frameworks.

## Command

```bash
PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report
```

The report returns:

- schema version
- suite name
- pass/fail gate status
- unsupported controlled risk terms
- unlinked source mentions
- citation trace coverage
- per-case notes

## Current Gates

- `all_cases_faithful`: every evaluated answer must pass.
- `no_unsupported_risk_terms`: if the answer mentions controlled risk terms
  such as fire, burn, allergen, shock, or battery, those terms must appear in
  the cited evidence.
- `no_unlinked_source_mentions`: if the answer names a known source such as
  CPSC or NHTSA, that source must be present in the citations.
- `mean_trace_coverage`: cited records must be covered by agent trace evidence
  IDs.

## Why This Matters

RAG systems can fail even when retrieval looks plausible:

- answer text can add a risk not present in the citation
- an LLM can mention the wrong agency or source
- citations can be attached after the fact without being part of the agent
  reasoning path
- broad retrieval can make an unsupported answer look credible

This gate catches those failure modes before the project adds model variance.

## Current Baseline

The sample suite currently passes:

- cases: 3
- unsupported risk terms: 0
- unlinked source mentions: 0
- mean trace coverage: 1.0

## Production Target

Later versions should extend this into:

- claim extraction
- evidence span alignment
- model-judge scoring with deterministic fallbacks
- retrieval recall@k and MRR
- human review queues for failed or ambiguous cases
- drift reports over sampled live-source records

## Interview Explanation

"I separated retrieval quality from answer faithfulness. The first eval checks
whether expected evidence appears. The faithfulness gate checks whether the
final answer introduces unsupported risk terms, mentions sources that are not
cited, or cites records that were not present in the agent trace. That is the
kind of guardrail I would want before replacing the deterministic writer with
an LLM."
