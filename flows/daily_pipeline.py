import subprocess
import sys
from pathlib import Path

from prefect import flow, get_run_logger, task

ROOT = Path(__file__).resolve().parent.parent
DBT_DIR = ROOT / "ecommerce_dbt"
DBT_EXE = Path(sys.executable).parent / "dbt.exe"


def run_command(cmd, cwd):
    logger = get_run_logger()
    logger.info("Menjalankan: %s", " ".join(str(c) for c in cmd))
    result = subprocess.run(
        [str(c) for c in cmd],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    logger.info(result.stdout[-1500:])
    if result.returncode != 0:
        logger.error(result.stderr[-1500:])
        raise RuntimeError(f"Perintah gagal (kode {result.returncode})")


@task(retries=2, retry_delay_seconds=10)
def ingest(start: str, end: str):
    run_command(
        [sys.executable, "ingest/load_incremental.py", "--start", start, "--end", end],
        cwd=ROOT,
    )


@task
def dbt_run():
    run_command([DBT_EXE, "run"], cwd=DBT_DIR)


@task
def dbt_test():
    run_command([DBT_EXE, "test"], cwd=DBT_DIR)


@flow(name="ecommerce-daily-pipeline")
def daily_pipeline(start: str = "2017-02-01", end: str = "2017-02-01"):
    ingest(start, end)
    dbt_run()
    dbt_test()


if __name__ == "__main__":
    daily_pipeline()