# multi-service-compose-pr-pipeline

A lightweight, containerized local infrastructure stack and CI pipeline built with **Docker Compose**, **Python**, and **GitHub Actions**. It demonstrates multi-service orchestration, health-checked startup ordering, persistent data storage, and automated pull request validation.

---

## Architecture & Stack

| Service / Component | Image / Tool | Port(s) | Purpose |
| :--- | :--- | :--- | :--- |
| **`postgres`** | `postgres:16-alpine` | `5432` | Primary relational database persisted via `postgres_data` |
| **`redis`** | `redis:7-alpine` | `6379` | In-memory cache and data store persisted via `redis_data` |
| **`seaweedfs`** | `chrislusf/seaweedfs:3.79` | `8333` (S3)<br>`8888` (Filer)<br>`9333` (Master) | S3-compatible distributed object storage persisted via `seaweedfs_data` |
| **`db-checker`** | `python:3.12-slim` (`psycopg`) | — | Readiness client that waits for service health checks, connects to PostgreSQL, and verifies the server version |
| **GitHub Actions CI** | `.github/workflows/ci.yml` | — | Automated workflow running `ruff` linting and `pytest` unit tests on every PR targeting `main` |

---

## Repository Structure

```text
multi-service-compose-pr-pipeline/
├── .github/
│   └── workflows/
│       └── ci.yml           # PR lint (ruff) and test (pytest) GitHub Actions workflow
├── app/
│   ├── Dockerfile           # Container image definition for the Python db-checker service
│   ├── app.py               # PostgreSQL connectivity and version verification script
│   ├── requirements.txt     # Python dependencies (psycopg, pytest, ruff)
│   └── test_app.py          # Unit tests executed in CI
├── seaweedfs/
│   └── s3.json              # Local S3 gateway identity configuration
├── docker-compose.yml       # Multi-service orchestration, health checks, and named volumes
└── README.md