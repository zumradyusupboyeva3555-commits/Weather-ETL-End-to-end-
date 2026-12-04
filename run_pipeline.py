# run_pipeline.py
import os
import subprocess
import sys
import time
from pathlib import Path

from logger import get_logger

BASE_DIR = Path(__file__).parent
log = get_logger("run_pipeline")

# (nomi, skript fayli) - tartib muhim
STEPS = [
    ("Extract: API -> raw_weather_data",  "extract_to_raw.py"),
    ("Transform: raw -> clean_weather_data", "transform_to_clean.py"),
    ("KPI verification",                   "kpi_verification.py"),
]


def run_step(title, script):
    path = BASE_DIR / script
    if not path.exists():
        log.error("Fayl topilmadi: %s", path)
        return False

    log.info("BOSHLANDI: %s", title)
    start = time.time()

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, str(path)],      # aynan shu Python (env) ishlatiladi
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )

    # Skript chiqargan matnni logga yozish
    for line in result.stdout.strip().splitlines():
        log.info("  | %s", line)
    for line in result.stderr.strip().splitlines():
        log.warning("  ! %s", line)

    seconds = time.time() - start
    if result.returncode == 0:
        log.info("TUGADI (OK): %s [%.1f s]", title, seconds)
        return True

    log.error("XATO (exit code %d): %s [%.1f s]", result.returncode, title, seconds)
    return False


def main():
    log.info("=" * 60)
    log.info("PIPELINE BOSHLANDI")
    started = time.time()

    for title, script in STEPS:
        if not run_step(title, script):
            log.error("PIPELINE TO'XTATILDI: '%s' bosqichida xato", title)
            sys.exit(1)

    log.info("PIPELINE MUVAFFAQIYATLI TUGADI [%.1f s]", time.time() - started)
    sys.exit(0)


if __name__ == "__main__":
    main()