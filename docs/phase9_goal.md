# Phase 9 Goal: Portfolio Review Bundle

## Bounded Objective

Add a repeatable local artifact bundle that packages the current demo answer,
citations, eval gate report, trace export, agent graph contract, source specs,
and interview summary for portfolio review.

## Must Build Now

- A dependency-free bundle generator.
- A CLI command that writes bundle artifacts to an ignored output directory.
- Tests proving the expected artifacts are written.
- A `make` smoke target included in local validation.
- Documentation explaining how the bundle helps Scott learn and speak to the
  system.

## Must Not Build In This Phase

- Do not start a frontend or API server.
- Do not install optional dependencies.
- Do not call live public APIs.
- Do not run Docker, deploy, or push to GitHub.
- Do not commit generated bundle outputs; `outputs/` stays ignored.

## Validation

```bash
make validate
PYTHONPATH=src python3 -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review
```

## Done State

Phase 9 is done when:

- `portfolio-bundle` writes a manifest, risk brief, eval outputs, trace outputs,
  graph contract, source specs, and Markdown summary.
- `make validate` includes the bundle smoke target.
- The generated Markdown summary provides a concise interview talk track.
- Documentation records that the bundle is a local review artifact, not a
  hosted product UI.
