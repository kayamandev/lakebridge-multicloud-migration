# LakeBridge | Multi-Cloud Migration

A local reference implementation for snapshot migration, ordered change-data capture (CDC), validation, and cutover readiness.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Local demo](https://img.shields.io/badge/demo-local-238636)
![Data](https://img.shields.io/badge/data-synthetic-blue)

An independent, AI-assisted engineering portfolio project. It uses synthetic data only and is not a production deployment or a former employer's code.

## What it demonstrates

- Convert legacy customer records into a normalized target schema.
- Load an atomic snapshot and replay ordered CDC upserts and deletes.
- Maintain a sequence checkpoint and event journal; reject gaps or conflicting replays.
- Compare canonical target records against an independent current-state source export and generate control totals, SHA-256 checksums and mismatched IDs.
- Roll back an entire CDC batch on invalid events.

## Architecture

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

## Run it locally

Requires Python 3.11 or newer. No credentials, paid cloud services or third-party packages are required.

```bash
python -m lakebridge --snapshot data/legacy.json --changes data/changes.jsonl --expected data/current.json --output output
```

Windows users can substitute `py -3` for `python`. Commands run from the repository root. Generated files are written to `output/` by default and ignored by Git.

## Verify

```bash
python -m unittest discover -s tests -v
python -m compileall -q lakebridge
```

The included CI workflow is configured to test Python 3.11 and 3.12 on Ubuntu. It has not run on GitHub yet. The included container is an optional packaging path; it has not been built or deployed in this workspace.

## Optional container usage

```bash
docker build -t local-portfolio-demo .
docker run --rm local-portfolio-demo
```

The container writes outputs inside its own filesystem and prints the report. Use the Python commands above if you want to inspect the generated local files.

## Directory guide

| Path | Purpose |
| --- | --- |
| `lakebridge/` | Application source and entry point |
| `tests/` | Automated regression tests |
| `data/` | Synthetic example inputs |
| `docs/` | Architecture, trade-offs and runbook |
| `.github/workflows/ci.yml` | GitHub Actions checks |
| `Dockerfile` | Local container packaging |

## Scope and limitations

This demo uses SQLite and file-based CDC, not actual AWS/Azure/GCP infrastructure. It requires a complete ordered change feed from a consistent snapshot boundary and fails closed on gaps. The example maps a single customer table. No throughput or cloud cost claims are made.

## Enterprise extension (design only)

For a production migration, obtain a consistent source snapshot plus log sequence number. Connect SQL Server CDC or Debezium to a durable stream. Write Delta Lake or Iceberg tables in the target cloud using Spark, use cloud-specific IaC and secrets management, and execute dual-run checks before cutover.

See [architecture notes](docs/architecture.md) and [operations runbook](docs/runbook.md) before adapting the demo to other environments.

## Data contract and example output

See [data contract](docs/data-contract.md) and [example report](docs/example-report.json) for the synthetic input schema and a verified local run.
