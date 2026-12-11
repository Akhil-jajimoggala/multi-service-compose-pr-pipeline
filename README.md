# compose-storage-ci-lab

A lightweight, containerized local infrastructure stack and CI pipeline built to practice multi-service orchestration, health-checked startup ordering, and automated pull request validation.

## Stack & Components
- **PostgreSQL 16 (`postgres`):** Primary relational database persisted via a named Docker volume (`postgres_data`).
- **Redis 7 (`redis`):** In-memory data store persisted via a named Docker volume (`redis_data`).
- **SeaweedFS (`seaweedfs`):** S3-compatible distributed object storage running in single-node mode (`s3` gateway on port `8333`) with persistent storage (`seaweedfs_data`).
- **Python DB Checker (`db-checker`):** Minimal Python service using `psycopg` that waits for service health checks, connects to PostgreSQL, and prints the active server version.
- **GitHub Actions CI (`.github/workflows/ci.yml`):** Automated workflow running `ruff` linting and `pytest` unit tests on every pull request targeting `main`.

## Quick Start
```bash
docker compose up -d --build
docker compose logs db-checker

