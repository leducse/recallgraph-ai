# Security

RecallGraph AI is currently a local portfolio demo over public, source-shaped
recall and enforcement data.

## Current Boundary

- No credentials are required for the default demo.
- No paid model APIs are called by default.
- No live public API calls are made during `make validate`.
- Generated reports and local SQLite databases are excluded from git by default.
- Audit events intentionally avoid raw prompts, raw answers, tokens, secrets,
  and request bodies.

## Deferred Hosted Controls

Before any hosted multi-user version, add:

- Authentication and authorization.
- Tenant or organization boundaries.
- Row-level security for private data.
- Hosted audit sink with retention and access controls.
- Secret management and rotation.
- Dependency and container scanning.
- Source-by-source completeness validation.

## Reporting

For a public GitHub release, report security issues through the repository's
private vulnerability reporting or by contacting the repository owner directly.
