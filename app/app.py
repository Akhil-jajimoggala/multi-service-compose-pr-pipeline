import os
import time
import psycopg


def get_db_version(dsn: str, retries: int = 5, delay: float = 2.0) -> str:
    for attempt in range(1, retries + 1):
        try:
            with psycopg.connect(dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version();")
                    row = cur.fetchone()
                    return row[0] if row else "Unknown"
        except psycopg.OperationalError as exc:
            if attempt == retries:
                raise
            print(f"DB not ready (attempt {attempt}/{retries}): {exc}")
            time.sleep(delay)
    return "Unreachable"


if __name__ == "__main__":
    db_url = os.getenv(
        "DATABASE_URL",
        "postgresql://devuser:devpass@postgres:5432/practicedb",
    )
    version = get_db_version(db_url)
    print(f"Connected to PostgreSQL: {version}")