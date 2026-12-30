# Architecture and design decisions

## Data flow

```mermaid
flowchart LR
    A[Legacy snapshot] --> B[Schema mapping]
    B --> C[Target store]
    D[Ordered CDC] --> E[Atomic incremental apply]
    E --> C
    E --> J[Checkpoint and journal]
    F[Current source export] --> G[Validator]
    C --> G
    G --> H[Cutover report]
```

## Core capabilities

- Convert legacy customer records into a normalized target schema.
- Load an atomic snapshot and replay ordered CDC upserts and deletes.
- Maintain a sequence checkpoint and event journal; reject gaps or conflicting replays.
- Compare canonical target records against an independent current-state source export and generate control totals, SHA-256 checksums and mismatched IDs.
- Roll back an entire CDC batch on invalid events.

## Decisions

- Keep the executable demo deterministic and local to simplify review and testing.
- Separate input validation, transformation and serving logic. Use explicit state where replay or deduplication matters.
- Use synthetic examples, never sensitive or employer-owned data.
- Store outputs in a separate generated directory so the original inputs remain unchanged.

## Scaling path (not implemented or tested)

For a production migration, obtain a consistent source snapshot plus log sequence number. Connect SQL Server CDC or Debezium to a durable stream. Write Delta Lake or Iceberg tables in the target cloud using Spark, use cloud-specific IaC and secrets management, and execute dual-run checks before cutover.

## Constraints

This demo uses SQLite and file-based CDC, not actual AWS/Azure/GCP infrastructure. It requires a complete ordered change feed from a consistent snapshot boundary and fails closed on gaps. The example maps a single customer table. No throughput or cloud cost claims are made.
