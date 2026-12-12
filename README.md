# multi-service-compose-pr-pipeline

A containerized multi-service local infrastructure stack and automated Pull Request CI pipeline built with **Docker Compose**, **Python**, and **GitHub Actions**. This repository demonstrates deterministic multi-container orchestration, health-checked service dependencies, persistent named volumes, and automated code quality gates (`ruff` + `pytest`) before merging to `main`.

---

## Architecture & Stack

| Service / Component | Image / Tool | Port(s) | Volume / Config | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **`postgres`** | `postgres:16-alpine` | `5432` | `postgres_data` | Primary relational database for application connectivity checks |
| **`redis`** | `redis:7-alpine` | `6379` | `redis_data` | In-memory cache and key-value data store |
| **`seaweedfs`** | `chrislusf/seaweedfs:3.79` | `8333` (S3)<br>`8888` (Filer)<br>`9333` (Master) | `seaweedfs_data`<br>`seaweedfs/s3.json` | Single-node S3-compatible object storage with `-master.volumeSizeLimitMB=512` |
| **`db-checker`** | `python:3.12-slim` (`psycopg`) | — | `./app` | Startup verification client that waits for service health probes, connects to PostgreSQL, and prints the active server version |
| **GitHub Actions CI** | `.github/workflows/ci.yml` | — | `pull_request` -> `main` | Automated CI pipeline running `ruff` static linting and `pytest` unit tests on every PR |

---

## Repository Structure

```text
multi-service-compose-pr-pipeline/
├── .github/
│   └── workflows/
│       └── ci.yml           # Automated PR workflow (ruff lint + pytest)
├── app/
│   ├── Dockerfile           # Python 3.12 container definition for db-checker
│   ├── app.py               # PostgreSQL connection retry loop & version query
│   ├── requirements.txt     # Python dependencies (psycopg, pytest, ruff)
│   └── test_app.py          # Unit tests executed during CI runs
├── seaweedfs/
│   └── s3.json              # Local S3 gateway credentials & bucket permissions
├── docker-compose.yml       # Multi-service orchestration, health checks & volumes
└── README.md
```

---

## Prerequisites

* **Docker Desktop** (or Docker Engine with Compose v2)
* **Windows + WSL2 Users:** `VirtualMachinePlatform` enabled and hardware virtualization (`Intel VT-x` / `AMD-V` / `SVM Mode`) turned on in BIOS/UEFI
* **Python 3.12+** *(optional — only needed to run `ruff` or `pytest` directly on the host machine)*

---

## Quick Start & Verification

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Akhil-jajimoggala/multi-service-compose-pr-pipeline.git
   cd multi-service-compose-pr-pipeline
   ```

2. **Build and launch all services in detached mode:**
   ```bash
   docker compose up -d --build
   ```

3. **Verify container health states:**
   ```bash
   docker compose ps -a
   ```
   * `practice-postgres`, `practice-redis`, and `practice-seaweedfs` report `Up (healthy)`.
   * `practice-db-checker` runs after all three storage services pass their health probes and exits cleanly with `Exited (0)`.

4. **Inspect `db-checker` logs to confirm PostgreSQL connectivity:**
   ```bash
   docker compose logs db-checker
   ```
   Expected output confirms an active connection and prints the `PostgreSQL 16` server version string.

5. **Confirm persistent named volumes and S3 endpoint availability:**
   ```bash
   docker volume ls
   curl -I http://127.0.0.1:9333/cluster/healthz
   ```
   Lists `postgres_data`, `redis_data`, and `seaweedfs_data`, and returns `HTTP/1.1 200 OK` from the SeaweedFS master health endpoint.

6. **Stop or clean up the environment:**
   ```bash
   docker compose down        # Stops and removes containers while preserving data volumes
   docker compose down -v     # Stops containers and deletes all named volumes
   ```

---

## CI/CD Pull Request Pipeline

Every Pull Request targeting `main` automatically triggers `.github/workflows/ci.yml`:

1. **Checkout & Python Setup:** Checks out the PR branch and installs Python 3.12 with dependency caching.
2. **Lint Step (`ruff check app/`):** Runs static code analysis without executing code to catch unused imports, undefined variables, syntax issues, and formatting drift before code reaches `main`.
3. **Test Step (`pytest app/`):** Runs the automated unit test suite to verify application behavior.

To run the exact same checks locally before pushing a branch:
```bash
pip install -r app/requirements.txt
ruff check app/
pytest app/
```

---

## Issues Encountered & Resolutions

1. **Docker Desktop & WSL2 Startup Hang on Windows:**
   * *Symptom:* `docker run` and `docker compose` hung indefinitely without pulling or starting containers.
   * *Root Cause:* `wsl --status` reported that `VirtualMachinePlatform` was disabled and hardware virtualization was turned off in BIOS/UEFI firmware.
   * *Fix:* Enabled `Microsoft-Windows-Subsystem-Linux` and `VirtualMachinePlatform` via `dism`, enabled hardware virtualization in BIOS/UEFI, rebooted, and verified Docker Desktop with `docker run --rm hello-world`.

2. **SeaweedFS Image Source & Startup Volume Sizing:**
   * *Symptom:* Pulling from `quay.io/seaweedfs/seaweedfs` returned `401 Unauthorized`, and unconfigured volume allocation slowed local startup.
   * *Fix:* Switched to the official Docker Hub image (`chrislusf/seaweedfs:3.79`) running in single-node S3 mode (`server -ip=0.0.0.0 -dir=/data -s3 -s3.port=8333`) with `-master.volumeSizeLimitMB=512` for rapid local initialization.

3. **Container Startup Race Condition (`db-checker` vs. `postgres`):**
   * *Symptom:* `db-checker` attempted to connect to PostgreSQL before database initialization completed.
   * *Fix:* Added functional `healthcheck` probes to `postgres` (`pg_isready`), `redis` (`redis-cli ping`), and `seaweedfs` (`wget --spider [http://127.0.0.1:9333/cluster/healthz](http://127.0.0.1:9333/cluster/healthz)`), gated `db-checker` with `depends_on: condition: service_healthy`, and kept a connection retry loop inside `app.py`.

4. **GitHub Actions Workflow Detection & Branch Sync:**
   * *Symptom:* Opening a PR initially triggered no workflow runs.
   * *Fix:* Renamed `.github/workflow/` to the required `.github/workflows/` directory on `main` and synced the `develop` PR branch so GitHub Actions executed `ci.yml` on every pull request.

---

## Team & Production Safety Considerations

Before adapting this stack for a shared engineering team or production deployment:

* **Secrets Management:** Remove hardcoded credentials (`POSTGRES_PASSWORD`, SeaweedFS S3 access/secret keys) from `docker-compose.yml` and `s3.json`. Commit `.env.example` and `s3.json.example` templates instead, exclude real `.env` and secret files via `.gitignore`, and inject production credentials through Docker Secrets or an external vault (AWS Secrets Manager / HashiCorp Vault) using least-privilege S3 policies.
* **Health Checks & Readiness Probes:** Retain functional readiness checks on every stateful container (`pg_isready`, `redis-cli ping`, SeaweedFS `/cluster/healthz`) with tuned `interval`, `timeout`, and `start_period` thresholds so dependent services wait until crash recovery or WAL replay completes.
* **Startup Ordering & Fault Tolerance:** Combine `depends_on: condition: service_healthy` for deterministic local startup with exponential backoff retry logic in application code for transient network interruptions. Pin exact immutable image tags instead of `:latest`, and split SeaweedFS `master`, `volume`, `filer`, and `s3` roles into separate services in production for horizontal scaling and fault isolation.