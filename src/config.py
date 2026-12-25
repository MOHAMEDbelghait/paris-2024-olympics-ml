"""Central configuration for the Paris 2024 Olympic analytics project.

All paths are resolved relative to the project root so scripts can be run
from anywhere (though running from the project root is recommended).
"""

from pathlib import Path

# Project root = parent of src/
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DIR = DATA_DIR / "external"

RESULTS_DIR = RAW_DIR / "results"

SRC_DIR = PROJECT_ROOT / "src"
APP_DIR = PROJECT_ROOT / "app"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# Raw CSV files used by the pipeline (relative to RAW_DIR).
RAW_FILES = {
    "athletes": "athletes.csv",
    "coaches": "coaches.csv",
    "teams": "teams.csv",
    "events": "events.csv",
    "medals": "medals.csv",
    "medallists": "medallists.csv",
    "medals_total": "medals_total.csv",
    "nocs": "nocs.csv",
    "schedules": "schedules.csv",
    "schedules_preliminary": "schedules_preliminary.csv",
    "venues": "venues.csv",
}

# Core reference date for age calculation: opening ceremony of
# Paris 2024 was 2024-07-26. We use 2024-07-26 as the reference.
OLYMPICS_REFERENCE_DATE = "2024-07-26"

# Output formats for processed data
PROCESSED_FORMAT = "parquet"  # "parquet" or "csv"
