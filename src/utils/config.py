import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings:
    PROJECT_ROOT: Path = PROJECT_ROOT

    DATA_DIR: Path = PROJECT_ROOT / "data"
    RAW_DIR: Path = DATA_DIR / "raw"
    PROCESSED_DIR: Path = DATA_DIR / "processed"
    INTERIM_DIR: Path = DATA_DIR / "interim"
    EXTERNAL_DIR: Path = DATA_DIR / "external"

    NOTEBOOKS_DIR: Path = PROJECT_ROOT / "notebooks"
    SQL_DIR: Path = PROJECT_ROOT / "sql"
    DASHBOARD_DIR: Path = PROJECT_ROOT / "dashboard"
    MODELS_DIR: Path = PROJECT_ROOT / "models"
    IMAGES_DIR: Path = PROJECT_ROOT / "images"
    REPORTS_DIR: Path = PROJECT_ROOT / "reports"
    SCRIPTS_DIR: Path = PROJECT_ROOT / "scripts"
    DOCS_DIR: Path = PROJECT_ROOT / "docs"
    SRC_DIR: Path = PROJECT_ROOT / "src"

    BTS_BASE_URL: str = "https://transtats.bts.gov/PREZIP/"
    BTS_FILENAME_PATTERN: str = "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_{year}_{month}.zip"

    OPENWEATHER_API_KEY: Optional[str] = os.getenv("OPENWEATHER_API_KEY")
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")

    DATA_START_YEAR: int = int(os.getenv("DATA_START_YEAR", "2023"))
    DATA_END_YEAR: int = int(os.getenv("DATA_END_YEAR", "2024"))
    DATA_SAMPLE_SIZE: Optional[int] = (
        int(os.getenv("DATA_SAMPLE_SIZE"))
        if os.getenv("DATA_SAMPLE_SIZE")
        else None
    )

    RANDOM_STATE: int = 42
    TEST_SIZE: float = 0.2


settings = Settings()
